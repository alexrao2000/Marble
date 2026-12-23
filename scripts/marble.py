#!/usr/bin/env python3
"""Install and manage Marble's editable personal state using ordinary Git."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from marble_state import (CONFIG, ROOT, INDEXES, STORE_ROOTS, allowed_path, budget, config, git,
                          git_output, personal_indexes, personal_location, read_json, safe_relative, state_root,
                          validate_state, write_json, write_text, safe_skill_link)
from marble_packages import PACKAGES, import_package

IGNORE = """.private/
__pycache__/
*.pyc
.DS_Store
.env
.env.*
*.pem
*.key
*.jsonl
!evidence/history.jsonl
credentials*
secrets*
"""


def build_indexes(root, check=False):
    changed = personal_indexes(root, check)
    cmd = [sys.executable, str(ROOT / "scripts/build-index.py"), "--root", str(root)]
    if check:
        cmd.append("--check")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode or (check and changed):
        raise ValueError(result.stderr.strip() or "Outdated indexes: " + ", ".join(changed))


def init(args):
    if config(required=False):
        raise ValueError("A personal store is already configured. Use restore to select another explicitly.")
    root = personal_location(args.state)
    if root.exists() and any(root.iterdir()):
        raise ValueError("Choose an empty directory or restore an existing personal store")
    root.mkdir(parents=True, exist_ok=True)
    root.chmod(0o700)
    git(root, "init", "-b", "main")
    for key in ("user.name", "user.email"):
        if not git_output(root, "config", "--get", key, check=False):
            value = git_output(ROOT, "config", "--get", key, check=False)
            if value:
                git(root, "config", key, value)
    write_json(root / ".marble-state.json", {"version": 1})
    write_text(root / ".gitignore", IGNORE)
    for directory in ("memory", "codex/memory", "observations", "skills", "config"):
        (root / directory).mkdir(parents=True, exist_ok=True)
    write_text(root / "observations/groups.json", (ROOT / "observations/groups.json").read_text())
    write_text(root / "observations/README.md", (ROOT / "observations/README.md").read_text())
    for package in dict.fromkeys(args.inherit):
        print(json.dumps({package: import_package(root, package)}))
    build_indexes(root)
    write_json(CONFIG, {"version": 1, "state": str(root), "projects": {}})
    print(f"Initialized {root}. Review and save the files you want in Git history.")


def github_repo(url):
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?", url)
    return match.group(1) if match else None


def verify_remote(url):
    repo = github_repo(url)
    if repo:
        result = subprocess.run(["gh", "repo", "view", repo, "--json", "visibility", "--jq", ".visibility"],
                                capture_output=True, text=True, check=True)
        if result.stdout.strip() != "PRIVATE":
            raise ValueError("The configured GitHub repository must be private")
    elif "github.com" in url.lower():
        raise ValueError("Use a standard GitHub remote URL so its privacy can be checked")


def set_remote(root, url, confirmed):
    if not confirmed:
        raise ValueError("Confirm the destination is private with --confirm-private")
    verify_remote(url)
    existing = git_output(root, "remote", "get-url", "personal", check=False)
    if existing and existing != url:
        raise ValueError("A different personal remote is configured; remove it explicitly before changing destinations")
    if not existing:
        git(root, "remote", "add", "personal", url)
    data = config()
    data["remote"] = url
    write_json(CONFIG, data)


def restore(args):
    root = personal_location(args.state)
    if args.remote:
        if not args.confirm_private:
            raise ValueError("Confirm the restore destination is private with --confirm-private")
        verify_remote(args.remote)
        if root.exists() and any(root.iterdir()):
            raise ValueError("Clone into an empty directory")
        root.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "--origin", "personal", args.remote, str(root)], check=True)
    root = validate_state(root)
    existing = git_output(root, "remote", "get-url", "personal", check=False)
    if existing and not args.confirm_private:
        raise ValueError("Confirm the existing remote is private with --confirm-private")
    data = {"version": 1, "state": str(root), "projects": {}}
    if existing:
        verify_remote(existing)
        data["remote"] = existing
    write_json(CONFIG, data)
    build_indexes(root)
    print(f"Using {root}")


def sync(root):
    data = config()
    url = data.get("remote")
    if not url:
        print("sync: local-only personal state")
        return
    # Check both effective fetch and push destinations so a pushurl cannot publish elsewhere.
    for flag in ((), ("--push",)):
        urls = git_output(root, "remote", "get-url", *flag, "--all", "personal").splitlines()
        if urls != [url]:
            raise ValueError("Personal remote URL changed; synchronization refused")
    verify_remote(url)
    if git_output(root, "branch", "--show-current") != "main":
        raise ValueError("Personal synchronization requires main")
    if any((Path(git_output(root, "rev-parse", "--absolute-git-dir")) / name).exists()
           for name in ("MERGE_HEAD", "rebase-merge", "rebase-apply", "CHERRY_PICK_HEAD")):
        raise ValueError("Resolve the active Git operation before synchronization")
    if not git_output(root, "rev-parse", "--verify", "HEAD", check=False):
        raise ValueError("Save the initial personal state before synchronizing")
    # Fetch only the configured remote's main; an empty remote has no ref to fetch yet.
    remote_head = git_output(root, "ls-remote", "--heads", "personal", "refs/heads/main")
    if not remote_head:
        if git_output(root, "ls-remote", "--heads", "personal"):
            raise ValueError("Personal remote has branches but no main; inspect its history")
        git(root, "push", "personal", "HEAD:refs/heads/main")
        print("sync: created private main")
        return
    git(root, "fetch", "personal", "+refs/heads/main:refs/remotes/personal/main")
    ahead, behind = map(int, git_output(root, "rev-list", "--left-right", "--count", "HEAD...refs/remotes/personal/main").split())
    if ahead and behind:
        raise ValueError("Personal histories diverged; resolve them with Git before synchronizing")
    if behind:
        if git_output(root, "status", "--porcelain"):
            raise ValueError("Remote state has updates. Save or stash pending local edits before fast-forwarding.")
        git(root, "merge", "--ff-only", "refs/remotes/personal/main")
    if ahead:
        git(root, "push", "personal", "HEAD:refs/heads/main")
    print(f"sync: saved personal history current (pushed {ahead}, pulled {behind})")


def save(root, paths, message):
    selected = list(dict.fromkeys(safe_relative(root, path) for path in paths))
    if not selected:
        raise ValueError("Select the paths to save")
    git_dir = Path(git_output(root, "rev-parse", "--absolute-git-dir"))
    if any((git_dir / name).exists() for name in ("MERGE_HEAD", "rebase-merge", "rebase-apply", "CHERRY_PICK_HEAD")):
        raise ValueError("Resolve the active Git operation before saving")
    lock = git_dir / "marble-save.lock"
    lock.mkdir()
    try:
        with tempfile.TemporaryDirectory(prefix="marble-save-") as directory:
            temp = Path(directory)
            env = {**os.environ, "GIT_INDEX_FILE": str(temp / "index")}
            head = git_output(root, "rev-parse", "--verify", "HEAD", check=False)
            git(root, "read-tree", head or "--empty", env=env)
            git(root, "add", "-A", "--", *selected, env=env)
            staged = git_output(root, "ls-files", "--stage", env=env)
            if any(line.startswith("160000 ") for line in staged.splitlines()):
                raise ValueError("Personal saved state cannot contain submodules")
            if any(not allowed_path(line.split("\t", 1)[1]) for line in staged.splitlines() if "\t" in line):
                raise ValueError("Personal saved state contains a file outside the permitted data roots")
            snapshot = temp / "tree"
            snapshot.mkdir()
            git(root, "checkout-index", "--all", "--prefix=" + str(snapshot) + "/", env=env)
            for line in staged.splitlines():
                if line.startswith("120000 ") and not safe_skill_link(snapshot, Path(line.split("\t", 1)[1])):
                    raise ValueError("Only relative links confined to their own skill are permitted")
            build_indexes(snapshot)
            # Generate the saved indexes from selected files plus HEAD, independently of pending edits.
            generated = list(INDEXES)
            generated += [str(p.relative_to(snapshot)) for p in (snapshot / "observations/index").glob("*.md")]
            old_generated = git_output(root, "ls-files", "observations/index", env=env).splitlines()
            for name in set(old_generated) - set(generated):
                git(root, "update-index", "--force-remove", "--", name, env=env)
            for name in generated:
                blob = git_output(root, "hash-object", "-w", str(snapshot / name))
                git(root, "update-index", "--add", "--cacheinfo", f"100644,{blob},{name}", env=env)
            if git_output(root, "rev-parse", "--verify", "HEAD", check=False) != head:
                raise ValueError("Personal HEAD changed concurrently; retry saving")
            if git(root, "diff", "--cached", "--quiet", env=env, check=False).returncode == 0:
                print("Nothing to save")
                return
            result = git(root, "commit", "-m", message, env=env)
            # Preserve unrelated staging and restore the actual working index to the new saved version.
            git(root, "reset", "-q", "HEAD", "--", *sorted(set(selected + generated + old_generated)))
            build_indexes(root)
            print(result.stdout.strip())
    finally:
        lock.rmdir()


def promote(root, args):
    if not args.confirm_reviewed:
        raise ValueError("Public promotion requires a separate review and --confirm-reviewed")
    if args.package not in ("preferences", "observations", "skills", "configuration"):
        raise ValueError("Select a public package")
    prefixes = {"preferences": ("memory/", "codex/memory/"), "observations": ("observations/",),
                "skills": ("skills/",), "configuration": ("config/", "codex/rules/")}[args.package]
    selected = [safe_relative(root, p) for p in args.paths]
    for name in selected:
        if not name.startswith(prefixes) or not (root / name).is_file() or name in INDEXES or "/.private/" in name:
            raise ValueError(f"Not a promotable package file: {name}")
        if git_output(root, "check-ignore", "--no-index", name, check=False):
            raise ValueError(f"Ignored private file cannot be promoted: {name}")
        if args.package == "preferences":
            from marble_state import metadata
            if metadata(root / name).get("type") == "project":
                raise ValueError(f"Project memory cannot enter a public preference package: {name}")
    for name in selected:
        target = ROOT / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / name, target)
    if args.package == "observations":
        subprocess.run([sys.executable, str(ROOT / "scripts/build-index.py"), "--root", str(ROOT)], check=True)
    if args.package == "preferences":
        from marble_state import metadata
        for name in selected:
            index = ROOT / ("codex/MEMORY.md" if name.startswith("codex/") else "memory/MEMORY.md")
            link = str((ROOT / name).relative_to(index.parent))
            contents = index.read_text()
            fields = metadata(ROOT / name)
            line = f"- [{fields['name']}]({link}) — {fields['description']}"
            matching = [old for old in contents.splitlines() if f"]({link})" in old]
            if matching:
                contents = contents.replace(matching[0], line)
            else:
                contents = contents.rstrip() + "\n" + line + "\n"
            write_text(index, contents)
    print("Public package changes are in the harness working tree for separate review and publication.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("init")
    create.add_argument("--state", required=True, type=Path)
    create.add_argument("--inherit", choices=PACKAGES, nargs="*", default=[])
    recover = commands.add_parser("restore")
    recover.add_argument("--state", required=True, type=Path)
    recover.add_argument("--remote")
    recover.add_argument("--confirm-private", action="store_true")
    remote = commands.add_parser("remote")
    remote.add_argument("url")
    remote.add_argument("--confirm-private", action="store_true")
    commands.add_parser("status")
    commands.add_parser("sync")
    indexes = commands.add_parser("index")
    indexes.add_argument("--check", action="store_true")
    indexes.add_argument("--consider-layout", action="store_true")
    package = commands.add_parser("import")
    package.add_argument("package", choices=PACKAGES)
    package.add_argument("--keep-local", action="store_true")
    commit = commands.add_parser("save")
    commit.add_argument("-m", "--message", required=True)
    commit.add_argument("paths", nargs="+")
    commit.add_argument("--automatic", action="store_true")
    commit.add_argument("--evidence", type=Path)
    from evaluation_history import ACTIVITIES, RESULTS, OUTCOMES, VERIFICATIONS, GUARDRAILS, record_check
    check = commands.add_parser("record-check", help="Record a verified outcome against an existing personal trial")
    check.add_argument("--change", required=True)
    check.add_argument("--activity", choices=ACTIVITIES, required=True)
    check.add_argument("--result", choices=RESULTS, required=True)
    check.add_argument("--evidence", required=True)
    check.add_argument("--before")
    check.add_argument("--after")
    check.add_argument("--date")
    check.add_argument("--outcome", choices=OUTCOMES)
    check.add_argument("--verification", choices=VERIFICATIONS)
    check.add_argument("--revision", help="SHA-256 of the trial actually evaluated")
    check.add_argument("--unit", help="Stable independent workflow or replay-group identifier, hashed locally")
    check.add_argument("--baseline-score", type=float)
    check.add_argument("--candidate-score", type=float)
    check.add_argument("--guardrails", choices=GUARDRAILS)
    check.add_argument("--metric", help="Predeclared normalized comparison metric identifier")
    review = commands.add_parser("review-hypotheses", help="Recompute the local hypothesis review queue")
    review.add_argument("--apply", action="store_true", help="Archive eligible trials when the policy permits")
    entry = commands.add_parser("read-entry", help="Read a personal memory entry with an exact retrieval version receipt")
    entry.add_argument("path")
    publication = commands.add_parser("promote")
    publication.add_argument("package", choices=PACKAGES)
    publication.add_argument("--confirm-reviewed", action="store_true")
    publication.add_argument("paths", nargs="+")
    from marble_adapters import add_commands, dispatch
    add_commands(commands)
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            init(args)
            return 0
        if args.command == "restore":
            restore(args)
            return 0
        if args.command == "audit":
            dispatch(args, None)
            return 0
        root = state_root()
        if args.command == "remote":
            set_remote(root, args.url, args.confirm_private)
        elif args.command == "status":
            print(f"Personal state: {root}\n" + git_output(root, "status", "--short", "--branch"))
        elif args.command == "sync":
            sync(root)
            from marble_review import review_notice, schedule_review
            review_notice()
            schedule_review()
        elif args.command == "save":
            if args.automatic:
                from marble_policy import validate_automatic_save
                if not args.evidence:
                    raise ValueError("Automatic saving requires --evidence PATH")
                validate_automatic_save(root, args.paths, args.evidence)
            save(root, args.paths, args.message)
        elif args.command == "record-check":
            from marble_review import current_session, schedule_review
            session = current_session()
            unit = args.unit or (session if args.activity != "replay" else None)
            event = record_check(root / "evidence/history.jsonl", args.change, args.activity,
                                 args.result, args.evidence, args.before, args.after, args.date,
                                 outcome=args.outcome, verification=args.verification, revision=args.revision,
                                 unit=unit, session=session, baseline=args.baseline_score,
                                 candidate=args.candidate_score, guardrails=args.guardrails, metric=args.metric)
            print(json.dumps(event))
            schedule_review(force=True)
        elif args.command == "review-hypotheses":
            from marble_review import run_review
            print(json.dumps(run_review(root, apply=args.apply), indent=2))
        elif args.command == "read-entry":
            from marble_retrieval import read_entry
            read_entry(root, args.path)
        elif args.command == "index":
            build_indexes(root, args.check)
            result = {"indexes": [budget(root / name) for name in INDEXES]}
            if args.consider_layout or any(item["over_native_limit"] for item in result["indexes"]):
                from marble_policy import layout_candidates
                result["layout_considerations"] = layout_candidates(root)
            print(json.dumps(result, indent=2))
        elif args.command == "import":
            result = import_package(root, args.package, keep_local=args.keep_local)
            build_indexes(root)
            print(json.dumps(result, indent=2))
            return int(bool(result["conflicts"]))
        elif args.command == "promote":
            promote(root, args)
        else:
            dispatch(args, root)
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print("marble: " + (error.stderr.strip() if isinstance(error, subprocess.CalledProcessError) and error.stderr else str(error)), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
