import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent


def script(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build, use = script("build-index"), script("memory-use")


class IndexTest(unittest.TestCase):
    def test_committed_index_matches_entries(self):
        _, changed, extra = build.stale(ROOT / "observations")
        self.assertEqual((changed, extra), ([], []))

    def test_layout_round_trip_keeps_every_fact(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "groups.json").write_text(json.dumps([{"id": "shell", "title": "Shell", "covers": "Shells", "layout": "flat"}]))
            (folder / "a.md").write_text("---\nname: a\nmetadata:\n  group: shell\n  index: A fact\n  observed: 2026-01-01\n  status: active\n---\n")
            self.assertEqual(build.main([], folder), 0)
            flat = (folder / "INDEX.md").read_text()
            self.assertIn("[A fact](a.md)", flat)
            self.assertEqual(build.main(["--layout", "shell=nested"], folder), 0)
            self.assertNotIn("A fact", (folder / "INDEX.md").read_text())
            self.assertIn("[A fact](../a.md)", (folder / "index/shell.md").read_text())
            self.assertEqual(build.main(["--layout", "shell=flat"], folder), 0)
            self.assertEqual((folder / "INDEX.md").read_text(), flat)
            (folder / "INDEX.md").write_text("edited by hand")
            self.assertEqual(build.main(["--check"], folder), 1)


class MemoryUseTest(unittest.TestCase):
    def record(self, root, *calls, cwd="/work/app"):
        (root / "observations").mkdir(exist_ok=True)
        (root / "observations/fact.md").write_text("fact")
        def event(kind, second, **message):
            return {"type": kind, "timestamp": f"2026-01-01T00:00:{second:02}Z", "cwd": str(cwd), "message": message}
        def reply(identifier, second, *blocks):
            return event("assistant", second, id=identifier, model="m", content=list(blocks),
                         usage={"input_tokens": 100, "output_tokens": 7})
        events = [event("user", 0, content="private prompt")]
        for number, (name, used) in enumerate(calls):
            events += [reply(f"t{number}", 3, {"type": "tool_use", "id": f"c{number}", "name": name, "input": used}),
                       event("user", 5, content=[{"type": "tool_result", "tool_use_id": f"c{number}", "content": "12345"}])]
        events.append(reply("last", 9, {"type": "text", "text": "private reply"}))
        path = root / "session.jsonl"
        path.write_text("".join(json.dumps(item) + "\n" for item in events) + '{"partial')
        return use.summarize(path, root)

    def test_records_lookup_cost_without_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            record = self.record(root, ("Read", {"file_path": f"{root}/observations/fact.md"}))
            self.assertEqual(record["opened"], {"observations/fact.md": 1})
            self.assertEqual((record["lookups"], record["lookup_seconds"], record["lookup_characters"]), (1, 5, 5))
            self.assertEqual((record["project"], record["maintenance"]), ("app", False))
            self.assertNotIn("private", json.dumps(record))

    def test_separates_other_reads_and_maintenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(self.record(root, ("Read", {"file_path": "/work/app/fact.md"}))["lookups"], 0)
            self.assertEqual(self.record(root, ("Bash", {"command": f"cat {root}/observations/fact.md"}))["lookups"], 1)
            self.assertTrue(self.record(root, ("Edit", {"file_path": f"{root}/observations/fact.md"}))["maintenance"])

    def test_claude_read_only_development_and_evidence_note(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            read = ("Read", {"file_path": f"{root}/observations/fact.md"})
            self.assertTrue(self.record(root, read, cwd=use.ROOT)["maintenance"])
            self.assertTrue(self.record(root, read, cwd=root)["maintenance"])
            self.assertFalse(self.record(root, ("Write", {"file_path": f"{root}/evidence/history.jsonl"}))["maintenance"])
            self.assertFalse(self.record(root, ("Bash", {"command": f"python {use.ROOT}/scripts/marble.py save -m note evidence/history.jsonl"}))["maintenance"])



class CodexMemoryUseTest(unittest.TestCase):
    def test_uses_unique_chat_id_and_skips_guardian_reviews(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "memory").mkdir()
            (root / "memory/rule.md").write_text("example")
            def inspect(identifier, thread_source="user"):
                events = [
                    ("session_meta", {"id": identifier, "session_id": "reused", "thread_source": thread_source, "cwd": str(root)}),
                    ("turn_context", {"model": "test-model"}),
                    ("response_item", {"type": "function_call", "name": "exec_command", "call_id": "one", "arguments": json.dumps({"cmd": f"cat {root}/memory/rule.md"})}),
                    ("response_item", {"type": "function_call_output", "call_id": "one", "output": [{"type": "text", "text": "private result"}]}),
                    ("token_usage_record", {"usage": {"input_tokens": 120}}),
                ]
                path = root / f"{identifier}.jsonl"
                path.write_text("".join(json.dumps({"timestamp": f"2026-01-01T00:00:{n:02}Z", "type": kind, "payload": payload})+"\n" for n,(kind,payload) in enumerate(events)))
                return use.summarize_codex(path, root)
            first, second = inspect("one"), inspect("two")
            self.assertNotEqual(first["session"], second["session"])
            self.assertEqual(first["opened"], {"memory/rule.md": 1})
            self.assertEqual(first["lookup_characters"], len("private result"))
            self.assertEqual(first["peak_context_tokens"], 120)
            self.assertNotIn("private result", json.dumps(first))
            self.assertIsNone(inspect("review", "guardian_review"))


    def test_development_and_ordinary_evidence_are_distinguished(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "memory").mkdir()
            (root / "memory/trial.md").write_text("synthetic trial")
            unrelated = root.parent / "unrelated-app"
            cases = [
                ("ordinary-read", unrelated, f"cat {root}/memory/trial.md", False),
                ("read-only-harness", use.ROOT, f"cat {root}/memory/trial.md", True),
                ("read-only-personal", root, f"cat {root}/memory/trial.md", True),
                ("ordinary-evidence-note", unrelated,
                 f"python3 -c \"Path('{root}/evidence/history.jsonl').write_text('note')\"", False),
                ("ordinary-evidence-save", unrelated,
                 f"python3 {use.ROOT}/scripts/marble.py save -m note evidence/history.jsonl", False),
                ("ordinary-but-guidance-edit", unrelated,
                 f"python3 -c \"Path('{root}/memory/trial.md').write_text('changed')\"", True),
                ("combined-guidance-and-note", unrelated,
                 f"python3 -c \"Path('{root}/memory/trial.md').write_text('changed'); Path('{root}/evidence/history.jsonl').write_text('note')\"", True),
            ]
            for identifier, cwd, command, expected in cases:
                with self.subTest(identifier=identifier):
                    events = [
                        ("session_meta", {"id": identifier, "cwd": str(cwd)}),
                        ("turn_context", {"model": "test-model"}),
                        ("response_item", {"type": "function_call", "name": "exec_command",
                                           "call_id": "one", "arguments": json.dumps({"cmd": command})}),
                        ("response_item", {"type": "function_call_output", "call_id": "one", "output": "synthetic"}),
                    ]
                    path = root / f"{identifier}.jsonl"
                    path.write_text("".join(json.dumps({"timestamp": f"2026-01-01T00:00:{n:02}Z", "type": kind, "payload": payload}) + "\n"
                                            for n, (kind, payload) in enumerate(events)))
                    self.assertEqual(use.summarize_codex(path, root)["maintenance"], expected)

    def test_evidence_only_patch_does_not_count_as_maintenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            patch = f"*** Begin Patch\n*** Update File: {root}/evidence/history.jsonl\n*** End Patch"
            self.assertFalse(use.patch_edits(patch, root, "/work/app"))
            patch = patch.replace("*** End Patch", f"*** Update File: {root}/memory/trial.md\n*** End Patch")
            self.assertTrue(use.patch_edits(patch, root, "/work/app"))

    def test_start_snapshot_measures_pending_working_index(self):
        from hashlib import sha256
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "memory").mkdir()
            index = root / "memory/MEMORY.md"
            index.write_text("unsaved working index")
            previous = use.SNAPSHOTS
            use.SNAPSHOTS = root / "snapshots"
            try:
                use.snapshot(root, {"session_id": "synthetic"}, "claude")
                index.write_text("later edit")
                row = use.with_snapshot({"agent":"claude", "session":"synthetic", "index_bytes":{}})
                self.assertEqual(row["index_measurement"], "working-copy-at-start")
                self.assertEqual(row["index_sha256"]["memory/MEMORY.md"], sha256(b"unsaved working index").hexdigest())
                self.assertEqual(row["index_bytes"]["memory/MEMORY.md"], len("unsaved working index"))
            finally:
                use.SNAPSHOTS = previous


if __name__ == "__main__":
    unittest.main()
