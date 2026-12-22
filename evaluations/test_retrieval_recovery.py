import json
import io
from contextlib import redirect_stdout
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import marble_retrieval as retrieval
from marble_telemetry import append_jsonl


class RetrievalRecoveryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "personal"
        (self.root / "memory").mkdir(parents=True)
        self.entry = self.root / "memory/rule.md"
        self.entry.write_text("---\nname: trial-rule\ndescription: Example\n---\nPRIVATE CONTENT")
        self.folder = self.base / "sessions"
        self.folder.mkdir()
        self.log = self.base / "recovered.jsonl"
        self.native = self.base / "native.jsonl"
        self.cursor = self.base / "cursor.json"
        self.lock = self.base / "lock"
        self.path = self.folder / "rollout.jsonl"
        self.cwd = str(self.base / "app")

    def event(self, kind, **payload):
        return {"type": kind, "timestamp": "2026-12-21T12:00:00Z", "payload": payload}

    def call(self, identifier, name="exec_command", command=None, **extra):
        raw = command or f"cat {self.entry}"
        if name == "exec":
            return self.event("response_item", type="custom_tool_call", call_id=identifier,
                              name=name, input=raw)
        return self.event("response_item", type="function_call", call_id=identifier,
                          name=name, arguments=json.dumps({"cmd": raw, **extra}))

    def result(self, identifier, output, nested=False):
        return self.event("response_item", type="custom_tool_call_output" if nested else "function_call_output",
                          call_id=identifier, output=output)

    def start(self, source="user"):
        return [self.event("session_meta", id="actual-chat", session_id="reused", cwd=self.cwd, thread_source=source),
                self.event("turn_context", turn_id="turn-one", model="model-a")]

    def write(self, rows):
        self.path.write_text("".join(json.dumps(row) + "\n" for row in rows))

    def recover(self):
        return retrieval.recover(365, self.root, self.log, self.cursor, self.lock, folders=[self.folder])

    def test_normal_sync_scheduler_is_nonblocking_and_rate_limited(self):
        with patch.object(retrieval, "CODEX_HOME", self.base), patch.object(retrieval, "CURSOR", self.cursor), patch.object(retrieval.subprocess, "Popen") as spawn:
            retrieval.schedule_recovery()
            self.assertEqual(spawn.call_count, 1)
            self.assertTrue(spawn.call_args.kwargs["start_new_session"])
            self.cursor.write_text("{}")
            retrieval.schedule_recovery()
            self.assertEqual(spawn.call_count, 1)

    def test_direct_and_nested_success_recover_distinct_turns_without_content(self):
        events = self.start() + [
            self.call("first"), self.result("first", "Chunk ID: abc\nProcess exited with code 0\nPRIVATE OUTPUT"),
            self.call("repeat"), self.result("repeat", "Exit code: 0"),
            self.event("turn_context", turn_id="turn-two", model="model-b"),
            self.call("nested", "exec", f"await tools.exec_command({{cmd:`cat {self.entry}`}})"),
            self.result("nested", [{"type":"input_text", "text":"Script completed"}, {"type":"input_text", "text":json.dumps({"exit_code":0,"output":"PRIVATE OUTPUT"})}], True),
        ]
        self.write(events)
        self.assertEqual(self.recover(), 2)
        self.assertEqual(self.recover(), 0)
        rows = list(retrieval.read_recovery(self.log).values())
        self.assertEqual([(r["task"],r["model"]) for r in rows], [("turn-one","model-a"),("turn-two","model-b")])
        self.assertTrue(all(r["sha256"] is None and r["bytes"] is None for r in rows))
        self.assertNotIn("PRIVATE", self.log.read_text())
        self.assertNotIn(str(self.root), self.log.read_text())

    def test_failures_ambiguous_wrappers_and_unconfirmed_outputs_are_excluded(self):
        events = self.start() + [
            self.call("failed"), self.result("failed", "Exit code: 1"),
            self.call("unknown"), self.result("unknown", "arbitrary payload"),
            self.call("listing", command=f"rg --files {self.root}"), self.result("listing", "Exit code: 0"),
            self.call("mixed","exec",f"await tools.exec_command({{cmd:`cat {self.entry}`}}); await tools.exec_command({{cmd:`false`}})"),
            self.result("mixed",[{"type":"text","text":json.dumps({"exit_code":0,"output":"one"})},
                                {"type":"text","text":json.dumps({"exit_code":1,"output":"two"})}],True),
            self.call("ambiguous","exec",f"await tools.exec_command({{cmd:`cat {self.entry}`}}); await tools.exec_command({{cmd: variable}})"),
            self.result("ambiguous",[{"type":"text","text":json.dumps({"exit_code":0,"output":"one"})}],True),
            self.call("masked-failure", command=f"cat {self.entry}; true"),
            self.result("masked-failure", "Exit code: 0"),
            self.call("pending"),
        ]
        self.write(events)
        self.assertEqual(self.recover(), 0)
        self.write(self.start("guardian_review") + [self.call("success"),self.result("success","Exit code: 0")])
        self.assertEqual(self.recover(), 0)

    def test_truncated_wrapper_can_establish_named_entry_exposure_without_exit(self):
        other = self.root / "memory/other.md"
        other.write_text("---\nname: other-rule\ndescription: Other\n---\nPRIVATE")
        events = self.start() + [
            self.call("nested", "exec", f"await tools.exec_command({{cmd:`cat {self.entry}`}}); await tools.exec_command({{cmd:`cat {other}`}})"),
            self.result("nested", [{"type":"input_text", "text":'Output truncated\n' + self.entry.read_text()}], True),
        ]
        self.write(events)
        self.assertEqual(self.recover(), 1)
        row = next(iter(retrieval.read_recovery(self.log).values()))
        self.assertEqual(row["path"], "memory/rule.md")
        self.assertEqual(row["confirmation"], "returned-entry-header")
        self.assertNotIn("PRIVATE", self.log.read_text())

    def test_instrumented_retrieval_preserves_revision_instead_of_current_file_hash(self):
        output=io.StringIO()
        with redirect_stdout(output):
            retrieval.read_entry(self.root, "memory/rule.md")
        expected = sha256(self.entry.read_bytes()).hexdigest()
        self.entry.write_text("A later revision")
        command = "python3 /work/Marble/scripts/marble.py read-entry memory/rule.md"
        self.write(self.start() + [
            self.call("receipt", command=command),
            self.result("receipt", "Process exited with code 0\n"+output.getvalue()),
        ])
        self.assertEqual(self.recover(),1)
        row=next(iter(retrieval.read_recovery(self.log).values()))
        self.assertEqual(row["confirmation"],"instrumented-retrieval")
        self.assertEqual(row["sha256"],expected)
        self.assertNotEqual(row["sha256"],sha256(self.entry.read_bytes()).hexdigest())
        self.assertNotIn("PRIVATE",self.log.read_text())

    def test_trial_report_separates_current_revision_from_unversioned_exposure(self):
        self.entry.write_text("---\nname: trial-rule\ndescription: Example\nmetadata:\n  lifecycle: hypothesis\n  evidence_change: trial-one\n---\nPRIVATE CONTENT")
        receipt=io.StringIO()
        with redirect_stdout(receipt):
            retrieval.read_entry(self.root,"memory/rule.md")
        self.write(self.start() + [
            self.call("ordinary"), self.result("ordinary","Exit code: 0"),
            self.event("turn_context",turn_id="turn-two",model="model-a"),
            self.call("versioned",command="python3 /work/Marble/scripts/marble.py read-entry memory/rule.md"),
            self.result("versioned","Process exited with code 0\n"+receipt.getvalue()),
        ])
        self.assertEqual(self.recover(),2)
        trials=retrieval.report(self.log,self.native,self.root)["active_trials"]
        self.assertEqual(trials,[{"path":"memory/rule.md","change":"trial-one",
                                 "current_revision_exposures":1,"unversioned_exposures":1,
                                 "other_revision_exposures":0}])

    def test_incremental_recovery_and_native_overlap(self):
        rows=self.start() + [self.call("first"),self.result("first","Exit code: 0")]
        self.write(rows)
        self.assertEqual(self.recover(), 1)
        rows.extend([self.event("turn_context", turn_id="turn-two", model="model-a"),
                     self.call("second"),self.result("second","Exit code: 0")])
        self.write(rows)
        self.assertEqual(self.recover(), 1)
        append_jsonl(self.native, {"event":"access", "id":"native-observation", "agent":"codex",
                     "session":"actual-chat", "task":"turn-one", "path":"memory/rule.md",
                     "scope":"personal", "kind":"memory", "at":"2026-12-21T12:00:00Z", "method":"read"})
        result=retrieval.report(self.log,self.native,self.root)
        self.assertEqual(result["native_task_file_exposures"],1)
        self.assertEqual(result["recovered_task_file_exposures"],2)
        self.assertEqual(result["additional_recovered_exposures"],1)
        self.assertEqual(result["by_file"],{"memory/rule.md":2})
