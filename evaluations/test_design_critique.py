"""Regression tests for the conservative autonomous UI selection gate."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).parent / "design-reasoning"))
from critique_review import accepted, AXES


class CritiqueGateTests(unittest.TestCase):
    def setUp(self):
        self.revision = {"status": "completed", "changed": True, "critique": True,
                         "critique_valid": True, "critique_before_edit": True}
        self.baseline = {"passed": True, "browser": {"desktop": {"overflow": 0, "errors": [], "unlabeledControls": 0}}}
        self.candidate = {"passed": True, "browser": {"desktop": {"overflow": 0, "errors": [], "unlabeledControls": 0}}}
        self.judgment = {"preference": "candidate", "execution_status": "completed",
                         "baseline": dict.fromkeys(AXES, 2), "candidate": dict.fromkeys(AXES, 3)}

    def test_accepts_only_a_completed_verified_improvement(self):
        self.assertTrue(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_retains_baseline_for_regression_or_incomplete_critique(self):
        self.candidate["passed"] = False
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))
        self.candidate["passed"] = True
        self.revision["critique_before_edit"] = False
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))
        self.revision["critique_before_edit"] = True
        self.revision["status"] = "timeout"
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_retains_baseline_for_tie_or_lower_legibility(self):
        self.judgment["preference"] = "tie"
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))
        self.judgment["preference"] = "candidate"
        self.judgment["candidate"]["legibility"] = 1
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_retains_baseline_when_browser_reports_new_overflow(self):
        self.candidate["browser"]["desktop"]["overflow"] = 1
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_retains_baseline_when_desktop_comparison_becomes_hidden(self):
        self.baseline = {"passed": True, "desktop": {"overflow": 0, "comparisonCoVisible": True}, "phone": {"overflow": 0}}
        self.candidate = {"passed": True, "desktop": {"overflow": 0, "comparisonCoVisible": False}, "phone": {"overflow": 0}}
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_retains_baseline_when_judge_was_incomplete(self):
        self.judgment["execution_status"] = "timeout"
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))


if __name__ == "__main__":
    unittest.main()
