#!/usr/bin/env python3
"""Record native memory-access and turn metadata without retaining prompts or tool content."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shlex
import sys
from uuid import uuid4

from marble_state import ROOT, config, read_json, state_root, write_json, development_workspace
from marble_telemetry import append_jsonl, hook_session

LOG = ROOT / ".private/memory-access.jsonl"
ACTIVE = ROOT / ".private/memory-access-active"
CLAUDE_HOME = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")).expanduser()
CODEX_HOME = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).expanduser()
SHARED_DIRS = ("memory", "codex/memory", "observations")
LOAD_REASONS = {"session_start", "nested_traversal", "path_glob_match", "include", "compact"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def digest(value):
    return sha256(value.encode()).hexdigest()


def active_path(directory, agent, session):
    return directory / (agent + "-" + digest(session) + ".json")


def event_header(agent, session, event):
    return {"event": event, "agent": agent, "session": session, "at": now()}


def title_of(payload):
    title = payload.get("session_title")
    return title.strip()[:160] if isinstance(title, str) and title.strip() else None


def submit(payload, agent, session, log, active, root=ROOT):
    # Claude provides a submission boundary; Codex additionally supplies its native turn ID.
    path = active_path(active, agent, session)
    previous = read_json(path, {})
    turn = payload.get("turn_id") if agent == "codex" else payload.get("prompt_id")
    if turn and previous.get("task") == turn:
        return
    task = turn or uuid4().hex
    record = {**event_header(agent, session, "task"), "id": digest(f"{agent}:{session}:{task}"),
              "task": task, "number": previous.get("number", 0) + 1,
              "project": Path(payload.get("cwd") or "unknown").name,
              "workspace_activity": "development" if development_workspace(payload.get("cwd"), root, ROOT) else "other",
              "title": title_of(payload) or previous.get("title"), "model": payload.get("model")}
    append_jsonl(log, record)
    write_json(path, {"task": task, "number": record["number"], "title": record["title"],
                      "model": record["model"], "open": True, "session": session,
                      "cwd": str(Path(payload.get("cwd") or ".").resolve())})


def stop(agent, session, active):
    path = active_path(active, agent, session)
    state = read_json(path, {})
    if state.get("open"):
        write_json(path, {**state, "open": False})


def task_for(payload, agent, session, active):
    if agent == "codex" and payload.get("turn_id"):
        return payload["turn_id"]
    state = read_json(active_path(active, agent, session), {})
    return state.get("task") if state.get("open") else None


def relative_to(path, base):
    try:
        return path.relative_to(base)
    except ValueError:
        return None


def classify_shared(relative):
    name = relative.as_posix()
    if name in ("memory/MEMORY.md", "codex/MEMORY.md", "observations/INDEX.md") or name.startswith("observations/index/"):
        return "index"
    if name in ("config/preferences.md", "observations/README.md"):
        return "instruction"
    if relative.name in ("README.md", "MEMORY.md", "INDEX.md"):
        return None
    if any(name.startswith(folder + "/") for folder in SHARED_DIRS):
        return "memory"
    return None


def classify(path, root, payload):
    if path.suffix.lower() != ".md" or not path.is_file():
        return None
    path = path.resolve()
    for base, scope in ((root, "personal" if root != ROOT else "package"), (ROOT, "package")):
        relative = relative_to(path, base)
        if relative is None:
            continue
        kind = classify_shared(relative)
        if kind:
            return relative.as_posix(), scope, kind
        parts = relative.parts
        if len(parts) >= 4 and parts[0] == "projects" and parts[2] == "memory":
            return relative.as_posix(), "project", "index" if path.name == "MEMORY.md" else "memory"
    # Codex's generated memory stores can be read explicitly. Computer History extensions
    # are outside this harness instrumentation. Implicit injection has no native load event.
    for store in ("memories", "memories_v2"):
        relative = relative_to(path, CODEX_HOME / store)
        if relative and "extensions" not in relative.parts:
            kind = "index" if relative.name.lower() in ("memory.md", "index.md", "memory_summary.md") else "memory"
            return f"codex-native/{store}/{relative.as_posix()}", "codex-native", kind
    # Native per-project directories remain authoritative; record a scoped path, never the absolute home path.
    native = relative_to(path, CLAUDE_HOME / "projects")
    if native and len(native.parts) >= 3 and native.parts[1] == "memory":
        project_key = digest(native.parts[0])[:10]
        return f"project-memory/{project_key}/" + Path(*native.parts[2:]).as_posix(), "project", "index" if path.name == "MEMORY.md" else "memory"
    # Explicitly registered native directories and a custom Claude project setting are supported too.
    configured = (config(required=False) or {}).get("projects", {})
    bases = [Path(value).expanduser().resolve() for value in configured.values()]
    cwd = Path(payload.get("cwd") or ".").expanduser()
    for candidate in (cwd / ".claude/settings.local.json", cwd / ".claude/settings.json", CLAUDE_HOME / "settings.json"):
        settings = read_json(candidate, {})
        if isinstance(settings.get("autoMemoryDirectory"), str):
            bases.append(Path(settings["autoMemoryDirectory"]).expanduser().resolve())
    for base in bases:
        relative = relative_to(path, base)
        if relative:
            return f"project-memory/{digest(str(base))[:10]}/{relative.as_posix()}", "project", "index" if path.name == "MEMORY.md" else "memory"
    return None


def shell_paths(command, cwd):
    """Recognize literal Markdown operands of simple reader commands without executing them."""
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";\n&|<>()")
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return []
    # Redirects, substitutions and conditional alternatives are ambiguous. Simple pipelines
    # and && chains still identify explicit reader operands; their counts remain inferred.
    separators = {";", "\n", "&&", "|", ";\n", "\n;"}
    if any(any(ch in token for ch in "<>()&|") and token not in separators for token in tokens):
        return []
    if not tokens:
        return []
    commands = [[]]
    for token in tokens:
        if token in separators or token and all(c in ";\n" for c in token):
            commands.append([])
        else:
            commands[-1].append(token)
    paths = []
    for args in commands:
        if not args:
            continue
        executable = Path(args[0]).name
        if executable == "cd" and len(args) == 2 and "$" not in args[1]:
            cwd = (cwd / Path(args[1]).expanduser()).resolve()
            continue
        if executable not in ("cat", "head", "tail", "sed", "rg", "grep"):
            continue
        if executable == "sed" and (len(args) < 4 or args[1] != "-n" or not re.fullmatch(r"[0-9,$]+p", args[2])):
            continue
        files = args[3:] if executable == "sed" else args[1:]
        if executable in ("rg", "grep"):
            # A file listing or implicit directory search supplies no known file access.
            if "--files" in files or "--files-without-match" in files:
                continue
            operands = [arg for arg in files if not arg.startswith("-")]
            files = operands[1:]  # First non-option is the search expression for basic commands.
        for value in files:
            if value.endswith(".md") and not value.startswith("-") and not any(ch in value for ch in "$`*?[]"):
                # A simple unquoted comma list denotes multiple explicit reads.
                # Keep quoted braces and other shell expansion forms uninterpreted.
                braces = re.fullmatch(r"([^{}]*)\{([A-Za-z0-9_.:-]+(?:,[A-Za-z0-9_.:-]+)+)\}([^{}]*)", value)
                if braces and re.search(r"(?<!\S)" + re.escape(value) + r"(?=\s|$|[;|&])", command):
                    prefix, options, suffix = braces.groups()
                    operands = [prefix + option + suffix for option in options.split(",")]
                else:
                    operands = [value]
                paths.extend((cwd / Path(operand).expanduser()).resolve() for operand in operands)
    return paths


def successful(payload):
    response = payload.get("tool_response")
    if isinstance(response, dict):
        if response.get("isError") or response.get("is_error") or response.get("interrupted"):
            return False
        for key in ("exit_code", "exitCode", "returncode"):
            if key in response and response[key] not in (None, 0, "0"):
                return False
        response = response.get("output")
    if isinstance(response, str):
        # A Codex Bash completion can include exit status in its leading metadata lines.
        match = re.search(r"(?im)^\s*(?:process exited with code|exit code\s*:)\s*(-?\d+)", "\n".join(response.splitlines()[:8]))
        if match and int(match.group(1)) != 0:
            return False
    return True


def observed_paths(payload):
    tool = payload.get("tool_name", "")
    used = payload.get("tool_input") or {}
    if not isinstance(used, dict) or not successful(payload):
        return [], None
    cwd = Path(used.get("workdir") or used.get("cwd") or payload.get("cwd") or ".").expanduser()
    if tool in ("Read", "Grep", "mcp__filesystem__read_file", "mcp__filesystem__read_text_file"):
        name = used.get("file_path") or used.get("path")
        return ([(cwd / Path(name).expanduser()).resolve()], "read") if isinstance(name, str) else ([], None)
    if tool == "Bash" and isinstance(used.get("command"), str):
        return shell_paths(used["command"], cwd), "shell-read"
    return [], None


def valid_skill(name):
    return name if isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", name) else None


def skill_path(path):
    # An actual skill entrypoint identifies the skill. A search result or a
    # reference to the word SKILL.md does not establish that it was loaded.
    if path.name == "SKILL.md" and "skills" in path.parts[:-2]:
        return valid_skill(path.parent.name)
    return None


def skill_record(agent, session, task, skill, method, tool_id, model, at=None):
    identity = f"{agent}:{session}:{tool_id}:skill:{skill}" if tool_id else uuid4().hex
    return {**event_header(agent, session, "skill"), "id": digest(identity),
            "at": at or now(), "task": task, "skill": skill, "method": method,
            "model": model if isinstance(model, str) and model != "<synthetic>" else None}


def tool_model(payload, agent, session, active):
    """Read the nearest native model metadata for a skill call, never its contents."""
    if isinstance(payload.get("model"), str):
        return payload["model"]
    path = payload.get("transcript_path")
    try:
        if path:
            with open(path, "rb") as stream:
                stream.seek(0, 2)
                size = stream.tell()
                stream.seek(max(0, size - 4 * 1024 * 1024))
                lines = stream.read().splitlines()
            for line in reversed(lines):
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if agent == "claude" and payload.get("tool_use_id") and event.get("type") == "assistant":
                    message = event.get("message") or {}
                    if any(block.get("id") == payload.get("tool_use_id")
                           for block in message.get("content", []) if isinstance(block, dict)):
                        return message.get("model")
                if agent == "codex" and payload.get("turn_id") and event.get("type") == "turn_context":
                    context = event.get("payload") or {}
                    if context.get("turn_id") == payload.get("turn_id"):
                        return context.get("model")
    except (OSError, TypeError, AttributeError):
        pass
    state = read_json(active_path(active, agent, session), {})
    return state.get("model") if state.get("open") else None


def record_accesses(payload, agent, session, root, log, active):
    event = payload.get("hook_event_name")
    if event == "InstructionsLoaded":
        path = payload.get("file_path")
        paths = [Path(path).expanduser()] if isinstance(path, str) else []
        method, task = "context-load", None  # Asynchronous native loading belongs to the session context.
    else:
        paths, method = observed_paths(payload)
        task = task_for(payload, agent, session, active)
    tool_id = payload.get("tool_use_id")
    if event == "PostToolUse" and successful(payload):
        native = valid_skill((payload.get("tool_input") or {}).get("skill")) if (
            agent == "claude" and payload.get("tool_name") == "Skill"
            and isinstance(payload.get("tool_input"), dict)) else None
        skills = {name for path in paths if (name := skill_path(path))}
        if native or skills:
            model = tool_model(payload, agent, session, active)
            if native:
                append_jsonl(log, skill_record(agent, session, task, native, "native-invocation", tool_id, model))
            else:
                for name in sorted(skills):
                    append_jsonl(log, skill_record(agent, session, task, name, "skill-read", tool_id, model))
    for occurrence, path in enumerate(paths):
        resource = classify(path, root, payload)
        if resource is None:
            continue
        name, scope, kind = resource
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        identity = f"{agent}:{session}:{tool_id}:{scope}:{name}:{occurrence}" if tool_id else uuid4().hex
        reason = payload.get("load_reason")
        duration = payload.get("duration_ms")
        record = {**event_header(agent, session, "access"), "id": digest(identity), "task": task,
                  "project": Path(payload.get("cwd") or "unknown").name,
                  "title": title_of(payload), "path": name, "scope": scope, "kind": kind,
                  "method": method, "reason": reason if reason in LOAD_REASONS else None,
                  "sha256": sha256(raw).hexdigest(), "bytes": len(raw),
                  "duration_ms": duration if isinstance(duration, (int, float)) and duration >= 0 else None}
        append_jsonl(log, record)


def ingest(payload, agent, root, log=LOG, active=ACTIVE):
    event = payload.get("hook_event_name")
    if event not in ("UserPromptSubmit", "PostToolUse", "InstructionsLoaded", "Stop"):
        return
    session = hook_session(payload, agent)
    if not isinstance(session, str) or not session:
        return
    if event == "UserPromptSubmit":
        submit(payload, agent, session, log, active, root)
    elif event == "Stop":
        stop(agent, session, active)
    else:
        record_accesses(payload, agent, session, root, log, active)


def read_events(log=LOG):
    events = {}
    if log.exists():
        with log.open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                    if (row.get("event") in ("task", "access", "skill") and row.get("agent") in ("claude", "codex")
                            and all(isinstance(row.get(key), str) for key in ("id", "at", "session"))):
                        if row["event"] == "task" and not isinstance(row.get("task"), str):
                            continue
                        if row["event"] == "access" and not all(isinstance(row.get(key), str) for key in ("path", "scope", "kind", "method")):
                            continue
                        if row["event"] == "skill" and (not valid_skill(row.get("skill")) or
                                row.get("method") not in ("native-invocation", "skill-read")):
                            continue
                        events[row["id"]] = row
                except (ValueError, KeyError, AttributeError):
                    continue
    return sorted(events.values(), key=lambda row: row["at"])


def skill_activations(rows):
    """Count explicit native invocations and at most one inferred load per turn/model/skill."""
    skills = [row for row in rows if row["event"] == "skill"]
    def group(row):
        return (row["agent"], row["session"], row.get("task") or row["id"],
                row.get("model"), row["skill"])
    native = {group(row) for row in skills if row["method"] == "native-invocation"}
    seen = set()
    result = []
    for row in skills:
        key = group(row)
        if row["method"] == "skill-read":
            if key in native or key in seen:
                continue
            seen.add(key)
        result.append(row)
    return result


def codex_titles(sessions, index=None):
    """Display native local chat titles on demand without copying them into access logs."""
    index = index or CODEX_HOME / "session_index.jsonl"
    titles = {}
    if index.exists() and sessions:
        with index.open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                    if row.get("id") in sessions and isinstance(row.get("thread_name"), str):
                        titles[row["id"]] = row["thread_name"][:160]
                except (ValueError, AttributeError):
                    continue
    return titles


def dashboard_events(log=LOG, title_index=None):
    rows = read_events(log)
    rows = sorted([row for row in rows if row["event"] != "skill"] + skill_activations(rows),
                  key=lambda row: row["at"])
    titles = codex_titles({row["session"] for row in rows if row["agent"] == "codex"}, title_index)
    # Keep native IDs local. Short pseudonyms let the browser join events belonging to the same turn.
    for row in rows:
        native_session = row["session"]
        if row["agent"] == "codex" and row["event"] != "skill" and not row.get("title"):
            row["title"] = titles.get(native_session)
        row["session"] = digest(row["agent"] + ":" + native_session)[:12]
        if row.get("task"):
            # The native Codex turn ID is the join key even if its rollout header becomes
            # available after UserPromptSubmit. Claude-generated task IDs remain session scoped.
            task_key = row["agent"] + ":" + row["task"] if row["agent"] == "codex" else row["agent"] + ":" + native_session + ":" + row["task"]
            row["task"] = digest(task_key)[:16]
        row.pop("id", None)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", required=True, choices=("claude", "codex"))
    args = parser.parse_args()
    try:
        ingest(json.load(sys.stdin), args.agent, state_root(required=False))
    except (OSError, ValueError, TypeError, KeyError) as error:
        # Instrumentation is observational; report only an error class, never hook content.
        print(f"Marble memory-access event skipped ({type(error).__name__})", file=sys.stderr)
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
