#!/usr/bin/env python3
"""Serve the local Marble dashboard without exposing raw agent transcripts."""
import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlparse

from evaluation_history import load_history
from marble_state import ROOT, INDEXES, state_root, budget
from marble_telemetry import load
from marble_access import LOG as ACCESS_LOG, dashboard_events, digest

LOG = ROOT / ".private/memory-use.jsonl"
ASSETS = ROOT / "dashboard"
FILES = {"/": (ASSETS / "index.html", "text/html; charset=utf-8"),
         "/app.js": (ASSETS / "app.js", "text/javascript; charset=utf-8"),
         "/style.css": (ASSETS / "style.css", "text/css; charset=utf-8"),
         "/controls.css": (ROOT / "design-system/web/controls.css", "text/css; charset=utf-8"),
         "/favicon.svg": (ASSETS / "favicon.svg", "image/svg+xml")}


def data(root=None, log=LOG, access_log=ACCESS_LOG, title_index=None):
    root = root or state_root(required=False)
    events = dashboard_events(access_log, title_index)
    access = [row for row in events if row["event"] != "skill"]
    skills = [row for row in events if row["event"] == "skill"]
    native_sessions = {row["session"] for row in access}
    maintenance = {}
    rows = []
    for row in load(log).values():
        session = digest(row["agent"] + ":" + row["session"])[:12]
        maintenance[session] = row.get("maintenance")
        summary = {key: row.get(key) for key in ("agent", "started", "model", "lookups", "opened", "lookup_seconds",
                                                  "lookup_characters", "first_context_tokens", "peak_context_tokens",
                                                  "maintenance", "index_bytes", "index_measurement", "lookup_timing")}
        summary["native_tracking"] = session in native_sessions
        rows.append(summary)
    for event in events:
        event["maintenance"] = maintenance.get(event["session"])
    changes = load_history(ROOT / "evaluations/history.jsonl")
    personal = root / "evidence/history.jsonl"
    if root != ROOT and personal.exists():
        changes += load_history(personal)
    indexes = []
    for name in INDEXES:
        if (root / name).exists():
            index = budget(root / name)
            index["path"] = name
            indexes.append(index)
    catalog = sorted({path.parent.name for base in (root, ROOT) for path in (base / "skills").glob("*/SKILL.md")})
    return {"generated": datetime.now(timezone.utc).isoformat(), "sessions": rows, "changes": changes,
            "indexes": indexes, "access": access, "skills": skills, "skill_catalog": catalog,
            "personal": root != ROOT}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        # Local browser clients only; no CORS and no arbitrary file paths.
        authority = self.headers.get("Host", "").split(":")[0]
        if authority not in ("127.0.0.1", "localhost"):
            self.send_error(403)
            return
        try:
            if path == "/api/metrics":
                content, mime = json.dumps(data()).encode(), "application/json"
            elif path in FILES:
                file, mime = FILES[path]
                content = file.read_bytes()
            else:
                self.send_error(404)
                return
        except (OSError, ValueError):
            self.send_error(500, "Unable to read local metrics")
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, *_):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--catch-up", action="store_true", help="process any locally available agent transcripts first")
    args = parser.parse_args()
    if args.catch_up:
        subprocess.run([sys.executable, str(ROOT / "scripts/memory-use.py"), "catch-up"], check=True)
        subprocess.run([sys.executable, str(ROOT / "scripts/marble_skill_use.py")], check=True)
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as http:
        print(f"Marble dashboard: http://127.0.0.1:{http.server_port}", flush=True)
        http.serve_forever()


if __name__ == "__main__":
    main()
