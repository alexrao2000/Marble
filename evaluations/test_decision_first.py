"""Checks for measured evidence in the matched design study."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).parent / "design-reasoning"))
from decision_first_review import browser_conventions, compliance, finish_study, task_checks
from convention_audit import load_conventions


class DecisionFirstEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.conventions = load_conventions()
        self.audit = {
            rule["id"]: {"status": "pass", "evidence": "Reviewed screenshot"}
            for rule in self.conventions
        }
        self.device = {
            "tasks": ["one", "two", "three"],
            "iconTooltips": [{"named": True, "icon_only": True, "hover": True, "focus": True}],
            "chevrons": [{"measured": True, "delta": 0, "inset": 12, "inside": True}],
            "layout_stability": {"measured": True, "max_shift_px": 0},
        }

    def test_unavailable_browser_does_not_certify_measured_rules(self):
        result = compliance({"devices": {}}, self.audit, self.conventions)
        self.assertEqual(result["rules"]["dropdown_alignment"], "unverified")
        self.assertEqual(result["rules"]["dimension_stability"], "unverified")
        self.assertEqual(task_checks({"devices": {}}), 0)

    def test_geometry_and_tooltip_failures_override_review(self):
        from copy import deepcopy
        phone = deepcopy(self.device)
        phone["layout_stability"]["max_shift_px"] = 18
        phone["iconTooltips"][0]["focus"] = False
        report = {"devices": {"desktop": self.device, "phone": phone}}
        result = compliance(report, self.audit, self.conventions)
        self.assertEqual(result["rules"]["dimension_stability"], "fail")
        self.assertEqual(result["rules"]["familiar_icon_actions"], "fail")
        self.assertEqual(result["rules"]["dropdown_alignment"], "pass")
        self.assertEqual(task_checks(report), 6)

    def test_native_arrow_with_unknown_geometry_is_unverified(self):
        from copy import deepcopy
        phone = deepcopy(self.device)
        phone["chevrons"] = [{"measured": False, "native": True}]
        report = {"devices": {"desktop": self.device, "phone": phone}}
        self.assertNotIn("dropdown_alignment", browser_conventions(report))
        self.assertEqual(compliance(report, self.audit, self.conventions)["rules"]["dropdown_alignment"], "unverified")

    def test_repaired_pair_needs_fresh_final_review(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        brief = {"id": "example"}
        jobs = [(brief, "claude", condition) for condition in ("direct", "reasoning-first")]
        initial = {("example", "claude", condition): {"report": {"prototype": True}}
                   for condition in ("direct", "reasoning-first")}
        repaired = {("example", "claude", "direct"): {"report": {"prototype": True}}}
        initial_reviews = {("example", "claude"): {"audits": {"direct": self.audit}}}
        with patch("decision_first_review.collect_browsers", side_effect=[initial, repaired]), \
             patch("decision_first_review.visual_reviews", side_effect=[initial_reviews, {}]), \
             patch("decision_first_review.summarize") as summary:
            finish_study(SimpleNamespace(phase="summarize"), {}, jobs)
        self.assertEqual(summary.call_args.args[-1], {})
