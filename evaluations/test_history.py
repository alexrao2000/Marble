import json
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from evaluation_history import evaluation_report, load_history


def change(identifier, origin, day="2026-12-01", issue="interaction"):
    return {"type": "change", "id": identifier, "origin": origin, "date": day,
            "issue": issue, "why": "Recorded cause", "criterion": "Observable outcome"}


def check(identifier, target, result, **detail):
    return {"type": "check", "id": identifier, "change": target, "date": "2026-12-03",
            "result": result, "evidence": "Replay evidence", **detail}


class EvaluationHistoryTest(unittest.TestCase):
    def load_events(self, *events):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.jsonl"
            path.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
            return load_history(path)

    def test_origin_outcome_and_recurrence_survive_follow_up(self):
        changes = self.load_events(
            change("first", "user-feedback"),
            check("returned", "first", "recurred"),
            change("second", "self-detected", "2026-12-03"),
            check("replay", "second", "helped", before="Failed check", after="Passed check"),
            change("unchecked", "mixed", "2026-12-04", "another-issue"),
        )
        report = evaluation_report(changes)
        self.assertEqual(report["origin_counts"], {"user-feedback": 1, "self-detected": 1, "mixed": 1})
        self.assertEqual(report["outcome_counts"], {"recurred": 1, "helped": 1, "pending": 1})
        self.assertEqual(report["recurrences"], 1)
        self.assertEqual(report["issues"]["interaction"]["current_result"], "helped")

    def test_same_issue_edited_twice_is_not_a_recurrence(self):
        changes = self.load_events(
            change("newer", "self-detected", "2026-12-03"),
            change("backfill", "unknown"),
            check("historical-replay", "backfill", "inconclusive"),
        )
        report = evaluation_report(changes)
        self.assertEqual(report["recurrences"], 0)
        self.assertEqual(report["issues"]["interaction"]["current_result"], "pending")

    def test_rejects_success_without_comparable_evidence(self):
        with self.assertRaisesRegex(ValueError, "before must contain text"):
            self.load_events(change("first", "user-feedback"), check("replay", "first", "helped"))

    def test_rejects_check_against_an_unrecorded_fix(self):
        with self.assertRaisesRegex(ValueError, "unknown change"):
            self.load_events(check("replay", "missing", "recurred"))

    def test_tracked_history_loads(self):
        self.assertTrue(load_history(ROOT / "evaluations" / "history.jsonl"))
