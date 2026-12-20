"""Copy committed package files into editable memory and track their upstream hashes."""
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess

from marble_state import ROOT, git_output, read_json, write_json, safe_skill_link

PACKAGES = ("preferences", "observations", "skills", "configuration")


def digest(content):
    return sha256(content).hexdigest()


def committed(source, revision, relative):
    return subprocess.check_output(["git", "-C", str(source), "show", f"{revision}:{relative}"])


def indexed_paths(source, revision, index):
    text = committed(source, revision, index).decode()
    return [str((Path(index).parent / link).as_posix()) for link in re.findall(
        r"\]\(([^)]+\.md)\)", text) if not link.startswith(("/", "http", "../"))]


def package_files(source, name, revision):
    if name == "preferences":
        return indexed_paths(source, revision, "memory/MEMORY.md") + indexed_paths(source, revision, "codex/MEMORY.md")
    if name == "observations":
        return [p for p in git_output(source, "ls-tree", "-r", "--name-only", revision, "observations").splitlines()
                if p.endswith(".md") and Path(p).name != "INDEX.md" and "index" not in Path(p).parts] + ["observations/groups.json"]
    if name == "skills":
        return [p for p in git_output(source, "ls-tree", "-r", "--name-only", revision, "skills").splitlines()
                if not p.startswith("skills/marble-init/")]
    if name == "configuration":
        return ["config/preferences.md"] + git_output(source, "ls-tree", "-r", "--name-only", revision, "codex/rules").splitlines()
    raise ValueError(f"Unknown package: {name}")


def import_package(state, name, source=ROOT, keep_local=False):
    ledger_path = state / "packages.json"
    ledger = read_json(ledger_path, {"version": 1, "packages": {}})
    entry = ledger["packages"].setdefault(name, {"source": "Marble", "files": {}})
    upstream = entry["files"]
    revision = git_output(source, "rev-parse", "HEAD")
    files = package_files(source, name, revision)
    modes = {line.split("\t", 1)[1]: line.split(" ", 1)[0]
             for line in git_output(source, "ls-tree", "-r", revision).splitlines() if "\t" in line}
    conflicts, updated = [], []
    for relative in files:
        target = state / relative
        path = Path(relative)
        if path.is_absolute() or ".." in path.parts or any((state / parent).is_symlink() for parent in path.parents):
            raise ValueError(f"Unsafe package path: {relative}")
        content = committed(source, revision, relative)
        mode = modes[relative]
        source_link = mode == "120000"
        if source_link:
            link = Path(content.decode())
            resolved = (target.parent / link).resolve()
            if link.is_absolute() or path.parts[0] != "skills" or (state / "skills" / path.parts[1]).resolve() not in resolved.parents:
                raise ValueError(f"Unsafe package symlink: {relative}")
        if target.is_symlink() and not safe_skill_link(state, path):
            raise ValueError(f"Unsafe local package symlink: {relative}")
        incoming = digest(b"symlink:" + content if source_link else content)
        previous = upstream.get(relative, {}).get("sha256")
        current = (digest(b"symlink:" + os.readlink(target).encode()) if target.is_symlink()
                   else digest(target.read_bytes()) if target.is_file() else None)
        if incoming == previous:
            continue
        if current not in (incoming, previous) and (current is not None or previous is not None):
            if not keep_local:
                conflicts.append(relative)
                continue
        elif current != incoming:
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.is_symlink():
                target.unlink()
            if source_link:
                target.unlink(missing_ok=True)
                target.symlink_to(content.decode())
            else:
                target.write_bytes(content)
                target.chmod(0o755 if mode == "100755" else 0o644)
            updated.append(relative)
        upstream[relative] = {"sha256": incoming, "revision": revision, "mode": mode}
    # Upstream removals are left in the working copy for an explicit local decision.
    removed = sorted(set(upstream) - set(files))
    write_json(ledger_path, ledger)
    return {"updated": updated, "conflicts": conflicts, "upstream_removed": removed}
