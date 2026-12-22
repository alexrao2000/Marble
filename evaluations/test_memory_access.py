import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import marble_access as access
import dashboard
from marble_adapters import install_hook
from marble_telemetry import append


class NativeAccessTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.root = self.base / "store"
        self.root.mkdir()
        self.log = self.base / "events.jsonl"
        self.active = self.base / "active"
        self.index = self.root / "memory/MEMORY.md"
        self.entry = self.root / "memory/example.md"
        self.index.parent.mkdir()
        self.index.write_text("[example](example.md)\n")
        self.entry.write_text("synthetic memory content")
        self.session = "synthetic-session"
        self.patches = [patch.object(access, "config", return_value={}),
                        patch.object(access, "CLAUDE_HOME", self.base / "claude"),
                        patch.object(access, "CODEX_HOME", self.base / "codex")]
        for mocked in self.patches:
            mocked.start()
            self.addCleanup(mocked.stop)

    def ingest(self, event, agent="claude", **fields):
        payload = {"hook_event_name": event, "session_id": self.session, "cwd": str(self.base / "project"), **fields}
        access.ingest(payload, agent, self.root, self.log, self.active)

    def read(self, path, tool_id, **fields):
        self.ingest("PostToolUse", tool_name="Read", tool_use_id=tool_id,
                    tool_input={"file_path": str(path)}, tool_response="private tool content", **fields)

    def test_context_is_observed_per_task(self):
        self.ingest("UserPromptSubmit", "codex", turn_id="ordinary")
        self.ingest("UserPromptSubmit", "codex", turn_id="development", cwd=str(self.root))
        self.ingest("UserPromptSubmit", "codex", turn_id="ordinary-again")
        tasks = [row for row in access.read_events(self.log) if row["event"] == "task"]
        self.assertEqual([t["workspace_activity"] for t in tasks], ["other", "development", "other"])

    def test_native_loads_reads_and_task_boundaries(self):
        self.ingest("InstructionsLoaded", file_path=str(self.index), load_reason="include")
        self.ingest("UserPromptSubmit", session_title="Synthetic project repair", prompt="private prompt")
        self.read(self.entry, "call-one")
        self.read(self.entry, "call-one")  # duplicate delivery counts once
        self.read(self.entry, "call-two")
        self.read(self.index, "call-three", duration_ms=12)
        self.ingest("Stop")
        self.read(self.entry, "background")  # no active prompt after Stop
        self.ingest("UserPromptSubmit", prompt="private follow-up")
        self.read(self.index, "call-four")
        rows = access.read_events(self.log)
        tasks = [row for row in rows if row["event"] == "task"]
        observed = [row for row in rows if row["event"] == "access"]
        self.assertEqual(len(tasks), 2)
        self.assertEqual([t["number"] for t in tasks], [1, 2])
        self.assertEqual(Counter((r["method"], r["kind"]) for r in observed),
                         {("context-load", "index"):1, ("read", "memory"):3, ("read", "index"):2})
        self.assertEqual([r["task"] for r in observed if r["method"] == "context-load"], [None])
        self.assertEqual(sum(r["task"] == tasks[0]["task"] for r in observed), 3)
        self.assertEqual(sum(r["task"] == tasks[1]["task"] for r in observed), 1)
        self.assertEqual(sum(r["task"] is None for r in observed), 2)
        self.assertEqual(observed[1]["sha256"], sha256(self.entry.read_bytes()).hexdigest())
        self.assertNotIn("private prompt", self.log.read_text())
        self.assertNotIn("private tool content", self.log.read_text())
        self.assertNotIn("synthetic memory content", self.log.read_text())

    def test_codex_native_turn_identity_and_shell_estimates(self):
        rollout = self.base / "rollout.jsonl"
        rollout.write_text(json.dumps({"type":"session_meta", "payload":{"id":"actual-chat", "session_id":"shared", "thread_source":"user"}})+"\n")
        fields = {"transcript_path":str(rollout), "turn_id":"native-turn"}
        self.ingest("UserPromptSubmit", "codex", **fields, prompt="private prompt")
        command = f"cat {self.index} && cat {self.entry} {self.entry}"
        self.ingest("PostToolUse", "codex", **fields, tool_name="Bash", tool_use_id="tool-1",
                    tool_input={"command":command}, tool_response={"exit_code":0,"output":"private"})
        self.ingest("PostToolUse", "codex", **fields, tool_name="Bash", tool_use_id="tool-2",
                    tool_input={"command":f"cat {self.entry}"}, tool_response={"exit_code":1})
        self.ingest("PostToolUse", "codex", **fields, tool_name="Bash", tool_use_id="tool-3",
                    tool_input={"command":f"cat {self.entry} > {self.index}"}, tool_response={"exit_code":0})
        self.ingest("PostToolUse", "codex", **fields, tool_name="Bash", tool_use_id="tool-4",
                    tool_input={"command":f"echo {self.entry}"}, tool_response={"exit_code":0})
        rows = access.read_events(self.log)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r["session"] == "actual-chat" and r["task"] == "native-turn" for r in rows))
        self.assertEqual(Counter(r["path"] for r in rows if r["event"] == "access"),
                         {"memory/MEMORY.md":1, "memory/example.md":2})
        self.assertTrue(all(r["method"] == "shell-read" for r in rows if r["event"] == "access"))
        self.assertNotIn("cat ", self.log.read_text())
        title_index = self.base / "titles.jsonl"
        title_index.write_text(json.dumps({"id":"actual-chat","thread_name":"Synthetic Codex task"})+"\n")
        browser = access.dashboard_events(self.log, title_index)
        self.assertTrue(all(r["title"] == "Synthetic Codex task" for r in browser))
        self.assertTrue(all(r["session"] != "actual-chat" and r["task"] != "native-turn" for r in browser))
        self.assertNotIn("Synthetic Codex task", self.log.read_text())

    def test_codex_turn_still_joins_when_rollout_header_appears_later(self):
        rollout = self.base / "late-rollout.jsonl"
        self.ingest("UserPromptSubmit", "codex", transcript_path=str(rollout), turn_id="stable-turn")
        rollout.write_text(json.dumps({"type":"session_meta","payload":{"id":"actual-chat","thread_source":"user"}})+"\n")
        self.ingest("PostToolUse", "codex", transcript_path=str(rollout), turn_id="stable-turn",
                    tool_name="Bash", tool_use_id="read", tool_input={"command":f"cat {self.index}"}, tool_response={"exit_code":0})
        rows = access.dashboard_events(self.log, self.base / "titles")
        self.assertEqual({row["event"] for row in rows}, {"task", "access"})
        self.assertEqual(rows[0]["task"], rows[1]["task"])

    def test_agent_review_threads_and_non_memory_files_are_excluded(self):
        rollout = self.base / "review.jsonl"
        rollout.write_text(json.dumps({"type":"session_meta","payload":{"id":"review-chat","thread_source":"guardian_review"}})+"\n")
        self.ingest("UserPromptSubmit", "codex", transcript_path=str(rollout), turn_id="review-turn")
        outside = self.base / "unrelated.md"
        outside.write_text("something")
        self.read(outside, "unrelated")
        self.assertEqual(access.read_events(self.log), [])

    def test_native_project_memory_and_file_search(self):
        native = access.CLAUDE_HOME / "projects" / "synthetic-project" / "memory"
        native.mkdir(parents=True)
        index = native / "MEMORY.md"
        index.write_text("native index")
        note = native / "project-note.md"
        note.write_text("native note")
        self.ingest("UserPromptSubmit")
        self.read(index, "native-index")
        self.ingest("PostToolUse", tool_name="Grep", tool_use_id="search", tool_input={"path":str(note), "pattern":"private search"})
        self.ingest("PostToolUse", tool_name="Grep", tool_use_id="dir-search", tool_input={"path":str(native)})
        rows = [row for row in access.read_events(self.log) if row["event"] == "access"]
        self.assertEqual([row["kind"] for row in rows], ["index", "memory"])
        self.assertTrue(all(row["scope"] == "project" for row in rows))
        self.assertNotIn(str(native), self.log.read_text())
        self.assertNotIn("private search", self.log.read_text())

    def test_codex_generated_memories_are_observed_only_on_explicit_access(self):
        native = access.CODEX_HOME / "memories_v2"
        native.mkdir(parents=True)
        summary = native / "memory_summary.md"
        summary.write_text("private generated memory")
        extension = native / "extensions" / "history.md"
        extension.parent.mkdir()
        extension.write_text("outside harness history")
        self.ingest("UserPromptSubmit", "codex", turn_id="native-turn")
        self.ingest("PostToolUse", "codex", turn_id="native-turn", tool_name="Bash", tool_use_id="mem",
                    tool_input={"command":f"cat {summary} {extension}"}, tool_response={"exit_code":0})
        rows = [row for row in access.read_events(self.log) if row["event"] == "access"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["scope"], "codex-native")
        self.assertEqual(rows[0]["kind"], "index")
        self.assertNotIn("private generated memory", self.log.read_text())

    def test_dashboard_tracks_native_sessions_separately_from_history(self):
        self.ingest("UserPromptSubmit")
        self.read(self.entry, "read-one")
        summaries = self.base / "summaries.jsonl"
        append(summaries, {"session":self.session,"agent":"claude","lookups":1,"maintenance":True})
        append(summaries, {"session":"historical","agent":"claude","lookups":2,"maintenance":False})
        data = dashboard.data(self.root, summaries, self.log, self.base / "titles")
        self.assertEqual([row["native_tracking"] for row in data["sessions"]], [True, False])
        self.assertTrue(all(row["maintenance"] for row in data["access"]))
        self.assertNotIn(self.session, json.dumps(data))

    def test_install_is_idempotent_and_preserves_unrelated_hooks(self):
        for agent in ("claude", "codex"):
            settings = self.base / (agent + ".json")
            settings.write_text(json.dumps({"hooks":{"PostToolUse":[{"matcher":"Write","hooks":[{"type":"command","command":"existing-helper"}]}]}}))
            install_hook(settings, agent)
            install_hook(settings, agent)
            hooks = json.loads(settings.read_text())["hooks"]
            self.assertEqual(len(hooks["PostToolUse"]), 2)
            self.assertEqual(hooks["PostToolUse"][0]["hooks"][0]["command"], "existing-helper")
            self.assertEqual(len(hooks["UserPromptSubmit"]), 1)
            self.assertIn("marble_access.py", hooks["UserPromptSubmit"][0]["hooks"][0]["command"])
            self.assertEqual("InstructionsLoaded" in hooks, agent == "claude")
            self.assertEqual("Stop" in hooks, agent == "claude")


if __name__ == "__main__":
    unittest.main()
