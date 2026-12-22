"""Paths, memory indexes, and the personal Git working copy used by Marble."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
CONFIG = Path(os.environ.get("MARBLE_CONFIG", Path.home() / ".config/marble/config.json")).expanduser()
INDEXES = ("memory/MEMORY.md", "codex/MEMORY.md", "observations/INDEX.md")
NATIVE_LINES = 200
NATIVE_BYTES = 25 * 1024
STORE_ROOTS = ("memory", "codex/memory", "codex/rules", "observations", "skills", "config", "projects", "evidence")


def git_common_directory(workspace):
    """Recognize a checkout and its linked worktrees without relying on its name."""
    path = Path(workspace).expanduser().resolve()
    for directory in (path, *path.parents):
        marker = directory / ".git"
        if marker.is_dir():
            return marker.resolve()
        if marker.is_file():
            try:
                pointer = marker.read_text().strip()
                if not pointer.startswith("gitdir: "):
                    return None
                git_dir = (directory / pointer.removeprefix("gitdir: ")).resolve()
                common = git_dir / "commondir"
                return (git_dir / common.read_text().strip()).resolve() if common.is_file() else git_dir
            except OSError:
                return None
    return None


def development_workspace(cwd, personal, package=ROOT):
    if not cwd:
        return False
    path = Path(cwd).expanduser().resolve()
    if any(path.is_relative_to(Path(root).resolve()) for root in (personal, package)):
        return True
    common = git_common_directory(path)
    return common is not None and common == git_common_directory(package)


def read_json(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def write_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as out:
        out.write(content)
        temporary = Path(out.name)
    try:
        temporary.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o600)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def write_json(path, value):
    write_text(path, json.dumps(value, indent=2, sort_keys=True) + "\n")


def config(required=True):
    data = read_json(CONFIG)
    if data is None and required:
        raise ValueError("Marble is not initialized. Run scripts/marble.py init first.")
    if data is not None and data.get("version") != 1:
        raise ValueError("Unsupported Marble configuration version")
    return data


def state_root(required=True):
    data = config(required)
    return validate_state(Path(data["state"])) if data else ROOT


def personal_location(path):
    path = path.expanduser().resolve()
    if path == ROOT or ROOT in path.parents or path in ROOT.parents:
        raise ValueError("Personal state must be outside the public harness checkout")
    return path


def validate_state(path):
    path = personal_location(path)
    if read_json(path / ".marble-state.json", {}).get("version") != 1:
        raise ValueError("Not a supported Marble personal state directory")
    return path


def git(root, *args, env=None, check=True):
    return subprocess.run(["git", "-C", str(root), *args], text=True, capture_output=True,
                          check=check, env=env)


def git_output(root, *args, **kwargs):
    return git(root, *args, **kwargs).stdout.strip()


def metadata(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.S)
    if not match:
        raise ValueError(f"{path.name}: missing memory frontmatter")
    fields = {}
    for key, value in re.findall(r"^ *([a-z_]+):[ \t]*(.+?) *$", match[1], re.M):
        if value.startswith('"') and value.endswith('"'):
            try:
                value = json.loads(value)
            except ValueError:
                value = value[1:-1]
        elif value.startswith("'") and value.endswith("'"):
            value = value[1:-1].replace("''", "'")
        fields[key] = value
    return fields


def memory_index(folder, prefix=""):
    lines = []
    for path in sorted(folder.glob("*.md")):
        if path.name in ("MEMORY.md", "README.md", "INDEX.md"):
            continue
        fields = metadata(path)
        if fields.get("status") in ("retired", "superseded"):
            continue
        if not fields.get("name") or not fields.get("description"):
            raise ValueError(f"{path.name}: memory requires a name and description")
        title = fields["name"].replace("[", "\\[").replace("]", "\\]")
        lines.append(f"- [{title}]({prefix}{path.name}) — {fields['description']}\n")
    return "".join(lines) or "# Memory\n\n(No entries yet.)\n"


def budget(path):
    raw = path.read_bytes()
    return {"path": str(path), "lines": len(raw.splitlines()), "bytes": len(raw),
            "over_native_limit": len(raw.splitlines()) > NATIVE_LINES or len(raw) > NATIVE_BYTES}


def personal_indexes(root, check=False):
    pairs = [(root / "memory/MEMORY.md", memory_index(root / "memory")),
             (root / "codex/MEMORY.md", memory_index(root / "codex/memory", "memory/"))]
    changed = []
    for path, contents in pairs:
        if not path.exists() or path.read_text() != contents:
            changed.append(str(path.relative_to(root)))
            if not check:
                write_text(path, contents)
    return changed


def allowed_path(path):
    return path in (".gitignore", ".marble-state.json", "packages.json", *INDEXES) or any(
        path == parent or path.startswith(parent + "/") for parent in STORE_ROOTS)


def safe_relative(root, value):
    path = Path(value)
    if path.is_absolute():
        path = path.relative_to(root)
    if ".." in path.parts or not allowed_path(path.as_posix()):
        raise ValueError(f"Not a personal-state path: {value}")
    if any((root / part).is_symlink() for part in path.parents):
        raise ValueError(f"Symlink directory cannot be saved: {value}")
    if (root / path).is_symlink() and not safe_skill_link(root, path):
        raise ValueError(f"Unsafe symlink: {value}")
    return path.as_posix()


def safe_skill_link(root, path):
    path = Path(path)
    if len(path.parts) < 3 or path.parts[0] != "skills":
        return False
    link = root / path
    destination = Path(os.readlink(link))
    return not destination.is_absolute() and (root / "skills" / path.parts[1]).resolve() in link.resolve().parents
