"""Review versioned personal hypotheses from local exposure and outcome evidence."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import fcntl
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import sys

from evaluation_history import SLUG, load_history, unit_digest
from marble_access import ACTIVE, LOG as NATIVE_LOG, read_events
from marble_retrieval import LOG as RECOVERY_LOG, read_recovery
from marble_state import ROOT, git, metadata, read_json, state_root, write_json
from marble_telemetry import append_jsonl

PRIVATE = ROOT / ".private"
REPORT = PRIVATE / "hypothesis-review.json"
HISTORY = PRIVATE / "hypothesis-review-history.jsonl"
LOCK = PRIVATE / "hypothesis-review.lock"
NOTICE = PRIVATE / "hypothesis-review-notice.json"
DEFAULT_POLICY = {
    "scope": "ordinary",
    "metric": "criterion-quality",
    "min_context_units": 2,
    "min_comparison_units": 2,
    "min_positive_units": 2,
    "min_retirement_units": 3,
    "meaningful_effect": 0.05,
    "missed_for_replay": 2,
    "exposure_gap": 3,
    "auto_archive": False,
}


def current_session():
    """Use native chat identity, never a guessed identity from a project name."""
    for key in ("CODEX_THREAD_ID", "CLAUDE_SESSION_ID", "CLAUDE_CODE_SESSION_ID"):
        if os.environ.get(key):
            return os.environ[key]
    cwd = str(Path.cwd().resolve())
    matches = []
    for path in ACTIVE.glob("claude-*.json"):
        try:
            value = read_json(path, {})
            if value.get("open") and value.get("cwd") == cwd and value.get("session"):
                matches.append(value["session"])
        except (OSError, ValueError):
            continue
    return matches[0] if len(matches) == 1 else None


def policy_for(config, change):
    policy = {**DEFAULT_POLICY, **config.get("defaults", {}), **config.get("trials", {}).get(change, {})}
    if set(policy) != set(DEFAULT_POLICY):
        raise ValueError("Unsupported review policy field")
    if not isinstance(policy["metric"], str) or not SLUG.fullmatch(policy["metric"]):
        raise ValueError("Review metric must be a lowercase identifier")
    if policy["scope"] not in ("ordinary", "development"):
        raise ValueError("Review scope must be ordinary or development")
    for key in ("min_context_units", "min_comparison_units", "min_positive_units",
                "min_retirement_units", "missed_for_replay", "exposure_gap"):
        if type(policy[key]) is not int or policy[key] < 1:
            raise ValueError(f"{key} must be a positive integer")
    effect = policy["meaningful_effect"]
    if isinstance(effect, bool) or not isinstance(effect, (int, float)) or not math.isfinite(effect) or not 0 < effect <= 1:
        raise ValueError("meaningful_effect must be between 0 and 1")
    if type(policy["auto_archive"]) is not bool:
        raise ValueError("auto_archive must be boolean")
    return policy


def before(row, check):
    try:
        return datetime.fromisoformat(row["at"].replace("Z", "+00:00")) <= datetime.fromisoformat(check["recorded_at"])
    except (KeyError, TypeError, ValueError):
        return False


def revision_for(check, exposures):
    """Infer a revision only from an earlier exact retrieval in the same chat."""
    if check.get("revision"):
        return check["revision"]
    session = check.get("session")
    versions = {row["sha256"] for row in exposures if session
                and row.get("session") and unit_digest(row["session"]) == session
                and row.get("sha256") and before(row, check)}
    return next(iter(versions)) if len(versions) == 1 else None


def evidence_unit(check):
    if check.get("activity") == "replay":
        return check.get("unit")
    return check.get("session") or check.get("unit")


def summarize_evidence(checks, exposures, revision, policy):
    current = [check for check in checks if revision_for(check, exposures) == revision]
    comparisons = defaultdict(list)
    observations = defaultdict(set)
    scored_sessions = set()
    different_metric = 0
    session_activities = defaultdict(set)
    for check in checks:
        if check.get("session"):
            session_activities[check["session"]].add(check.get("activity"))
    for check in current:
        unit = evidence_unit(check)
        if not unit or check.get("verification") not in ("objective", "user-feedback", "reviewed-rubric"):
            continue
        activity = check.get("activity")
        if activity == policy["scope"] and check.get("outcome") in ("met", "missed"):
            observations[unit].add(check["outcome"])
            if check.get("session"):
                scored_sessions.add(check["session"])
        if activity in ("ordinary", "development", "replay") and check.get("comparison"):
            if check["comparison"].get("metric", "criterion-quality") != policy["metric"]:
                different_metric += 1
            else:
                comparisons[unit].append(check["comparison"])

    outcome_counts = Counter("mixed" if len(values) > 1 else next(iter(values))
                             for values in observations.values())
    effects = Counter()
    threshold = policy["meaningful_effect"]
    for group in comparisons.values():
        deltas = [pair["candidate"] - pair["baseline"] for pair in group]
        guardrails = {pair["guardrails"] for pair in group}
        if "regressed" in guardrails:
            category = "guardrail-regression"
        elif "unknown" in guardrails:
            category = "unknown-guardrail"
        elif max(deltas) >= threshold - 1e-9 and min(deltas) <= -threshold + 1e-9:
            category = "conflicted"
        elif min(deltas) >= threshold - 1e-9:
            category = "positive"
        elif min(deltas) <= -threshold + 1e-9:
            category = "negative"
        else:
            category = "neutral"
        effects[category] += 1

    current_units = {(row["session"], row["task"]) for row in exposures
                     if row.get("sha256") == revision and row.get("task")}
    unversioned = {(row["session"], row["task"]) for row in exposures
                   if not row.get("sha256") and row.get("task")} - current_units
    possible_context_chats = {
        unit_digest(row["session"]) for row in exposures
        if row.get("sha256") == revision and row.get("task")
        and (policy["scope"] == "development" or row.get("workspace_activity") != "development")
        and (not session_activities[unit_digest(row["session"])]
             or policy["scope"] in session_activities[unit_digest(row["session"])])
    }
    detail = {
        "current_revision_exposures": len(current_units),
        "unversioned_exposures": len(unversioned),
        "current_revision_chats": len({session for session, _ in current_units}),
        "scored_context_units": len(observations),
        "unscored_exposed_chats": len(possible_context_chats - scored_sessions),
        "context_outcomes": dict(outcome_counts),
        "comparison_units": len(comparisons),
        "paired_effects": dict(effects),
        "other_or_unattributed_checks": len(checks) - len(current),
        "other_metric_checks": different_metric,
        "current_check_ids": [check["id"] for check in current],
    }
    return detail


def decide(evidence, policy):
    outcomes = Counter(evidence["context_outcomes"])
    effects = Counter(evidence["paired_effects"])
    compared = evidence["comparison_units"]
    if effects["guardrail-regression"]:
        return "removal-ready", "matched-regression", "A verified matched comparison lost a required behavior."
    if (compared >= policy["min_retirement_units"] and effects["negative"] + effects["neutral"] == compared):
        return "removal-ready", "insufficient-benefit", "Independent matched comparisons show no meaningful gain."
    if effects["conflicted"] or effects["unknown-guardrail"] or effects["negative"]:
        return "further-testing", "targeted-replay", "Resolve adverse, conflicting, or unverified guardrail evidence."
    if outcomes["missed"] + outcomes["mixed"] >= policy["missed_for_replay"]:
        return "further-testing", "targeted-replay", "Repeated verified criterion misses warrant investigating the failure."
    if (compared >= policy["min_comparison_units"] and effects["positive"] >= policy["min_positive_units"]
            and outcomes["met"] >= policy["min_context_units"] and not outcomes["missed"] and not outcomes["mixed"]):
        return "promotion-ready", "prepare-proposal", "Independent meaningful paired improvements and verified real-work outcomes meet the trial policy."
    if outcomes["met"] >= policy["min_context_units"]:
        return "further-testing", "targeted-replay", "Real-work criteria were met, but comparable evidence is still insufficient."
    if evidence["unscored_exposed_chats"] >= policy["exposure_gap"]:
        return "further-testing", "collect-outcomes", "Several exact exposures lack recorded verified outcomes; collect outcomes during normal work."
    if effects["positive"]:
        return "collecting", "observe-real-work", "There is some paired improvement; wait for corroborating independent real-work outcomes."
    return "collecting", "observe-real-work", "Await relevant versioned observations; exposure and historical notes alone are insufficient."


def trial_files(root):
    return sorted(file for directory in (root / "memory", root / "codex/memory")
                  for file in directory.glob("*.md")
                  if file.name not in ("MEMORY.md", "README.md", "INDEX.md"))


def review_trials(root, changes, rows, config):
    by_change = {change["id"]: change for change in changes}
    for file in trial_files(root):
        try:
            fields = metadata(file)
            if fields.get("lifecycle") != "hypothesis" or not fields.get("evidence_change"):
                continue
            path = file.relative_to(root).as_posix()
            revision = sha256(file.read_bytes()).hexdigest()
        except (OSError, ValueError):
            continue
        identifier = fields["evidence_change"]
        try:
            policy = policy_for(config, identifier)
        except (TypeError, ValueError, AttributeError) as error:
            yield {"change": identifier, "path": path, "revision": revision, "criterion": None,
                   "policy": dict(DEFAULT_POLICY), "evidence": {},
                   "decision": "further-testing", "next_action": "configure-policy",
                   "reason": str(error)}
            continue
        related = [row for row in rows if row.get("scope") == "personal" and row.get("path") == path]
        change = by_change.get(identifier)
        evidence = summarize_evidence(change["checks"] if change else [], related, revision, policy)
        decision, action, reason = decide(evidence, policy) if change else (
            "further-testing", "define-criterion", "The trial has no corresponding evidence definition.")
        yield {"change": identifier, "path": path, "revision": revision,
               "criterion": change["criterion"] if change else None, "policy": policy,
               "evidence": evidence, "decision": decision, "next_action": action, "reason": reason}


def archive_trial(root, entry):
    """Retire a saved, unchanged personal revision without destroying its history."""
    source = root / entry["path"]
    target = source.parent / "retired" / f"{source.stem}-{entry['revision'][:12]}.md"
    retired = root / "evidence/retirements.json"
    if git(root, "ls-files", "--error-unmatch", entry["path"], check=False).returncode:
        return "pending: save the active hypothesis first"
    selected = [entry["path"], target.relative_to(root).as_posix(), retired.relative_to(root).as_posix()]
    if git(root, "status", "--porcelain", "--", *selected).stdout.strip():
        return "pending: existing personal edits overlap the archive"
    if target.exists() or source.is_symlink() or not source.is_file() or sha256(source.read_bytes()).hexdigest() != entry["revision"]:
        return "pending: the reviewed revision changed or the archive already exists"
    history = read_json(retired, [])
    if not isinstance(history, list):
        return "pending: retirement history is not a list"
    # Preserve the byte-exact original and its supporting evidence in personal history.
    target.parent.mkdir(parents=True, exist_ok=True)
    source.rename(target)
    if source.exists():
        return "pending: concurrent edit detected; archived copy preserved"
    if sha256(target.read_bytes()).hexdigest() != entry["revision"]:
        target.rename(source)
        return "pending: the file changed during archival"
    history.append({**entry, "archived_path": selected[1], "archived_at": datetime.now(timezone.utc).isoformat()})
    try:
        write_json(retired, history)
    except OSError:
        target.rename(source)
        raise
    from marble import build_indexes, save
    try:
        build_indexes(root)
        save(root, selected, "Retire hypothesis after autonomous evidence review")
    except (OSError, ValueError, subprocess.CalledProcessError):
        return "archived; personal save pending"
    return "archived and saved locally"


def run_review(root=None, *, apply=False, report_path=REPORT, history_path=HISTORY, lock_path=LOCK,
               native_log=NATIVE_LOG, recovery_log=RECOVERY_LOG):
    root = (root or state_root()).resolve()
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return read_json(report_path, {"trials": [], "busy": True})
        config = read_json(root / "config/hypothesis-review.json", {})
        ledger = root / "evidence/history.jsonl"
        changes = load_history(ledger) if ledger.is_file() else []
        native = read_events(native_log)
        workspaces = {(row["agent"], row["session"], row.get("task")): row.get("workspace_activity")
                      for row in native if row["event"] == "task"}
        rows = [{**row, "workspace_activity": workspaces.get((row["agent"], row["session"], row.get("task")))}
                for row in native if row["event"] == "access"]
        rows.extend(read_recovery(recovery_log).values())
        trials = list(review_trials(root, changes, rows, config))
        if apply:
            for entry in trials:
                if entry["decision"] == "removal-ready" and entry["policy"]["auto_archive"]:
                    entry["archive"] = archive_trial(root, entry)
                    if entry["archive"].startswith("archived"):
                        entry["decision"] = "retired"
        previous = read_json(report_path, {})
        prior = {row["change"]: row for row in previous.get("trials", [])}
        timestamp = datetime.now(timezone.utc).isoformat()
        for entry in trials:
            earlier = prior.get(entry["change"], {})
            if any(entry.get(key) != earlier.get(key) for key in ("revision", "decision", "next_action", "policy")):
                append_jsonl(history_path, {"at": timestamp, "change": entry["change"], "revision": entry["revision"],
                                          "decision": entry["decision"], "next_action": entry["next_action"],
                                          "evidence": entry["evidence"], "policy": entry["policy"]})
        result = {"generated": timestamp, "trials": trials,
                  "decision_counts": dict(Counter(row["decision"] for row in trials)),
                  "retirements": read_json(root / "evidence/retirements.json", [])}
        write_json(report_path, result)
        return result


def review_notice(report_path=REPORT, notice_path=NOTICE):
    """Surface new actionable decisions once, at the next normal startup."""
    try:
        if os.environ.get("MARBLE_REVIEW_DISABLE_BACKGROUND") == "1":
            return
        report = read_json(report_path, {})
        actions = {(row["change"], row["revision"], row["decision"], row["next_action"])
                   for row in report.get("trials", []) if row["decision"] != "collecting"}
        actions.update((row["change"], row["revision"], "retired", row["next_action"])
                       for row in report.get("retirements", []))
        actions = sorted(actions)
        old = read_json(notice_path, {})
        fingerprint = sha256(json.dumps(actions).encode()).hexdigest()
        if fingerprint == old.get("fingerprint"):
            return
        write_json(notice_path, {"fingerprint": fingerprint})
        if actions:
            counts = Counter(action[2] for action in actions)
            print("Marble review: " + ", ".join(f"{count} {decision}" for decision, count in sorted(counts.items()))
                  + ". Inspect with marble.py review-hypotheses.")
    except (OSError, ValueError, TypeError, KeyError):
        pass


def schedule_review(force=False):
    try:
        # The configured worker itself takes a nonblocking lock; ordinary tasks never wait for review.
        if os.environ.get("MARBLE_REVIEW_DISABLE_BACKGROUND") == "1" or state_root(required=False) == ROOT:
            return
        if not force and REPORT.exists() and datetime.now(timezone.utc).timestamp() - REPORT.stat().st_mtime < 60:
            return
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--apply", "--recover"],
                         cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except (OSError, ValueError):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--recover", action="store_true")
    args = parser.parse_args()
    if args.recover:
        from marble_retrieval import recover
        recover()
    print(json.dumps(run_review(apply=args.apply), indent=2))


if __name__ == "__main__":
    main()
