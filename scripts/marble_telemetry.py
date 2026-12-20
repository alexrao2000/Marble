"""Small local telemetry interface for agent adapters. Never accept transcript content."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path

FIELDS = frozenset({"session", "agent", "started", "ended", "project", "model", "marble", "index_bytes",
                    "index_sha256", "index_measurement", "turns", "lookups", "opened", "lookup_seconds", "lookup_characters", "lookup_output_tokens",
                    "first_context_tokens", "peak_context_tokens", "maintenance", "lookup_timing", "logged"})


def append(log, record):
    unknown = set(record) - FIELDS
    if unknown:
        raise ValueError(f"Unsupported telemetry fields: {', '.join(sorted(unknown))}")
    row = {**record, "logged": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    payload = (json.dumps(row, separators=(",", ":")) + "\n").encode()
    log.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, payload)
    finally:
        os.close(fd)


def load(log):
    records = {}
    if log.exists():
        for line in log.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                row.setdefault("agent", "claude")
                records[(row["agent"], row["session"])] = row
            except (ValueError, KeyError):
                continue
    return records
