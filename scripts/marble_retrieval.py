"""Recover confirmed explicit Codex memory reads without retaining transcript content."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import fcntl
from hashlib import sha256
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys

from marble_access import CODEX_HOME, LOG as NATIVE_LOG, classify, digest, read_events, shell_paths
from marble_skill_use import shell_commands
from marble_state import ROOT, read_json, state_root, write_json, development_workspace, metadata, safe_relative
from marble_telemetry import append_jsonl

DIRECTORY = ROOT / ".private"
LOG = DIRECTORY / "retrieval-recovery.jsonl"
CURSOR = DIRECTORY / "retrieval-recovery-cursor.json"
LOCK = DIRECTORY / "retrieval-recovery.lock"
RECOVERY_SCHEMA = 1


RECEIPT_PREFIX = "Marble retrieval: "


def read_entry(root, path):
    """Return an explicit version receipt alongside a readable personal entry."""
    root = root.resolve()
    relative = safe_relative(root, path)
    file = root / relative
    resource = classify(file, root, {"cwd": str(root)})
    if not resource or resource[1] not in ("personal", "project", "package"):
        raise ValueError("Select a shared or registered Markdown memory entry.")
    content = file.read_bytes()
    print(RECEIPT_PREFIX + json.dumps({"path": relative, "sha256": sha256(content).hexdigest(),
                                      "bytes": len(content)}, separators=(",", ":")))
    print(content.decode("utf-8"), end="")


def requested_receipt(command, root):
    try:
        args = shlex.split(command)
    except ValueError:
        return None
    for index, arg in enumerate(args):
        if Path(arg).name == "marble.py" and args[index + 1:index + 2] == ["read-entry"] and len(args) == index + 3:
            try:
                relative = safe_relative(root, args[-1])
            except ValueError:
                return None
            resource = classify(root / relative, root, {"cwd": str(root)})
            if resource:
                return relative, resource
    return None


def receipt_output(output):
    """Extract metadata produced by a successful instrumented retrieval."""
    if isinstance(output, list):
        return [receipt for part in output if isinstance(part, dict)
                for receipt in receipt_output(part.get("text"))]
    if isinstance(output, dict):
        if output.get("status") == "fulfilled":
            return receipt_output(output.get("value"))
        return receipt_output(output.get("output"))
    if not isinstance(output, str):
        return []
    try:
        parsed = json.loads(output)
    except ValueError:
        parsed = None
    if isinstance(parsed, (dict, list)):
        return receipt_output(parsed)
    receipts = []
    # Direct shell tools can prepend a few lines of command/result metadata.
    # Use the first receipt rather than matching arbitrary receipt-like body text.
    for line in output.splitlines()[:10]:
        if line.startswith(RECEIPT_PREFIX):
            try:
                value = json.loads(line.removeprefix(RECEIPT_PREFIX))
                if (isinstance(value, dict) and isinstance(value.get("path"), str)
                        and re.fullmatch(r"[0-9a-f]{64}", value.get("sha256", ""))
                        and isinstance(value.get("bytes"), int) and value["bytes"] >= 0):
                    receipts.append(value)
            except (ValueError, TypeError):
                pass
            break
    return receipts


def commands(payload, cwd):
    """Return literal reader commands and their working directories."""
    name = payload.get("name", "")
    raw = payload.get("arguments") or payload.get("input") or ""
    if not isinstance(raw, str):
        return []
    try:
        arguments = json.loads(raw)
    except ValueError:
        arguments = None
    if name not in ("exec", "exec_command", "shell", "terminal") and "exec_command" not in name:
        return []
    if isinstance(arguments, dict):
        command = arguments.get("cmd") or arguments.get("command")
        return [(command, arguments.get("workdir") or cwd)] if isinstance(command, str) else []
    if name == "exec":
        literal = list(shell_commands(raw))
        if len(literal) != len(re.findall(r"\bexec_command\s*\(", raw)):
            return []
        return [(command, cwd) for command in literal]
    return []


def exit_statuses(output):
    """Extract confirmed subprocess exits from tool-result metadata, not output prose."""
    if isinstance(output, list):
        statuses = []
        for part in output:
            if isinstance(part, dict) and part.get("type") in ("text", "input_text"):
                statuses.extend(exit_statuses(part.get("text")))
        return statuses
    if isinstance(output, dict):
        if output.get("status") == "fulfilled":
            return exit_statuses(output.get("value"))
        if output.get("status") == "rejected" or output.get("isError") or output.get("is_error"):
            return [False]
        for key in ("exit_code", "exitCode", "returncode"):
            if key in output and isinstance(output[key], int) and any(k in output for k in ("output", "chunk_id", "wall_time_seconds")):
                return [output[key] == 0]
        return []
    if not isinstance(output, str):
        return []
    try:
        parsed = json.loads(output)
    except ValueError:
        parsed = None
    if isinstance(parsed, (list, dict)):
        return exit_statuses(parsed)
    # Native shell output places its exit status in a leading metadata block.
    match = re.search(r"(?im)^\s*(?:process exited with code|exit code\s*:)\s*(-?\d+)", "\n".join(output.splitlines()[:8]))
    return [int(match.group(1)) == 0] if match else []


def reliable_exit_status(command):
    """A final exit code may hide failed reads in a shell list or pipeline."""
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";\n&|<>()")
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return False
    # A conjunction succeeds only if each preceding command succeeded.
    # Other shell control operators can hide partial failure.
    return not any(token != "&&" and any(c in token for c in ";\n|&<>()")
                   and all(c in ";\n|&<>()" for c in token) for token in tokens)


def returned_entry_names(output):
    """Recognize complete entry headers actually returned, including truncated wrapper text."""
    if isinstance(output, list):
        return {name for item in output if isinstance(item, dict)
                for name in returned_entry_names(item.get("text"))}
    if not isinstance(output, str):
        return set()
    normalized = output.replace("\\r\\n", "\n").replace("\\n", "\n")
    names = set()
    for match in re.finditer(r'(?:^|[\n"])---[ \t]*\n(.{1,2500}?)\n---[ \t]*(?:\n|$)', normalized, re.S):
        header = match.group(1)
        name = re.search(r"(?m)^name:[ \t]*([A-Za-z0-9_-]+)[ \t]*$", header)
        if name and re.search(r"(?m)^description:[ \t]*\S", header):
            names.add(name.group(1))
    return names


def exposures(path, root):
    root = root.resolve()
    session = cwd = turn = model = None
    pending = {}
    observed = set()
    workspaces = {}
    with path.open("rb") as stream:
        for line in stream:
            if not (b'"session_meta"' in line or b'"turn_context"' in line or
                    (b'"response_item"' in line and
                     (b'.md' in line or (pending and any(key.encode() in line for key in pending))))):
                continue
            try:
                event = json.loads(line)
            except (ValueError, UnicodeError):
                continue
            payload = event.get("payload") or {}
            if not isinstance(payload, dict):
                continue
            kind = event.get("type")
            if kind == "session_meta":
                if payload.get("thread_source") == "guardian_review":
                    return
                session = payload.get("id")
                cwd = payload.get("cwd")
            elif kind == "turn_context":
                turn = payload.get("turn_id")
                model = payload.get("model")
                cwd = payload.get("cwd") or cwd
            elif kind == "response_item" and isinstance(session, str) and isinstance(turn, str):
                call = payload.get("call_id")
                if not isinstance(call, str):
                    continue
                event_type = payload.get("type")
                if event_type in ("function_call", "custom_tool_call"):
                    calls = commands(payload, cwd)
                    paths = {}
                    receipt_paths = {}
                    for command, workdir in calls:
                        requested = requested_receipt(command, root)
                        if requested:
                            relative, resource = requested
                            receipt_paths[relative] = resource
                        for file in shell_paths(command, Path(workdir or ".")):
                            resource = classify(file, root, {"cwd": workdir})
                            if resource:
                                declared_name = None
                                if resource[2] == "memory":
                                    try:
                                        declared_name = metadata(file).get("name")
                                    except (OSError, ValueError):
                                        pass
                                paths[resource] = (declared_name, reliable_exit_status(command))
                    if paths or receipt_paths:
                        if cwd not in workspaces:
                            workspaces[cwd] = "development" if development_workspace(cwd, root, ROOT) else "other"
                        pending[call] = (len(calls), paths, receipt_paths, turn, model, event.get("timestamp"), workspaces[cwd])
                elif event_type in ("function_call_output", "custom_tool_call_output"):
                    item = pending.pop(call, None)
                    if not item:
                        continue
                    command_count, paths, receipt_paths, task, request_model, at, workspace = item
                    statuses = exit_statuses(payload.get("output"))
                    # A JS wrapper may hide, reorder, or omit individual outcomes.
                    # Recover only when every literal command has a confirmed success.
                    confirmed = len(statuses) == command_count and all(statuses)
                    returned = returned_entry_names(payload.get("output")) if not confirmed or any(not value[1] for value in paths.values()) else set()
                    if not isinstance(at, str):
                        continue
                    if confirmed:
                        for receipt in receipt_output(payload.get("output")):
                            resource = receipt_paths.get(receipt["path"])
                            if not resource:
                                continue
                            name, scope, file_kind = resource
                            key = (session, task, scope, name, receipt["sha256"])
                            if key in observed:
                                continue
                            observed.add(key)
                            yield {"id": digest(":".join(key)), "agent": "codex", "session": session,
                                   "task": task, "model": request_model, "path": name, "scope": scope,
                                   "kind": file_kind, "at": at, "source": "transcript",
                                   "workspace_activity": workspace, "confirmation": "instrumented-retrieval",
                                   "sha256": receipt["sha256"], "bytes": receipt["bytes"]}
                    for name, scope, file_kind in sorted(paths):
                        declared_name, trustworthy_exit = paths[(name, scope, file_kind)]
                        if not (confirmed and trustworthy_exit) and declared_name not in returned:
                            continue
                        confirmation = "exit-status" if confirmed and trustworthy_exit else "returned-entry-header"
                        key = (session, task, scope, name)
                        if key in observed:
                            continue
                        observed.add(key)
                        yield {"id": digest(":".join(key)), "agent": "codex", "session": session,
                               "task": task, "model": request_model, "path": name, "scope": scope,
                               "kind": file_kind, "at": at, "source": "transcript", "workspace_activity": workspace,
                               "confirmation": confirmation,
                               "sha256": None, "bytes": None}


def read_recovery(log=LOG):
    rows = {}
    if log.exists():
        for line in log.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                if row.get("source") == "transcript":
                    rows[row["id"]] = row
            except (KeyError, ValueError, AttributeError):
                continue
    return rows


def recover(days=7, root=None, log=LOG, cursor=CURSOR, lock=LOCK, folders=None):
    root = root or state_root(required=False)
    folders = folders if folders is not None else (CODEX_HOME / "sessions", CODEX_HOME / "archived_sessions")
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a+") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        store_key = sha256(str(root.resolve()).encode()).hexdigest()
        try:
            saved = read_json(cursor, {})
        except (OSError, ValueError):
            saved = {}
        previous = saved.get("files", {}) if saved.get("store") == store_key and saved.get("schema") == RECOVERY_SCHEMA else {}
        current = {}
        known = read_recovery(log)
        added = 0
        for folder in folders:
            for path in folder.rglob("*.jsonl"):
                try:
                    stat = path.stat()
                    if stat.st_mtime < cutoff.timestamp():
                        continue
                    key = sha256(str(path).encode()).hexdigest()
                    version = [stat.st_mtime_ns, stat.st_size]
                    if previous.get(key) == version:
                        current[key] = version
                        continue
                    for row in exposures(path, root):
                        if row["id"] not in known:
                            append_jsonl(log, row)
                            known[row["id"]] = row
                            added += 1
                    # A concurrently extended transcript must be examined again.
                    end = path.stat()
                    if [end.st_mtime_ns, end.st_size] == version:
                        current[key] = version
                except (OSError, ValueError, TypeError):
                    continue
        write_json(cursor, {"schema": RECOVERY_SCHEMA, "store": store_key, "files": current})
        return added


def report(log=LOG, native_log=NATIVE_LOG, root=None):
    root = root or state_root(required=False)
    fallback = list(read_recovery(log).values())
    native_rows = [r for r in read_events(native_log)
                   if r["agent"] == "codex" and r["event"] == "access" and r.get("task")]
    def key(row):
        return (row["session"], row["task"], row["scope"], row["path"])
    native = {key(r) for r in native_rows}
    recovered = {key(r) for r in fallback}
    trials = []
    for file in sorted((root / "memory").glob("*.md")):
        try:
            fields = metadata(file)
            if fields.get("lifecycle") != "hypothesis" or not fields.get("evidence_change"):
                continue
            path = str(file.relative_to(root))
            revision = sha256(file.read_bytes()).hexdigest()
        except (OSError, ValueError):
            continue
        related = [r for r in native_rows + fallback if r["path"] == path and r["scope"] == "personal"]
        current = {key(r) for r in related if r.get("sha256") == revision}
        unknown = {key(r) for r in related if not r.get("sha256")} - current
        older = {key(r) for r in related if r.get("sha256") and r["sha256"] != revision} - current
        trials.append({"path": path, "change": fields["evidence_change"],
                       "current_revision_exposures": len(current), "unversioned_exposures": len(unknown),
                       "other_revision_exposures": len(older)})
    return {"native_task_file_exposures": len(native), "recovered_task_file_exposures": len(recovered),
            "additional_recovered_exposures": len(recovered - native),
            "by_file": dict(Counter(key[3] for key in native | recovered).most_common()),
            "active_trials": trials}


def schedule_recovery():
    """Best-effort background catch-up on ordinary Marble startup."""
    try:
        if not any((CODEX_HOME / name).is_dir() for name in ("sessions", "archived_sessions")):
            return
        if CURSOR.exists() and datetime.now(timezone.utc).timestamp() - CURSOR.stat().st_mtime < 60:
            return
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "catch-up"],
                         cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("catch-up", "report"))
    parser.add_argument("--days", type=int, default=7)
    args = parser.parse_args()
    if args.days < 1:
        parser.error("Days must be positive.")
    if args.command == "catch-up":
        print(f"Marble retrieval recovery: {recover(args.days)} new task-file observations.")
        from marble_review import run_review
        if state_root(required=False) != ROOT:
            run_review(apply=True)
    else:
        print(json.dumps(report(), indent=2))


if __name__ == "__main__":
    main()
