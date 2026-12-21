"""Backfill observed skill usage from local native transcripts without retaining content."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re

from marble_access import LOG, CLAUDE_HOME, CODEX_HOME, observed_paths, read_events, skill_path, skill_record, successful, valid_skill, shell_paths
from marble_telemetry import append_jsonl


def records(path):
    with path.open("rb") as stream:
        for line in stream:
            yield line


def parse(line):
    try:
        return json.loads(line)
    except (ValueError, UnicodeError):
        return None


def shell_commands(source):
    """Recognize literal exec_command inputs in Codex desktop tool calls."""
    if not isinstance(source, str) or "exec_command" not in source:
        return
    pattern = r'\bexec_command\s*\(\s*\{[^{}]*?\bcmd\s*:\s*("(?:\\.|[^"\\])*"|\x27(?:\\.|[^\x27\\])*\x27|`(?:\\.|[^`\\])*`)'
    for match in re.finditer(pattern, source, re.DOTALL):
        literal = match.group(1)
        if literal.startswith('"'):
            try:
                yield json.loads(literal)
            except ValueError:
                continue
        elif "${" not in literal:
            yield literal[1:-1].replace("\\n", "\n").replace("\\t", "\t").replace("\\`", "`")


def names_for_tool(tool, cwd):
    payload = {"tool_name": tool.get("name"), "tool_input": tool.get("input") or {},
               "cwd": cwd, "tool_response": {}}
    paths, _ = observed_paths(payload)
    return {name for path in paths if (name := skill_path(path))}


def claude_events(path):
    pending = {}
    task = None
    for line in records(path):
        event = parse(line)
        if not isinstance(event, dict) or event.get("isSidechain"):
            continue
        message = event.get("message") or {}
        content = message.get("content")
        blocks = [block for block in content if isinstance(block, dict)] if isinstance(content, list) else []
        at = event.get("timestamp")
        session = event.get("sessionId") or path.stem
        if not isinstance(at, str) or not isinstance(session, str):
            continue
        if event.get("type") == "user":
            if not any(block.get("type") == "tool_result" for block in blocks) and not event.get("isMeta"):
                task = event.get("turnPromptId") or event.get("promptId") or event.get("uuid")
            for block in blocks:
                if block.get("type") == "tool_result":
                    calls = pending.pop(block.get("tool_use_id"), [])
                    if not block.get("is_error"):
                        yield from calls
        elif event.get("type") == "assistant":
            model = message.get("model")
            for block in blocks:
                if block.get("type") != "tool_use" or not isinstance(block.get("id"), str):
                    continue
                tool_id = block["id"]
                native = valid_skill((block.get("input") or {}).get("skill")) if (
                    block.get("name") == "Skill" and isinstance(block.get("input"), dict)) else None
                names = {native} if native else names_for_tool(block, event.get("cwd"))
                if names:
                    pending[tool_id] = [skill_record("claude", session, task, name,
                        "native-invocation" if native else "skill-read", tool_id, model, at)
                        for name in sorted(names)]


def codex_names(payload, cwd):
    name = payload.get("name", "")
    raw = payload.get("arguments") or payload.get("input") or ""
    if not isinstance(raw, str) or "SKILL.md" not in raw:
        return set()
    try:
        arguments = json.loads(raw)
    except ValueError:
        arguments = None
    commands = []
    if "exec_command" in name or name in ("shell", "terminal", "exec"):
        if isinstance(arguments, dict):
            command = arguments.get("cmd") or arguments.get("command")
            if isinstance(command, str):
                commands.append((command, arguments.get("workdir") or cwd))
        elif name == "exec":
            commands.extend((command, cwd) for command in shell_commands(raw))
    elif isinstance(arguments, dict) and ("read_file" in name or "read_text_file" in name):
        return names_for_tool({"name": name, "input": arguments}, cwd)
    return {skill for command, workdir in commands
            for path in shell_paths(command, Path(workdir or "."))
            if (skill := skill_path(path))}


def codex_events(path):
    session = task = model = cwd = None
    pending = {}
    for line in records(path):
        # Most native logs are tool results or reasoning. Examine only model
        # boundaries, skill-reading calls and the completions of those calls.
        if not (b'"session_meta"' in line or b'"turn_context"' in line or
                b'SKILL.md' in line or (pending and any(key.encode() in line for key in pending))):
            continue
        event = parse(line)
        if not isinstance(event, dict):
            continue
        payload = event.get("payload") or {}
        if not isinstance(payload, dict):
            continue
        kind = event.get("type")
        if kind == "session_meta":
            if payload.get("thread_source") == "guardian_review":
                return
            session = payload.get("id") or path.stem
            cwd = payload.get("cwd")
        elif kind == "turn_context":
            task = payload.get("turn_id")
            model = payload.get("model")
            cwd = payload.get("cwd") or cwd
        elif kind == "response_item" and session:
            call_id = payload.get("call_id")
            if not isinstance(call_id, str):
                continue
            if payload.get("type") in ("function_call", "custom_tool_call"):
                names = codex_names(payload, cwd)
                if names and isinstance(event.get("timestamp"), str):
                    pending[call_id] = [skill_record("codex", session, task, name, "skill-read",
                        call_id, model, event["timestamp"]) for name in sorted(names)]
            elif payload.get("type") in ("function_call_output", "custom_tool_call_output"):
                calls = pending.pop(call_id, [])
                output = payload.get("output")
                failed = isinstance(output, str) and bool(re.search(r'"exit_code"\s*:\s*[1-9]\d*', output[:4096]))
                if calls and not failed and successful({"tool_response": output}):
                    yield from calls


def write_new(events, log, existing, cutoff=None):
    added = 0
    for row in events:
        if cutoff and row["at"][:10] < cutoff:
            continue
        previous = existing.get(row["id"])
        if previous and all(previous.get(key) == row.get(key) for key in ("skill", "method", "model", "task")):
            continue
        if previous and previous.get("model") and not row.get("model"):
            row["model"] = previous["model"]
        append_jsonl(log, row)
        existing[row["id"]] = row
        added += 1
    return added


def record_transcript(path, agent, log=LOG):
    path = Path(path)
    if not path.is_file():
        return 0
    existing = {row["id"]: row for row in read_events(log) if row["event"] == "skill"}
    return write_new((claude_events if agent == "claude" else codex_events)(path), log, existing)


def catch_up(days=30, log=LOG):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    existing = {row["id"]: row for row in read_events(log) if row["event"] == "skill"}
    added = 0
    sources = [(CLAUDE_HOME / "projects", "*/*.jsonl", claude_events),
               (CODEX_HOME / "sessions", "**/rollout-*.jsonl", codex_events),
               (CODEX_HOME / "archived_sessions", "**/rollout-*.jsonl", codex_events)]
    for directory, pattern, reader in sources:
        for path in directory.glob(pattern):
            try:
                if path.stat().st_mtime >= cutoff.timestamp():
                    added += write_new(reader(path), log, existing, cutoff.date().isoformat())
            except (OSError, ValueError, TypeError):
                continue
    return added


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=30)
    args = parser.parse_args()
    if args.days < 1:
        parser.error("Days must be positive.")
    print(f"Marble skill usage: recorded {catch_up(args.days)} new or updated observations.")


if __name__ == "__main__":
    main()
