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
    def record(self, root, *calls):
        (root / "observations").mkdir(exist_ok=True)
        (root / "observations/fact.md").write_text("fact")
        def event(kind, second, **message):
            return {"type": kind, "timestamp": f"2026-01-01T00:00:{second:02}Z", "cwd": "/work/app", "message": message}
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


if __name__ == "__main__":
    unittest.main()
