#!/usr/bin/env python3
"""Record how Claude Code and Codex sessions use Marble's memories and observations.

  memory-use.py log      SessionEnd hook: read the hook's JSON on stdin and log that session
  memory-use.py catch-up log sessions the hook missed, from transcripts still on disk
  memory-use.py report   summarize the log (catches up first)

The log is .private/memory-use.jsonl, which Git ignores. It keeps entry names, counts, sizes, times,
the model and the project folder's name, and never prompts or replies. A resumed session is logged
again, and the report uses its last record.

A lookup is a Read, Grep or Glob under memory/ or observations/, or a shell command that names Marble
and one of its entries. Sessions in a Marble workspace or with detected harness edits are marked
`maintenance`. Explicit ledger-only notes do not imply maintenance; this is a
workspace/tool heuristic, not task intent. `lookup_seconds` is the whole model turn when a turn only looks things up, and otherwise
just the time the lookup calls ran. Codex measures matched tool-call durations. Both adapters report observed reads, not missed retrievals.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from hashlib import sha256
from pathlib import Path
import re
import shlex
from statistics import median
import subprocess
import sys
from marble_state import state_root, write_json, read_json, development_workspace
from marble_telemetry import append, load, hook_session

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / ".private" / "memory-use.jsonl"
TRANSCRIPTS = Path.home() / ".claude" / "projects"
SNAPSHOTS = ROOT / ".private/index-snapshots"
INDEXES = ("memory/MEMORY.md", "codex/MEMORY.md", "observations/INDEX.md")
FOLDERS = ("memory", "codex/memory", "observations", "projects")
CODEX_TRANSCRIPTS = (Path.home() / ".codex/sessions", Path.home() / ".codex/archived_sessions")
NOT_ENTRIES = ("MEMORY.md", "INDEX.md", "README.md")
IDLE_SECONDS = 600


def snapshot_path(agent, session):
    return SNAPSHOTS / (agent + "-" + sha256(session.encode()).hexdigest() + ".json")


def snapshot(root, payload, agent):
    session = hook_session(payload, agent)
    if not session:
        return
    path = snapshot_path(agent, session)
    if path.exists():
        return
    indexes = {name: (root / name).read_bytes() for name in INDEXES if (root / name).is_file()}
    commit = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    write_json(path, {"marble": commit.stdout.strip() or None,
                      "index_bytes": {name: len(content) for name, content in indexes.items()},
                      "index_sha256": {name: sha256(content).hexdigest() for name, content in indexes.items()},
                      "index_measurement": "working-copy-at-start"})


def with_snapshot(record):
    if record:
        saved = read_json(snapshot_path(record["agent"], record["session"]), {})
        record["index_measurement"] = "saved-git-history" if record.get("index_bytes") else "unknown"
        record.update(saved)
    return record


def clock(event):
    return datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00")).timestamp()


def lookups(call, root, names):
    """Return the Marble paths a tool call looked up, or None when it was something else."""
    used, marble = call.get("input") or {}, str(root)
    roots = tuple(dict.fromkeys((marble, str(ROOT))))
    if call["name"] == "Read":
        path = str(used.get("file_path", ""))
        for base in roots:
            if any(path.startswith(f"{base}/{folder}/") for folder in FOLDERS):
                return [path[len(base) + 1:]]
        native = re.search(r"/\.claude/projects/[^/]+/memory/(.+)$", path)
        return ["project-memory/" + native.group(1)] if native else None
    if call["name"] in ("Grep", "Glob"):
        path = str(used.get("path", ""))
        return [] if any(path == base or any(path.startswith(f"{base}/{folder}") for folder in FOLDERS) for base in roots) or "/.claude/projects/" in path and "/memory" in path else None
    if call["name"] == "Bash":
        command = str(used.get("command", ""))
        if not re.search(r"\b(cat|sed|head|tail|rg|grep|less|read_file)\b", command):
            return None
        if any(base in command or base == str(used.get("cwd", "")) for base in roots):
            found = {names[name] for name in re.findall(r"[\w-]+\.md", command) if name in names}
            found.update(index for index in INDEXES if index in command)
            return sorted(found) or None
        native = re.findall(r"/\.claude/projects/[^/\s]+/memory/([\w.-]+\.md)", command)
        return ["project-memory/" + path for path in native] or None
    return None


def evidence_note(command, root):
    """Exclude explicit ledger-only writes and saves from maintenance detection."""
    try:
        arguments = shlex.split(command)
    except ValueError:
        arguments = []
    for index, arg in enumerate(arguments):
        if Path(arg).name == "marble.py" and arguments[index + 1:index + 2] == ["save"]:
            # Match the actual save command contract, including an optional message.
            selected = arguments[index + 2:]
            if len(selected) == 3 and selected[0] in ("-m", "--message"):
                selected = selected[2:]
            return selected in (["evidence/history.jsonl"], [str(root / "evidence/history.jsonl")])
    ledger = str(root / "evidence/history.jsonl")
    if ledger not in command:
        return False
    remaining = command.replace(ledger, "")
    # If other Marble paths occur, leave the existing conservative edit heuristic in place.
    return not any(str(base) in remaining for base in (root, ROOT))


def patch_edits(command, root, cwd):
    targets = re.findall(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$", command, re.MULTILINE)
    if not targets:
        return any(str(base) in command for base in (root, ROOT))
    for target in targets:
        path = (Path(cwd or ".") / target.strip()).resolve()
        if path == (root / "evidence/history.jsonl").resolve():
            continue
        if development_workspace(path.parent, root, ROOT):
            return True
    return False


def edits(call, root):
    used, marble = call.get("input") or {}, str(root)
    if call["name"] in ("Edit", "Write"):
        return any(str(used.get("file_path", "")).startswith(f"{base}/{folder}/") for base in (marble, str(ROOT)) for folder in FOLDERS) or "/.claude/projects/" in str(used.get("file_path", "")) and "/memory/" in str(used.get("file_path", ""))
    if call["name"] != "Bash":
        return False
    command = str(used.get("command", ""))
    return (not evidence_note(command, root)
            and any(base in command for base in (marble, str(ROOT)))
            and bool(re.search(r"git commit|marble.py.{0,30}save|apply_patch|write_text|write_bytes", command)))


def marble_at(root, when):
    """Return main's commit, index sizes and entry paths as they were when the session started."""
    def git(*args):
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout.strip()
    try:
        commit = git("rev-list", "-1", f"--before={when}", "main")
        sizes = {}
        for name in INDEXES:
            try:
                sizes[name] = int(git("cat-file", "-s", f"{commit}:{name}"))
            except subprocess.CalledProcessError:
                pass
        return commit[:7], sizes, git("ls-tree", "--name-only", commit, "memory/", "codex/memory/", "observations/").splitlines()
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
    if commit is None and root != ROOT:
        commit, indexes, past = marble_at(ROOT, events[0]["timestamp"])
    present = [f"{folder}/{path.name}" for folder in FOLDERS for path in (root / folder).glob("*.md")]
    names = {Path(path).name: path for path in past + present if path.endswith(".md") and Path(path).name not in NOT_ENTRIES}

    opened, count, seconds, characters, output = Counter(), 0, 0.0, 0, 0
    maintenance = development_workspace(events[0].get("cwd"), root, ROOT)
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
    return {"session": Path(transcript).stem, "agent": "claude", "lookup_timing": "claude-turn-or-tool", "started": events[0]["timestamp"], "ended": events[-1]["timestamp"],
            "project": Path(events[0].get("cwd") or "unknown").name, "model": models.most_common(1)[0][0],
            "marble": commit, "index_bytes": indexes, "turns": len(turns), "lookups": count,
            "opened": dict(sorted(opened.items())), "lookup_seconds": round(seconds, 1), "lookup_characters": characters,
            "lookup_output_tokens": output, "first_context_tokens": sizes[0], "peak_context_tokens": max(sizes),
            "maintenance": maintenance}


def summarize_codex(transcript, root=ROOT):
    """Read only metadata, recognized calls and token counters from Codex JSONL."""
    started = ended = session = cwd = model = None
    calls, opened = {}, Counter()
    lookups_count = characters = turns = 0
    seconds = 0.0
    contexts = []
    maintenance = False
    names = {p.name: str(p.relative_to(root)) for folder in FOLDERS for p in (root / folder).rglob("*.md") if p.name not in NOT_ENTRIES}
    # Older sessions can refer to the public snapshot rather than the active personal store.
    names.update({p.name: str(p.relative_to(ROOT)) for folder in FOLDERS for p in (ROOT / folder).rglob("*.md") if p.name not in NOT_ENTRIES and p.name not in names})
    with open(transcript, encoding="utf-8") as stream:
        for line in stream:
            try:
                event = json.loads(line)
                at = event.get("timestamp")
                payload = event.get("payload") or {}
                kind = event.get("type")
                if not at:
                    continue
                started = started or at
                ended = at
                if kind == "session_meta":
                    if payload.get("thread_source") == "guardian_review":
                        return None
                    session = payload.get("id") or Path(transcript).stem
                    cwd = payload.get("cwd")
                    maintenance = maintenance or development_workspace(cwd, root, ROOT)
                elif kind == "turn_context":
                    model = payload.get("model") or model
                    turns += 1
                elif kind == "token_usage_record":
                    usage = payload.get("usage") or {}
                    if isinstance(usage.get("input_tokens"), int):
                        contexts.append(usage["input_tokens"])
                elif kind == "event_msg" and payload.get("type") == "token_count" and not contexts:
                    usage = (payload.get("info") or {}).get("last_token_usage") or {}
                    if isinstance(usage.get("input_tokens"), int):
                        contexts.append(usage["input_tokens"])
                elif kind == "response_item":
                    name = payload.get("name", "")
                    ptype = payload.get("type", "")
                    call_id = payload.get("call_id")
                    if ptype in ("function_call", "custom_tool_call") and call_id:
                        command = payload.get("arguments") or payload.get("input") or ""
                        if not isinstance(command, str):
                            continue
                        if name in ("exec", "exec_command", "shell", "terminal") or "exec_command" in name:
                            # Direct tool calls serialize shell arguments as JSON. Keep nested
                            # orchestrator source as a best-effort fallback.
                            try:
                                arguments = json.loads(command)
                                if isinstance(arguments, dict) and isinstance(arguments.get("cmd"), str):
                                    command = arguments["cmd"]
                            except ValueError:
                                pass
                            tool = {"name": "Bash", "input": {"command": command, "cwd": cwd}}
                            paths = lookups(tool, root, names)
                            maintenance = maintenance or bool(edits(tool, root))
                        elif "apply_patch" in name:
                            maintenance = maintenance or patch_edits(command, root, cwd)
                            paths = None
                        else:
                            paths = None
                        if paths is not None:
                            calls[call_id] = at
                            lookups_count += 1
                            opened.update(path for path in paths if Path(path).name not in NOT_ENTRIES)
                    elif ptype in ("function_call_output", "custom_tool_call_output") and call_id in calls:
                        result = payload.get("output")
                        if isinstance(result, str):
                            characters += len(result)
                        elif isinstance(result, list):
                            characters += sum(len(part.get("text", "")) for part in result if isinstance(part, dict))
                        seconds += min(IDLE_SECONDS, max(0, clock({"timestamp": at}) - clock({"timestamp": calls.pop(call_id)})))
            except (ValueError, TypeError, KeyError):
                continue
    if not session or not model or not started or not turns:
        return None
    commit, indexes, _ = marble_at(root, started)
    if commit is None and root != ROOT:
        commit, indexes, _ = marble_at(ROOT, started)
    return {"session": session, "agent": "codex", "started": started, "ended": ended,
            "project": Path(cwd or "unknown").name, "model": model, "marble": commit,
            "index_bytes": indexes, "turns": turns, "lookups": lookups_count, "opened": dict(sorted(opened.items())),
            "lookup_seconds": round(seconds, 1), "lookup_characters": characters, "lookup_output_tokens": None,
            "first_context_tokens": contexts[0] if contexts else None, "peak_context_tokens": max(contexts) if contexts else None,
            "maintenance": maintenance, "lookup_timing": "codex-tool"}


def catch_up(log, transcripts=TRANSCRIPTS, root=ROOT, agent="claude"):
    known, added = load(log), 0
    candidates = transcripts.glob("*/*.jsonl") if agent == "claude" else transcripts.rglob("*.jsonl")
    summarize_agent = summarize if agent == "claude" else summarize_codex
    for path in sorted(candidates):
        seen = known.get((agent, path.stem))
        if agent == "codex" and seen is None:
            # Rollout filenames contain the UUID after the timestamp.
            match = re.search(r"([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})$", path.stem)
            if match:
                seen = known.get((agent, match.group(1)))
        if seen and path.stat().st_mtime <= datetime.fromisoformat(seen["logged"]).timestamp():
            continue
        try:
            record = with_snapshot(summarize_agent(path, root))
        except (OSError, ValueError):
            continue
        if record and not (seen and seen["ended"] == record["ended"]):
            append(log, record)
            added += 1
    return added


def report(records, root=ROOT):
    recall = [record for record in records if not record["maintenance"]]
    used = [record for record in recall if record["lookups"]]
    opened = Counter(name for record in recall for name in record["opened"])
    names = {f"{folder}/{path.name}" for folder in FOLDERS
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
    parser.add_argument("command", choices=("start", "log", "catch-up", "report"))
    parser.add_argument("--agent", choices=("claude", "codex", "all"), default="all")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args(argv)
    root = state_root(required=False)
    if args.command == "start":
        snapshot(root, json.load(sys.stdin), "codex" if args.agent == "codex" else "claude")
        return 0
    if args.command == "log":
        path = json.load(sys.stdin).get("transcript_path")
        if path:
            record = with_snapshot((summarize_codex if args.agent == "codex" else summarize)(path, root))
            if record:
                append(LOG, record)
            # Native session completion also captures skill reads that were
            # executed through the desktop's nested tool interface.
            from marble_skill_use import record_transcript
            try:
                record_transcript(path, "codex" if args.agent == "codex" else "claude")
            except (OSError, ValueError, TypeError) as error:
                print(f"Marble skill usage skipped ({type(error).__name__})", file=sys.stderr)
        return 0
    added = 0
    if args.agent in ("claude", "all"):
        added += catch_up(LOG, root=root)
    if args.agent in ("codex", "all"):
        for folder in CODEX_TRANSCRIPTS:
            added += catch_up(LOG, folder, root, "codex")
    if args.command == "catch-up":
        print(f"memory-use: logged {added} session(s)")
        return 0
    records = [row for row in load(LOG).values() if args.agent == "all" or row["agent"] == args.agent]
    result = report(records, root)
    print(json.dumps(result, indent=2)) if args.json else show(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
