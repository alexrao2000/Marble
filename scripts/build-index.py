#!/usr/bin/env python3
"""Write observations/INDEX.md from the entries.

Each entry's frontmatter holds its index line (`index`) and its subject (`group`).
observations/groups.json orders the subjects and sets each layout: `flat` puts every fact in
INDEX.md, and `nested` moves a subject's facts to observations/index/<group>.md.

  build-index.py                        rewrite the index
  build-index.py --check                fail if the index is out of date
  build-index.py --layout godot=nested  change one subject's layout, then rewrite
"""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
LAYOUTS = ("flat", "nested")
INTRO = """# Observations index

Measured behaviors that documentation leaves out or gets wrong, grouped by subject. If a line could
bear on the question or task, open that entry before you answer or act, even if you think you know
the answer. Each entry gives the system version, date, evidence and what to do. Run its re-check
before relying on it if it is older than its `recheck_after_days`.
"""


def read_entry(path):
    match = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S)
    if not match:
        raise ValueError(f"{path.name}: missing frontmatter")
    fields = dict(re.findall(r"^ *([a-z_]+): *(.+?) *$", match[1], re.M))
    missing = [key for key in ("index", "group", "observed", "status") if key not in fields]
    if missing:
        raise ValueError(f"{path.name}: missing {', '.join(missing)}")
    return {"file": path.name, **fields}


def load(folder):
    groups = json.loads((folder / "groups.json").read_text(encoding="utf-8"))
    entries = [read_entry(path) for path in sorted(folder.glob("*.md")) if path.name not in ("INDEX.md", "README.md")]
    retired = [read_entry(path) for path in sorted((folder / "retired").glob("*.md")) if path.name != "README.md"]
    known = {group["id"] for group in groups}
    for group in groups:
        if group["layout"] not in LAYOUTS:
            raise ValueError(f"groups.json: {group['id']} layout must be flat or nested")
    for entry in entries:
        if entry["group"] not in known:
            raise ValueError(f"{entry['file']}: unknown group {entry['group']}")
        if entry["status"] != "active":
            raise ValueError(f"{entry['file']}: move {entry['status']} entries to retired/")
    return groups, entries, retired


def lines(entries, prefix=""):
    newest = sorted(sorted(entries, key=lambda entry: entry["file"]), key=lambda entry: entry["observed"], reverse=True)
    return "".join(f"- [{entry['index']}]({prefix}{entry['file']})\n" for entry in newest)


def render(folder, overrides=None):
    """Return the text of every generated file, keyed by path relative to the observations folder."""
    groups, entries, retired = load(folder)
    if overrides:
        groups = [{**group, "layout": overrides.get(group["id"], group["layout"])} for group in groups]
    files, index = {}, INTRO
    for group in groups:
        members = [entry for entry in entries if entry["group"] == group["id"]]
        if not members:
            continue
        index += f"\n## {group['title']}\n\n"
        if group["layout"] == "flat":
            index += lines(members)
            continue
        files[f"index/{group['id']}.md"] = f"# {group['title']}\n\nOpen every entry that could bear on the task.\n\n{lines(members, '../')}"
        index += (f"- [{group['title']}](index/{group['id']}.md): {len(members)} measured behaviors. {group['covers']}.\n"
                  "  Open this list before any question or task on these, even if you think you know the answer.\n")
    files["INDEX.md"] = index + "\n## Retired\n\n" + (lines(retired, "retired/") or "(none)\n")
    return files


def stale(folder):
    files = render(folder)
    changed = [name for name, text in files.items()
               if not (folder / name).exists() or (folder / name).read_text(encoding="utf-8") != text]
    extra = [f"index/{path.name}" for path in (folder / "index").glob("*.md") if f"index/{path.name}" not in files]
    return files, changed, extra


def main(argv=None, folder=None):
    parser = argparse.ArgumentParser(description="Write the observations index from its entries.")
    parser.add_argument("--root", type=Path, help="memory working-copy root")
    parser.add_argument("--check", action="store_true", help="fail if the index is out of date")
    parser.add_argument("--layout", metavar="GROUP=LAYOUT", help="set one subject to flat or nested")
    args = parser.parse_args(argv)
    if folder is None:
        from marble_state import state_root
        folder = (args.root or state_root(required=False)) / "observations"
    try:
        if args.layout and not args.check:
            name, _, layout = args.layout.partition("=")
            groups = json.loads((folder / "groups.json").read_text(encoding="utf-8"))
            match = [group for group in groups if group["id"] == name]
            if not match or layout not in LAYOUTS:
                raise ValueError(f"use one of {', '.join(group['id'] for group in groups)} with =flat or =nested")
            match[0]["layout"] = layout
            (folder / "groups.json").write_text(json.dumps(groups, indent=2) + "\n", encoding="utf-8")
        files, changed, extra = stale(folder)
    except ValueError as error:
        print(f"build-index: {error}", file=sys.stderr)
        return 1
    if args.check:
        if changed or extra:
            print(f"build-index: out of date: {', '.join(changed + extra)}; run python3 scripts/build-index.py", file=sys.stderr)
            return 1
        return 0
    for name in changed:
        (folder / name).parent.mkdir(exist_ok=True)
        (folder / name).write_text(files[name], encoding="utf-8")
    for name in extra:
        (folder / name).unlink()
    print(f"build-index: INDEX.md is {len(files['INDEX.md'].encode())} bytes; updated {', '.join(changed + extra) or 'nothing'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
