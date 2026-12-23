"""Regression tests for the conservative autonomous UI selection gate."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).parent / "design-reasoning"))
from critique_review import accepted, AXES
from convention_audit import load_conventions, convention_gate
from workspace_composition_study import FIXTURES as WORKSPACE_FIXTURES, TASKS as WORKSPACE_TASKS, instructions as workspace_instructions, content_fit_references


class WorkspaceCompositionStudyTests(unittest.TestCase):
    def test_matched_prompts_differ_only_by_frozen_composition_guidance(self):
        delta = '\n' + (WORKSPACE_FIXTURES / 'guidance-composition.md').read_text()
        reservation_delta = (WORKSPACE_FIXTURES / 'guidance-reservation.md').read_text()
        budget_delta = (WORKSPACE_FIXTURES / 'guidance-budget.md').read_text()
        capacity_delta = (WORKSPACE_FIXTURES / 'guidance-capacity.md').read_text()
        reference_delta = (WORKSPACE_FIXTURES / 'guidance-reference.md').read_text()
        for fixture in WORKSPACE_TASKS:
            with self.subTest(fixture=fixture):
                control = workspace_instructions('control', fixture)
                treatment = workspace_instructions('composition', fixture)
                self.assertNotIn(delta, control)
                self.assertEqual(treatment.replace(delta, '', 1), control)
                self.assertEqual(workspace_instructions('reservation', fixture).replace(reservation_delta, '', 1), treatment)
                measured_control = workspace_instructions('allocation-control', fixture)
                self.assertEqual(measured_control, workspace_instructions('reservation', fixture))
                self.assertEqual(workspace_instructions('allocation-budget', fixture).replace(budget_delta, '', 1), measured_control)
                self.assertEqual(workspace_instructions('allocation-capacity', fixture).replace(capacity_delta, '', 1), workspace_instructions('allocation-budget', fixture))
                self.assertEqual(workspace_instructions('allocation-reference', fixture).replace(reference_delta, '', 1), workspace_instructions('allocation-capacity', fixture))

    def test_content_fit_discounts_idle_area_and_respects_viewport_ceiling(self):
        observations = [{'profile': 'pane', 'short': {'availableHeight': 526,
            'columns': [{'top': 90, 'bottom': 534}, {'top': 90, 'bottom': 550}],
            'gaps': {'exceptions-panel': 12, 'detail-panel': 163}}}]
        result = content_fit_references(observations)[0]
        self.assertEqual(result['estimated_useful_column_heights_px'], [444, 313])
        self.assertEqual(result['content_fit_reference_px'], 444)
        self.assertEqual(result['suggested_upper_bound_px'], 476)
        observations[0]['short']['availableHeight'] = 430
        result = content_fit_references(observations)[0]
        self.assertEqual(result['content_fit_reference_px'], 430)
        self.assertEqual(result['suggested_upper_bound_px'], 430)


class CritiqueGateTests(unittest.TestCase):
    def setUp(self):
        self.revision = {"status": "completed", "changed": True, "critique": True,
                         "critique_valid": True, "critique_before_edit": True}
        self.baseline = {"passed": True, "browser": {"desktop": {"overflow": 0, "errors": [], "unlabeledControls": 0}}}
        self.candidate = {"passed": True, "browser": {"desktop": {"overflow": 0, "errors": [], "unlabeledControls": 0}}}
        self.judgment = {"preference": "candidate", "execution_status": "completed",
                         "baseline": dict.fromkeys(AXES, 2), "candidate": dict.fromkeys(AXES, 3)}
        conventions = load_conventions()
        self.revision["convention_audit"] = {
            rule["id"]: {"status": "not_applicable" if rule.get("browser_check") else "pass",
                         "evidence": "Representative test surface", "reason": "Static surface has no measured control"}
            for rule in conventions
        }
        self.judgment["candidate_conventions"] = {
            key: dict(value) for key, value in self.revision["convention_audit"].items()
        }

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

    def test_relative_quality_cannot_override_missing_convention(self):
        del self.revision["convention_audit"]["title_case"]
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_exception_requires_contextual_reason_and_independent_agreement(self):
        entry = {"status": "exception", "evidence": "Explicit adapter consent", "reason": ""}
        self.revision["convention_audit"]["concise_copy"] = entry
        self.judgment["candidate_conventions"]["concise_copy"] = dict(entry)
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))
        entry["reason"] = "The operation needs unambiguous confirmation."
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))
        self.judgment["candidate_conventions"]["concise_copy"]["reason"] = entry["reason"]
        self.assertTrue(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_dimension_regression_blocks_otherwise_preferred_candidate(self):
        entry = {"status": "pass", "evidence": "Recipe bounds were measured"}
        self.revision["convention_audit"]["dimension_stability"] = entry
        self.judgment["candidate_conventions"]["dimension_stability"] = dict(entry)
        self.candidate["layout_stability"] = [{"max_shift_px": 52}]
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))
        self.candidate["layout_stability"] = [{"max_shift_px": 0}]
        self.assertTrue(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_unmeasured_dimension_claim_cannot_pass(self):
        entry = {"status": "pass", "evidence": "Final screenshot"}
        self.revision["convention_audit"]["dimension_stability"] = entry
        self.judgment["candidate_conventions"]["dimension_stability"] = dict(entry)
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_measured_transition_can_resolve_designer_uncertainty(self):
        self.revision["convention_audit"]["dimension_stability"] = {
            "status": "unverified", "evidence": "Reserved recipe slot", "reason": "Browser unavailable"}
        self.judgment["candidate_conventions"]["dimension_stability"] = {
            "status": "pass", "evidence": "Measured loading and settled bounds"}
        self.candidate["layout_stability"] = [{"max_shift_px": 0}]
        self.assertTrue(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_icon_tooltip_requires_hover_and_focus(self):
        entry = {"status": "pass", "evidence": "Refresh control"}
        self.revision["convention_audit"]["familiar_icon_actions"] = entry
        self.judgment["candidate_conventions"]["familiar_icon_actions"] = dict(entry)
        browser = self.candidate["browser"]["desktop"]
        browser["iconTooltips"] = [{"named": True, "hover": True, "focus": False}]
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))
        browser["iconTooltips"][0]["focus"] = True
        self.assertTrue(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_unreviewed_secondary_view_blocks_application_selection(self):
        from copy import deepcopy

        self.candidate["surface_reports"] = {"Data": {}}
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))
        designer = self.revision["convention_audit"]
        reviewer = self.judgment["candidate_conventions"]
        designer["surface_audits"] = {"Data": deepcopy(designer)}
        reviewer["surface_audits"] = {"Data": deepcopy(reviewer)}
        self.assertTrue(accepted(self.revision, self.baseline, self.candidate, self.judgment))
        reviewer["surface_audits"]["Data"]["title_case"] = {
            "status": "fail", "evidence": "Uncapitalized action label", "reason": "Visible secondary control"}
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_retains_baseline_when_judge_was_incomplete(self):
        self.judgment["execution_status"] = "timeout"
        self.assertFalse(accepted(self.revision, self.baseline, self.candidate, self.judgment))

    def test_staged_motion_context_provides_observations_without_verdicts(self):
        import json
        import tempfile
        from staged_review import motion_observations

        with tempfile.TemporaryDirectory() as folder:
            baseline = Path(folder)
            profiles = {"phone": {"no-preference": {"animated": False}, "reduce": {"animated": False}}}
            (baseline / "replay.json").write_text(json.dumps({"motion": {"passed": False, "profiles": profiles}}))
            (baseline / "evidence-motion.json").write_text(json.dumps({"passed": False, "profiles": profiles}))
            observed = json.loads(motion_observations(baseline).split("BROWSER MOTION OBSERVATIONS\n", 1)[1])
            self.assertEqual(observed, {"tab_switches": profiles, "evidence_selection": profiles})

    def test_frozen_skill_links_resolve_in_both_native_workspaces(self):
        import tempfile
        from run import install_study_skills

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            snapshot = root / "snapshot"
            (snapshot / "design-system").mkdir(parents=True)
            (snapshot / "design-system/README.md").write_text("Frozen guide")
            (snapshot / "skills/marble-ui").mkdir(parents=True)
            (snapshot / "skills/marble-ui/SKILL.md").write_text("[Guide](../../design-system/README.md)")
            for agent, native in (("claude", ".claude"), ("codex", ".agents")):
                workspace = root / agent
                workspace.mkdir()
                install_study_skills(workspace, snapshot, agent)
                guide = workspace / native / "skills/marble-ui/../../design-system/README.md"
                self.assertEqual(guide.resolve(), (workspace / "design-system/README.md").resolve())
                self.assertEqual(guide.read_text(), "Frozen guide")


if __name__ == "__main__":
    unittest.main()
