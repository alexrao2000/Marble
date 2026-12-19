#!/usr/bin/env python3
"""Record how Claude Code sessions use Marble's memories and observations.

  memory-use.py log      SessionEnd hook: read the hook's JSON on stdin and log that session
  memory-use.py catch-up log sessions the hook missed, from transcripts still on disk
  memory-use.py report   summarize the log (catches up first)

The log is .private/memory-use.jsonl, which Git ignores. It keeps entry names, counts, sizes, times,
the model and the project folder's name, and never prompts or replies. A resumed session is logged
again, and the report uses its last record.

A lookup is a Read, Grep or Glob under memory/ or observations/, or a shell command that names Marble
and one of its entries. Sessions that edit Marble are marked `maintenance`, because their lookups are
not recall. `lookup_seconds` is the whole model turn when a turn only looks things up, and otherwise
just the time the lookup calls ran. The log shows what was opened. It cannot show what was missed.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / ".private" / "memory-use.jsonl"
TRANSCRIPTS = Path.home() / ".claude" / "projects"
INDEXES = ("memory/MEMORY.md", "observations/INDEX.md")
NOT_ENTRIES = ("MEMORY.md", "INDEX.md", "README.md")
IDLE_SECONDS = 600


def clock(event):
    return datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00")).timestamp()


def lookups(call, root, names):
    """Return the Marble paths a tool call looked up, or None when it was something else."""
    used, marble = call.get("input") or {}, str(root)
    if call["name"] == "Read":
        path = str(used.get("file_path", ""))
        return [path[len(marble) + 1:]] if path.startswith((f"{marble}/memory/", f"{marble}/observations/")) else None
    if call["name"] in ("Grep", "Glob"):
        path = str(used.get("path", ""))
        return [] if re.match(re.escape(marble) + r"(/memory|/observations)?(/|$)", path) else None
    if call["name"] == "Bash" and marble in str(used.get("command", "")):
        found = sorted({names[name] for name in re.findall(r"[\w-]+\.md", used["command"]) if name in names})
        return found or None
    return None


def edits(call, root):
    used, marble = call.get("input") or {}, str(root)
    if call["name"] in ("Edit", "Write"):
        return str(used.get("file_path", "")).startswith((f"{marble}/memory/", f"{marble}/observations/"))
    return call["name"] == "Bash" and marble in str(used.get("command", "")) and "git commit" in used["command"]


def marble_at(root, when):
    """Return main's commit, index sizes and entry paths as they were when the session started."""
    def git(*args):
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout.strip()
    try:
        commit = git("rev-list", "-1", f"--before={when}", "main")
        sizes = {name: int(git("cat-file", "-s", f"{commit}:{name}")) for name in INDEXES}
        return commit[:7], sizes, git("ls-tree", "--name-only", commit, "memory/", "observations/").splitlines()
    except (OSError, subprocess.CalledProcessError, ValueError):
        return None, {}, []


def summarize(transcript, root=ROOT):
    """Reduce one transcript to a record, or None when the model never replied."""
    events = []
    with open(transcript, encoding="utf-8") as source:
        for line in source:
            try:
                event = json.loads(line)
            except ValueError:
                continue  # A session that is still open can end on a partial line.
            if event.get("type") in ("user", "assistant") and event.get("timestamp") and not event.get("isSidechain"):
                events.append(event)

    turns, results, models, previous = {}, {}, Counter(), None
    for event in events:
        message = event.get("message") or {}
        content = message.get("content")
        blocks = [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []
        if event["type"] == "assistant" and message.get("id") and message.get("model") != "<synthetic>":
            turn = turns.setdefault(message["id"], {"start": previous or clock(event), "calls": [], "other": False})
            turn["usage"] = message.get("usage") or {}  # Each block repeats its turn's usage.
            models[message.get("model")] += 1
            for block in blocks:
                if block.get("type") == "tool_use":
                    turn["calls"].append((block, clock(event)))
                elif block.get("type") == "text" and block.get("text", "").strip():
                    turn["other"] = True
        for block in blocks:
            if block.get("type") == "tool_result":
                body = block.get("content")
                size = len(body) if isinstance(body, str) else sum(len(part.get("text", "")) for part in body or [] if isinstance(part, dict))
                results[block["tool_use_id"]] = (clock(event), size)
        previous = clock(event)
    if not turns:
        return None
    commit, indexes, past = marble_at(root, events[0]["timestamp"])
    present = [f"{folder}/{path.name}" for folder in ("memory", "observations") for path in (root / folder).glob("*.md")]
    names = {Path(path).name: path for path in past + present if path.endswith(".md") and Path(path).name not in NOT_ENTRIES}

    opened, count, seconds, characters, output, maintenance = Counter(), 0, 0.0, 0, 0, False
    for turn in turns.values():
        found = [(call, at, lookups(call, root, names)) for call, at in turn["calls"]]
        maintenance = maintenance or any(edits(call, root) for call, _, _ in found)
        hits = [(call, at, paths) for call, at, paths in found if paths is not None]
        if not hits:
            continue
        count += len(hits)
        ends = []
        for call, at, paths in hits:
            opened.update(path for path in paths if Path(path).name not in NOT_ENTRIES)
            end, size = results.get(call["id"], (at, 0))
            ends.append(end)
            characters += size
        only_lookups = len(hits) == len(found) and not turn["other"]
        if only_lookups:
            output += turn["usage"].get("output_tokens", 0)
        seconds += min(IDLE_SECONDS, max(0, max(ends) - (turn["start"] if only_lookups else min(at for _, at, _ in hits))))

    def context(usage):
        return sum(usage.get(key) or 0 for key in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))

    sizes = [context(turn["usage"]) for turn in turns.values()]
    return {"session": Path(transcript).stem, "started": events[0]["timestamp"], "ended": events[-1]["timestamp"],
            "project": Path(events[0].get("cwd") or "unknown").name, "model": models.most_common(1)[0][0],
            "marble": commit, "index_bytes": indexes, "turns": len(turns), "lookups": count,
            "opened": dict(sorted(opened.items())), "lookup_seconds": round(seconds, 1), "lookup_characters": characters,
            "lookup_output_tokens": output, "first_context_tokens": sizes[0], "peak_context_tokens": max(sizes),
            "maintenance": maintenance}


def load(log):
    """Return the last record for each session."""
    records = {}
    if log.exists():
        for line in log.read_text(encoding="utf-8").splitlines():
            try:
                record = json.loads(line)
                records[record["session"]] = record
            except (ValueError, KeyError):
                continue
    return records


def append(log, record):
    log.parent.mkdir(parents=True, exist_ok=True)
    record["logged"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(log, "a", encoding="utf-8") as target:
        target.write(json.dumps(record) + "\n")


def catch_up(log, transcripts=TRANSCRIPTS, root=ROOT):
    known, added = load(log), 0
    for path in sorted(transcripts.glob("*/*.jsonl")):
        seen = known.get(path.stem)
        if seen and path.stat().st_mtime <= datetime.fromisoformat(seen["logged"]).timestamp():
            continue
        record = summarize(path, root)
        if record and not (seen and seen["ended"] == record["ended"]):
            append(log, record)
            added += 1
    return added


def report(records, root=ROOT):
    recall = [record for record in records if not record["maintenance"]]
    used = [record for record in recall if record["lookups"]]
    opened = Counter(name for record in recall for name in record["opened"])
    names = {f"{folder}/{path.name}" for folder in ("memory", "observations")
             for path in (root / folder).glob("*.md") if path.name not in NOT_ENTRIES}
    sizes = {name: (root / name).stat().st_size for name in INDEXES if (root / name).exists()}
    result = {"sessions": len(records), "maintenance_sessions": len(records) - len(recall), "sessions_with_lookups": len(used),
              "index_bytes_now": sizes, "most_opened": opened.most_common(10),
              "entries": len(names), "entries_never_opened": len(names - set(opened)), "models": {}}
    if used:
        result["median_lookup_seconds"] = median(record["lookup_seconds"] for record in used)
        result["median_lookups"] = median(record["lookups"] for record in used)
        result["median_lookup_characters"] = median(record["lookup_characters"] for record in used)
    for model in sorted({record["model"] for record in recall}):
        mine = [record for record in recall if record["model"] == model]
        result["models"][model] = {"sessions": len(mine), "with_lookups": sum(record["lookups"] > 0 for record in mine)}
    return result


def show(result):
    print(f"{result['sessions']} sessions, {result['maintenance_sessions']} of them editing Marble and left out below")
    print("Indexes now: " + ", ".join(f"{name} {size / 1000:.1f} KB" for name, size in result["index_bytes_now"].items()))
    print(f"Sessions that looked something up: {result['sessions_with_lookups']}")
    if "median_lookups" in result:
        print(f"In those, the median was {result['median_lookups']:g} lookups, {result['median_lookup_seconds']:g} seconds "
              f"and {result['median_lookup_characters']:,g} characters read")
    for model, row in result["models"].items():
        print(f"  {model}: {row['with_lookups']} of {row['sessions']}")
    print(f"Never opened: {result['entries_never_opened']} of {result['entries']} entries (unused or overlooked; the log can't tell)")
    for name, total in result["most_opened"]:
        print(f"  {total:3} sessions  {name}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Record and report how sessions use Marble.")
    parser.add_argument("command", choices=("log", "catch-up", "report"))
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args(argv)
    if args.command == "log":
        record = summarize(json.load(sys.stdin)["transcript_path"])
        if record:
            append(LOG, record)
        return 0
    added = catch_up(LOG)
    if args.command == "catch-up":
        print(f"memory-use: logged {added} session(s)")
        return 0
    result = report(list(load(LOG).values()))
    print(json.dumps(result, indent=2)) if args.json else show(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
