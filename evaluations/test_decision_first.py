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

    def test_motion_requires_observed_state_transition_at_each_viewport(self):
        from copy import deepcopy
        desktop = deepcopy(self.device)
        phone = deepcopy(self.device)
        report = {"devices": {"desktop": desktop, "phone": phone}}
        self.assertEqual(compliance(report, self.audit, self.conventions)["rules"]["state_transition_motion"], "unverified")
        desktop["state_transition_motion"] = {"passed": True}
        phone["state_transition_motion"] = {"passed": False}
        self.assertEqual(compliance(report, self.audit, self.conventions)["rules"]["state_transition_motion"], "fail")
        phone["state_transition_motion"]["passed"] = True
        self.assertEqual(compliance(report, self.audit, self.conventions)["rules"]["state_transition_motion"], "pass")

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

    def test_extended_visibility_and_keyboard_override_visual_claims(self):
        from copy import deepcopy
        desktop, phone = deepcopy(self.device), deepcopy(self.device)
        desktop["task_context"] = {"passed": False, "participants": []}
        desktop["native_keyboard"] = {"measured": True, "passed": False}
        phone["native_keyboard"] = {"measured": True, "passed": True}
        report = {"devices": {"desktop": desktop, "phone": phone}}
        result = compliance(report, self.audit, self.conventions)
        self.assertEqual(result["rules"]["information_navigation"], "fail")
        self.assertEqual(result["rules"]["dropdown_alignment"], "fail")
        phone["native_keyboard"] = {"measured": False}
        desktop["native_keyboard"] = {"measured": True, "passed": True}
        self.assertEqual(compliance(report, self.audit, self.conventions)["rules"]["dropdown_alignment"], "unverified")

    def test_session_limit_retry_preserves_availability_attempt(self):
        import json
        from tempfile import TemporaryDirectory
        from decision_first_study import archive_session_limit_attempt

        with TemporaryDirectory() as folder:
            case = Path(folder)
            initial = case / "initial"
            initial.mkdir()
            (case / "source").mkdir()
            (initial / "result.json").write_text(json.dumps({"status": "failed", "prototype": False}))
            log = initial / "native-output.jsonl"
            log.write_text(json.dumps({"type": "result", "result": "Ordinary implementation failure"}))
            self.assertFalse(archive_session_limit_attempt(case))
            log.write_text(json.dumps({"type": "result", "result": "You've hit your session limit"}))
            self.assertTrue(archive_session_limit_attempt(case))
            self.assertFalse(initial.exists())
            archived, = case.glob("initial-unavailable-*")
            self.assertTrue((archived / "result.json").exists())
            self.assertTrue((archived / "source").is_dir())

    def test_new_viewport_matrix_preserves_legacy_prompt_and_evidence(self):
        from copy import deepcopy
        from viewport_profiles import LEGACY_VIEWPORTS, load_viewport_profiles, profile_instruction

        profiles = load_viewport_profiles()
        self.assertEqual({item["id"] for item in profiles},
                         {"desktop", "shallow-pane", "agent-pane", "narrow-pane", "phone"})
        self.assertEqual(profile_instruction(LEGACY_VIEWPORTS), "")
        self.assertIn("856×828", profile_instruction(profiles))
        report = {"expected_viewports": len(profiles),
                  "devices": {profile["id"]: deepcopy(self.device) for profile in profiles}}
        self.assertEqual(compliance(report, self.audit, self.conventions)["rules"]["dropdown_alignment"], "pass")
        del report["devices"]["narrow-pane"]
        self.assertEqual(compliance(report, self.audit, self.conventions)["rules"]["dropdown_alignment"], "unverified")

    def test_rule_breakdown_keeps_missing_reviews_out_of_denominator(self):
        from decision_first_review import rule_breakdown
        rows = [{"independent_initial_audit": True, "initial_compliance": {"rules": {"geometry": "pass"}}},
                {"independent_initial_audit": False, "initial_compliance": {"rules": {"geometry": "unverified"}}}]
        result = rule_breakdown(rows, "initial", [{"id": "geometry"}])
        self.assertEqual(result["geometry"]["pass"], 1)
        self.assertEqual(result["geometry"]["unverified"], 0)

    def test_usage_totals_preserve_missing_native_telemetry(self):
        from decision_first_review import reported_usage_summary
        rows = [{"initial": {"reported_usage": {"output_tokens": 23}}, "repair": None},
                {"initial": {"reported_usage": {}}, "repair": {"reported_usage": {"output_tokens": 4}}}]
        self.assertEqual(reported_usage_summary(rows), {"native_attempts": 3,
                         "reported_totals": {"output_tokens": 27},
                         "reported_attempts_by_metric": {"output_tokens": 2}})

    def test_collision_feedback_accepts_natural_language(self):
        from decision_first_review import collision_explained
        self.assertTrue(collision_explained("Small Parcel can't take B2 — B2 holds Long Carton."))
        self.assertTrue(collision_explained("B2 is occupied."))
        self.assertFalse(collision_explained("Place a parcel in a slot."))

    def test_strict_ui_gate_requires_both_browser_and_review(self):
        from decision_first_review import strict_ui_acceptance
        score = {"counts": {"fail": 0, "unverified": 0}}
        self.assertTrue(strict_ui_acceptance({"passed": True}, self.audit, score))
        self.assertFalse(strict_ui_acceptance({"passed": False}, self.audit, score))
        self.assertFalse(strict_ui_acceptance({"passed": True}, None, score))
        score["counts"]["fail"] = 1
        self.assertFalse(strict_ui_acceptance({"passed": True}, self.audit, score))

    def test_new_disclosure_protocol_preserves_historical_prompt(self):
        from decision_first_study import condition_prompt, LEGACY_PROTOCOLS
        brief = {"id": "synthetic"}
        new = condition_prompt(brief, "convention-first", [])
        old = condition_prompt(brief, "convention-first", [], protocols=LEGACY_PROTOCOLS)
        self.assertIn("prefer anchored popovers or modal dialogs for hidden components", new)
        self.assertIn("Justify in-flow expansion by its benefit to the primary task", new)
        self.assertIn("preserves the primary workspace, evidence and scroll position", new)
        self.assertIn("give substantial disclosures a clearly clickable full heading", old)
