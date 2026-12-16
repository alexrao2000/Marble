"""Use Alpha to replay a Marble change and prepare evidence for review."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from uuid import uuid4

from evaluation_history import ORIGINS, SLUG


MARBLE = Path(__file__).resolve().parent.parent


def command(*argv, cwd=None):
    return subprocess.run(argv, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def append_event(directory, **event):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / "events.jsonl"
    entry = {"time": datetime.now(timezone.utc).isoformat(), **event}
    with os.fdopen(os.open(path, os.O_CREAT | os.O_APPEND | os.O_WRONLY, 0o600), "a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        stream.write(json.dumps(entry, ensure_ascii=False) + "\n")


def markdown(report):
    lines = ["## Replay Evidence", "",
             f"Baseline `{report['baseline'][:12]}` and candidate `{report['candidate'][:12]}` ran the same cases in fresh checkouts.",
             "", "| Split | Cases | Baseline passes | Candidate passes | Regressed units | Decision |",
             "| --- | ---: | ---: | ---: | ---: | --- |"]
    for name, phase in report["phases"].items():
        score = phase["assessment"]
        a, b = phase["baseline"], phase["candidate"]
        lines.append(f"| {name.title()} | {len({row['case_id'] for row in a})} | "
                     f"{sum(row['verdict']['passed'] for row in a)}/{len(a)} | "
                     f"{sum(row['verdict']['passed'] for row in b)}/{len(b)} | "
                     f"{score['regressed_units']} | {score['decision']} |")
    holdout = report["phases"].get("holdout")
    if holdout:
        lines += ["", *("- " + reason for reason in holdout["assessment"]["reasons"])]
    else:
        lines += ["", "The candidate did not advance to holdout."]
    lines += ["", f"Fixture digest `{report['cases_sha256'][:16]}`.", ""]
    return "\n".join(lines)


def may_merge(report):
    holdout = report["phases"].get("holdout")
    if not holdout:
        return False
    score = holdout["assessment"]
    return (score["decision"] == "validated" and score["regressed_units"] == 0
            and bool(score["improvements"]) and report["policy"]["min_cases"] >= 20
            and report["policy"]["min_trials"] >= 2
            and score["independent_units"] >= report["policy"]["min_cases"])


def propose(args, directory):
    run = uuid4().hex
    work = directory / run
    work.mkdir(mode=0o700, parents=True)
    report_path = work / "replay.json"
    base = command("git", "-C", str(args.repo), "rev-parse", "--verify", "--end-of-options",
                   args.baseline + "^{commit}")
    candidate = command("git", "-C", str(args.repo), "rev-parse", "--verify", "--end-of-options",
                        args.candidate + "^{commit}")
    append_event(directory, event="replay-started", change=args.change, run=run, origin=args.origin,
                 reason=args.why, criterion=args.criterion, baseline=base, candidate=candidate)
    try:
        command("alpha", "replay-change", "--project", str(args.repo), "--baseline", base,
                "--candidate", candidate, "--cases", str(args.cases), "--driver", str(args.driver),
                "--out", str(report_path), "--trials", str(args.trials))
        report = json.loads(report_path.read_text())
    except (OSError, ValueError, subprocess.CalledProcessError):
        append_event(directory, event="replay-failed", change=args.change, run=run)
        raise ValueError("Alpha replay failed. Check the revisions, fixture and driver.") from None
    (work / "pr-evidence.md").write_text(markdown(report))
    status = report["phases"].get("holdout", {}).get("assessment", {}).get("decision", "discovery rejected")
    append_event(directory, event="replay-completed", change=args.change, run=run,
                 decision=status, review_eligible=may_merge(report),
                 evidence_sha256=sha256(report_path.read_bytes()).hexdigest())
    print(work)


def read_review(directory, run):
    if not re.fullmatch(r"[a-f0-9]{32}", run):
        raise ValueError("Choose a replay run ID.")
    work = directory / run
    raw = (work / "replay.json").read_bytes()
    with (directory / "events.jsonl").open() as stream:
        fcntl.flock(stream, fcntl.LOCK_SH)
        if not any(event.get("event") == "replay-completed" and event.get("run") == run
                   and event.get("evidence_sha256") == sha256(raw).hexdigest()
                   for event in map(json.loads, stream)):
            raise ValueError("Replay evidence differs from the recorded run.")
    return work, json.loads(raw)


def publish(args, directory):
    work, report = read_review(directory, args.run)
    head = command("git", "branch", "--show-current", cwd=MARBLE)
    if not re.fullmatch(r"codex/[a-z0-9][a-z0-9/-]+", head):
        raise ValueError("Check out a named Marble proposal branch before publishing.")
    if command("git", "rev-parse", "HEAD", cwd=MARBLE) != report["candidate"]:
        raise ValueError("The checked-out revision differs from the tested candidate.")
    if command("git", "ls-remote", "origin", "refs/heads/main", cwd=MARBLE).split()[0] != report["baseline"]:
        raise ValueError("Marble main moved. Replay against the current baseline before publishing.")
    if command("git", "status", "--porcelain", cwd=MARBLE):
        raise ValueError("Commit the proposed change before publishing.")
    existing = json.loads(command("gh", "pr", "list", "--head", head, "--state", "open",
                                  "--json", "url,headRefOid", cwd=MARBLE))
    if existing:
        if existing[0]["headRefOid"] != report["candidate"]:
            raise ValueError("The existing pull request has different evidence. Update it explicitly.")
        print(existing[0]["url"])
        return
    body = work / "pr-body.md"
    body.write_text(f"## Problem\n\n{args.public_reason}\n\n## Fix\n\n{args.public_criterion}\n\n"
                    + markdown(report))
    command("git", "push", "origin", f"HEAD:refs/heads/{head}", cwd=MARBLE)
    url = command("gh", "pr", "create", "--draft", "--base", "main", "--head", head,
                  "--title", args.title, "--body-file", str(body), cwd=MARBLE)
    append_event(directory, event="draft-created", run=args.run, url=url)
    print(url)


def approve_merge(args, directory):
    _, report = read_review(directory, args.run)
    if not may_merge(report):
        raise ValueError("This replay did not meet the holdout gate.")
    pr = json.loads(command("gh", "pr", "view", str(args.pr), "--json",
                            "state,headRefOid,baseRefOid,baseRefName,isDraft,reviewDecision,statusCheckRollup", cwd=MARBLE))
    checks = pr["statusCheckRollup"]
    if (pr["state"] != "OPEN" or pr["isDraft"] or pr["baseRefName"] != "main"
            or pr["headRefOid"] != report["candidate"] or pr["baseRefOid"] != report["baseline"]
            or pr["reviewDecision"] == "CHANGES_REQUESTED" or not checks
            or not all(check.get("conclusion", check.get("state")) == "SUCCESS" for check in checks)):
        raise ValueError("The PR must match both tested commits, be ready, and have passing checks.")
    command("gh", "pr", "merge", str(args.pr), "--squash", "--match-head-commit",
            report["candidate"], cwd=MARBLE)
    append_event(directory, event="merge-requested", run=args.run, pull_request=args.pr)
    print(command("gh", "pr", "view", str(args.pr), "--json", "state,url", cwd=MARBLE))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-state", type=Path, default=MARBLE / ".private" / "replays")
    actions = parser.add_subparsers(dest="action", required=True)
    replay = actions.add_parser("propose")
    replay.add_argument("--repo", type=Path, default=MARBLE)
    replay.add_argument("--change", required=True)
    replay.add_argument("--origin", choices=ORIGINS, required=True)
    replay.add_argument("--why", required=True)
    replay.add_argument("--criterion", required=True)
    for flag in ("baseline", "candidate"):
        replay.add_argument("--" + flag, required=True)
    for flag in ("cases", "driver"):
        replay.add_argument("--" + flag, type=Path, required=True)
    replay.add_argument("--trials", type=int, default=2)
    use = actions.add_parser("use")
    use.add_argument("change")
    use.add_argument("--operation", required=True, choices=("loaded", "applied", "reviewed"))
    use.add_argument("--revision", required=True)
    actions.add_parser("report")
    draft = actions.add_parser("publish", help="Open an authorized draft PR in Marble")
    draft.add_argument("--run", required=True)
    draft.add_argument("--title", required=True)
    draft.add_argument("--public-reason", required=True)
    draft.add_argument("--public-criterion", required=True)
    merge = actions.add_parser("approve-merge", help="Merge one explicitly approved, validated Marble proposal")
    merge.add_argument("--run", required=True)
    merge.add_argument("--pr", type=int, required=True)
    args = parser.parse_args()
    directory = args.local_state.resolve()
    try:
        if args.action in ("propose", "use") and not SLUG.fullmatch(args.change):
            raise ValueError("Use a lowercase change slug.")
        if args.action == "propose":
            propose(args, directory)
        elif args.action == "use":
            revision = command("git", "rev-parse", "--verify", "--end-of-options",
                               args.revision + "^{commit}", cwd=MARBLE)
            append_event(directory, event="invoked", change=args.change, operation=args.operation, revision=revision)
        elif args.action == "publish":
            publish(args, directory)
        elif args.action == "approve-merge":
            approve_merge(args, directory)
        else:
            path = directory / "events.jsonl"
            events = []
            if path.exists():
                with path.open() as stream:
                    fcntl.flock(stream, fcntl.LOCK_SH)
                    events = [json.loads(line) for line in stream]
            counts = Counter((event.get("change", "unknown"), event["operation"]) for event in events
                             if event["event"] == "invoked")
            print(json.dumps({"events": events, "invocations": [
                {"change": change, "operation": operation, "count": count}
                for (change, operation), count in sorted(counts.items())]}, indent=2))
        return 0
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        reason = str(error) if isinstance(error, ValueError) else "Could not complete the requested local or Git operation."
        print(f"Marble: {reason}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
