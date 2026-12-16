import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


scripts = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(scripts))
spec = importlib.util.spec_from_file_location("replay_change", scripts / "replay-change.py")
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)


class ReplayReviewTest(unittest.TestCase):
    def test_passes_to_review_without_leaking_case_names(self):
        phase = {"baseline": [{"case_id": "private name", "verdict": {"passed": False}}],
                 "candidate": [{"case_id": "private name", "verdict": {"passed": True}}],
                 "assessment": {"regressed_units": 0, "decision": "validated",
                                "improvements": ["private name"], "reasons": [], "independent_units": 20}}
        report = {"baseline": "a" * 40, "candidate": "b" * 40, "cases_sha256": "a" * 64,
                  "policy": {"min_cases": 20, "min_trials": 2}, "phases": {"holdout": phase}}
        self.assertTrue(replay.may_merge(report))
        self.assertIn("| Holdout | 1 | 0/1 | 1/1 | 0 | validated |", replay.markdown(report))
        self.assertNotIn("private name", replay.markdown(report))
        phase["assessment"]["regressed_units"] = 1
        self.assertFalse(replay.may_merge(report))
        phase["assessment"]["regressed_units"] = 0
        phase["assessment"]["decision"] = "inconclusive"
        self.assertFalse(replay.may_merge(report))

    def test_invocations_append_without_replacing_previous_event(self):
        with TemporaryDirectory() as root:
            path = Path(root)
            replay.append_event(path, event="invoked", change="proposal-a", operation="loaded")
            replay.append_event(path, event="invoked", change="proposal-a", operation="applied")
            lines = (path / "events.jsonl").read_text().splitlines()
            self.assertEqual(len(lines), 2)
            self.assertIn("loaded", lines[0])
            self.assertIn("applied", lines[1])
