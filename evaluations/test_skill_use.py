import json
from collections import Counter
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import marble_access as access
from marble_skill_use import record_transcript


class SkillUsageTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.skill = self.root / "skills" / "compact-metadata" / "SKILL.md"
        self.skill.parent.mkdir(parents=True)
        self.skill.write_text("Private skill content.")
        self.log = self.root / "events.jsonl"
        self.active = self.root / "active"
        self.at = "2026-12-20T12:00:00.000Z"

    def hook(self, agent, event, **fields):
        access.ingest({"session_id": "chat", "cwd": str(self.root), "hook_event_name": event, **fields},
                      agent, self.root, self.log, self.active)

    def test_existing_ui_memory_read_requires_successful_tool_result(self):
        sys.path.insert(0, str(ROOT / "evaluations/design-reasoning"))
        from existing_ui_study import MEMORY, memory_read
        stream = self.root / "native.jsonl"
        item = {"type": "command_execution", "command": f"/bin/zsh -lc 'cat memory/{MEMORY}'", "exit_code": 1}
        stream.write_text(json.dumps({"type": "item.completed", "item": item}) + "\n")
        self.assertFalse(memory_read("codex", stream, self.root))
        item["exit_code"] = 0
        stream.write_text(json.dumps({"type": "item.completed", "item": item}) + "\n")
        self.assertTrue(memory_read("codex", stream, self.root))
        calls = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "read", "name": "Read", "input": {"file_path": f"memory/{MEMORY}"}}]}},
                 {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "read", "is_error": True}]}}]
        stream.write_text("\n".join(map(json.dumps, calls)) + "\n")
        self.assertFalse(memory_read("claude", stream, self.root))
        calls[-1]["message"]["content"][0]["is_error"] = False
        stream.write_text("\n".join(map(json.dumps, calls)) + "\n")
        self.assertTrue(memory_read("claude", stream, self.root))

    def test_native_invocations_and_observed_reads_are_distinct(self):
        self.hook("claude", "UserPromptSubmit", model="model-a", prompt_id="task")
        for tool_id in ("call1", "call1", "call2"):
            self.hook("claude", "PostToolUse", tool_name="Skill", tool_use_id=tool_id,
                      tool_input={"skill": "compact-metadata"}, tool_response={})
        self.hook("claude", "PostToolUse", tool_name="Read", tool_use_id="read",
                  tool_input={"file_path": str(self.skill)}, tool_response="private contents")
        self.hook("codex", "UserPromptSubmit", model="model-b", turn_id="turn")
        for tool_id in ("read1", "read2"):
            self.hook("codex", "PostToolUse", turn_id="turn", tool_name="Bash", tool_use_id=tool_id,
                      tool_input={"command": f"cat {self.skill}"}, tool_response={"exit_code":0})
        self.hook("codex", "PostToolUse", turn_id="turn", tool_name="Bash", tool_use_id="failed",
                  tool_input={"command": f"cat {self.skill}"}, tool_response={"exit_code":1})
        rows = access.skill_activations(access.read_events(self.log))
        self.assertEqual(Counter((r["agent"], r["method"], r["model"]) for r in rows),
                         {("claude", "native-invocation", "model-a"): 2,
                          ("codex", "skill-read", "model-b"): 1})
        self.assertNotIn(str(self.skill), self.log.read_text())
        self.assertNotIn("private contents", self.log.read_text())

    def test_literal_brace_list_counts_each_skill_read(self):
        command = "cat .agents/skills/{marble-ui,aligned-dropdowns,compact-metadata}/SKILL.md"
        paths = access.shell_paths(command, self.root)
        self.assertEqual({access.skill_path(path) for path in paths},
                         {"marble-ui", "aligned-dropdowns", "compact-metadata"})
        quoted = access.shell_paths("cat '.agents/skills/{marble-ui,compact-metadata}/SKILL.md'", self.root)
        self.assertEqual([access.skill_path(path) for path in quoted], [None])

    def test_claude_transcript_model_and_native_dedup(self):
        path = self.root / "claude.jsonl"
        def event(kind, content, **fields):
            return {"type": kind, "timestamp": self.at, "sessionId": "claude-chat",
                    "cwd": str(self.root), "message": {"content": content, **fields}}
        events = [
            {**event("user", "private prompt"), "promptId": "turn1"},
            event("assistant", [{"type":"tool_use","id":"skill1","name":"Skill",
                                 "input":{"skill":"compact-metadata","args":"private argument"}}], model="model-a"),
            event("user", [{"type":"tool_result","tool_use_id":"skill1","content":"private result"}]),
            event("assistant", [{"type":"tool_use","id":"read","name":"Read",
                                 "input":{"file_path":str(self.skill)}}], model="model-a"),
            event("user", [{"type":"tool_result","tool_use_id":"read","content":"private read"}]),
            {**event("user", "another private prompt"), "promptId":"turn2"},
            event("assistant", [{"type":"tool_use","id":"skill2","name":"Skill",
                                 "input":{"skill":"compact-metadata"}}], model="model-b"),
            event("user", [{"type":"tool_result","tool_use_id":"skill2","content":"private result"}]),
        ]
        path.write_text("".join(json.dumps(e)+"\n" for e in events))
        self.assertEqual(record_transcript(path, "claude", self.log), 3)
        self.assertEqual(record_transcript(path, "claude", self.log), 0)
        rows = access.skill_activations(access.read_events(self.log))
        self.assertEqual(Counter((r["model"], r["method"]) for r in rows),
                         {("model-a","native-invocation"):1, ("model-b","native-invocation"):1})
        self.assertNotIn("private", self.log.read_text())

    def test_codex_native_and_desktop_shell_reads_follow_turn_model(self):
        path = self.root / "codex.jsonl"
        def event(kind, **payload):
            return {"type":kind, "timestamp":self.at, "payload":payload}
        events = [
            event("session_meta", id="codex-chat", cwd=str(self.root), thread_source="user"),
            event("turn_context", turn_id="turn1", model="model-a"),
            event("response_item", type="function_call", call_id="read1", name="exec_command",
                  arguments=json.dumps({"cmd":f"cat {self.skill}"})),
            event("response_item", type="function_call_output", call_id="read1", output="private result"),
            event("response_item", type="function_call", call_id="read2", name="exec_command",
                  arguments=json.dumps({"cmd":f"cat {self.skill}"})),
            event("response_item", type="function_call_output", call_id="read2", output="private result"),
            event("turn_context", turn_id="turn2", model="model-b"),
            event("response_item", type="custom_tool_call", call_id="desktop", name="exec",
                  input=f"await tools.exec_command({{cmd:`cat {self.skill}`}})"),
            event("response_item", type="custom_tool_call_output", call_id="desktop", output="private content"),
            event("response_item", type="function_call", call_id="failed", name="exec_command",
                  arguments=json.dumps({"cmd":f"cat {self.skill}"})),
            event("response_item", type="function_call_output", call_id="failed", output="Exit code: 1"),
            event("response_item", type="function_call", call_id="listing", name="exec_command",
                  arguments=json.dumps({"cmd":f"rg --files {self.skill}"})),
            event("response_item", type="function_call_output", call_id="listing", output="private list")
        ]
        path.write_text("".join(json.dumps(e)+"\n" for e in events))
        self.assertEqual(record_transcript(path, "codex", self.log), 3)
        rows = access.skill_activations(access.read_events(self.log))
        self.assertEqual(Counter((r["model"], r["method"]) for r in rows),
                         {("model-a","skill-read"):1, ("model-b","skill-read"):1})
        self.assertNotIn("private", self.log.read_text())
