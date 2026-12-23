import json
import io
from contextlib import redirect_stdout
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import marble_review as review
from evaluation_history import record_check, unit_digest, load_history
from hashlib import sha256
from marble_state import write_json


class HypothesisReviewTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        (self.root / "memory").mkdir()
        (self.root / "evidence").mkdir()
        self.file = self.root / "memory/trial.md"
        self.file.write_text("---\nname: trial\ndescription: Hypothesis\nmetadata:\n"
                             "  type: feedback\n  lifecycle: hypothesis\n  evidence_change: trial-one\n---\nTrial guidance.\n")
        self.revision = sha256(self.file.read_bytes()).hexdigest()
        self.ledger = self.root / "evidence/history.jsonl"
        self.ledger.write_text(json.dumps({"type": "change", "id": "trial-one", "issue": "criterion",
                                           "date": "2026-12-01", "origin": "user-feedback",
                                           "why": "A mistake", "criterion": "Resolve a concrete request correctly"}) + "\n")
        self.rows = []
        self.config = {}

    def note(self, activity="ordinary", unit="a", outcome="met", revision=None, verification="objective", **kwargs):
        return record_check(self.ledger, "trial-one", activity, kwargs.pop("result", "inconclusive"),
                            "Verified synthetic criterion", day="2026-12-22",
                            revision=self.revision if revision is None else revision, unit=unit,
                            verification=verification, outcome=outcome, **kwargs)

    def pair(self, unit, baseline=0, candidate=1, guardrails="preserved", **kwargs):
        return self.note(activity=kwargs.pop("activity", "replay"), unit=unit, outcome="met",
                         baseline=baseline, candidate=candidate, guardrails=guardrails,
                         before="Baseline measured", after="Candidate measured", **kwargs)

    def decision(self):
        return list(review.review_trials(self.root, load_history(self.ledger), self.rows, self.config))[0]

    def exposure(self, session, task, revision=None, at="2026-12-22T12:00:00Z", workspace="other"):
        self.rows.append({"agent": "codex", "session": session, "task": task, "path": "memory/trial.md",
                          "scope": "personal", "sha256": self.revision if revision is None else revision,
                          "at": at, "workspace_activity": workspace})

    def test_exposures_are_not_outcomes(self):
        self.exposure("a", "1")
        self.exposure("a", "1")  # native and recovered overlap
        self.exposure("b", "2", revision="")
        self.exposure("c", "3", workspace="development")
        result = self.decision()
        self.assertEqual(result["decision"], "collecting")
        self.assertEqual(result["evidence"]["current_revision_exposures"], 2)
        self.assertEqual(result["evidence"]["unversioned_exposures"], 1)
        self.assertEqual(result["evidence"]["scored_context_units"], 0)
        self.assertEqual(result["evidence"]["unscored_exposed_chats"], 1)

    def test_ordinary_notes_need_matched_evidence_and_independent_units(self):
        self.note(unit="a", session="chat-one")
        self.note(unit="b", session="chat-one")
        self.assertEqual(self.decision()["evidence"]["context_outcomes"], {"met": 1})
        self.note(unit="a", session="chat-two")
        self.assertEqual(self.decision()["next_action"], "targeted-replay")
        self.pair("p-one")
        self.pair("p-one")
        self.assertNotEqual(self.decision()["decision"], "promotion-ready")
        self.pair("p-two")
        self.assertEqual(self.decision()["decision"], "promotion-ready")

    def test_development_is_useful_but_not_independent_ordinary_evidence(self):
        self.note(activity="development", unit="dev-one")
        self.note(activity="development", unit="dev-two")
        self.pair("pair-one")
        self.pair("pair-two")
        self.assertEqual(self.decision()["decision"], "collecting")
        self.config = {"trials": {"trial-one": {"scope": "development"}}}
        self.assertEqual(self.decision()["decision"], "promotion-ready")

    def test_legacy_old_and_unverified_evidence_cannot_trigger_decisions(self):
        self.note(unit="a", verification="unverified")
        self.note(unit="b", revision="0"*64)
        self.pair("old", revision="0"*64, guardrails="regressed")
        record_check(self.ledger, "trial-one", "replay", "helped", "Legacy comparison",
                     "Before", "After", "2026-12-22")
        result = self.decision()
        self.assertEqual(result["decision"], "collecting")
        self.assertEqual(result["evidence"]["comparison_units"], 0)
        self.assertEqual(result["evidence"]["scored_context_units"], 0)
        self.assertEqual(result["evidence"]["other_or_unattributed_checks"], 3)

    def test_exact_prior_retrieval_resolves_unversioned_normal_note(self):
        record_check(self.ledger, "trial-one", "ordinary", "inconclusive", "Observed outcome",
                     day="2026-12-22", session="native-session", outcome="met", verification="objective")
        row = load_history(self.ledger)[0]["checks"][-1]
        self.exposure("native-session", "1", at="2026-12-21T12:00:00Z")
        self.exposure("native-session", "2", revision="a"*64, at="2099-01-01T00:00:00Z")
        self.assertEqual(review.revision_for(row, self.rows), self.revision)
        self.assertEqual(self.decision()["evidence"]["context_outcomes"], {"met": 1})
        self.exposure("native-session", "3", revision="b"*64, at="2026-12-21T11:00:00Z")
        self.assertEqual(self.decision()["evidence"]["scored_context_units"], 0)

    def test_repeat_misses_and_guardrail_uncertainty_request_targeted_tests(self):
        self.note(unit="a", outcome="missed", verification="user-feedback")
        self.note(unit="b", outcome="missed")
        self.assertEqual(self.decision()["next_action"], "targeted-replay")
        self.pair("one", guardrails="unknown")
        self.assertEqual(self.decision()["evidence"]["paired_effects"], {"unknown-guardrail": 1})

    def test_sufficient_neutral_comparisons_and_required_regressions_warrant_removal(self):
        self.pair("a", baseline=0.5, candidate=0.5)
        self.pair("a", baseline=0.5, candidate=0.5)
        self.pair("b", baseline=0.5, candidate=0.52)
        self.assertNotEqual(self.decision()["decision"], "removal-ready")
        self.pair("c", baseline=0.5, candidate=0.5)
        self.assertEqual(self.decision()["decision"], "removal-ready")
        self.pair("d", baseline=0.1, candidate=0.9, guardrails="regressed")
        self.assertEqual(self.decision()["next_action"], "matched-regression")

    def test_conflicting_repeated_pair_and_policy_thresholds(self):
        self.pair("a", baseline=0.1, candidate=0.9)
        self.pair("a", baseline=0.9, candidate=0.1)
        result = self.decision()
        self.assertEqual(result["evidence"]["paired_effects"], {"conflicted": 1})
        self.assertEqual(result["decision"], "further-testing")
        self.config = {"trials": {"trial-one": {"min_positive_units": 4, "meaningful_effect": 0.2}}}
        self.assertEqual(self.decision()["policy"]["min_positive_units"], 4)

    def test_comparisons_of_different_metrics_are_not_pooled(self):
        self.note(unit="a")
        self.note(unit="b")
        self.pair("one", metric="latency")
        self.pair("two", metric="quality")
        self.assertEqual(self.decision()["evidence"]["comparison_units"], 0)
        self.config = {"trials": {"trial-one": {"metric": "latency"}}}
        self.assertEqual(self.decision()["evidence"]["comparison_units"], 1)
        self.assertEqual(self.decision()["evidence"]["other_metric_checks"], 1)

    def test_invalid_structured_outcome_keeps_ledger_intact(self):
        original = self.ledger.read_bytes()
        with self.assertRaises(ValueError):
            self.pair("one", candidate=2)
        with self.assertRaises(ValueError):
            self.note(outcome="success")
        with self.assertRaises(ValueError):
            self.pair(None)
        self.assertEqual(self.ledger.read_bytes(), original)

    def test_background_review_writes_change_only_history_and_queue(self):
        files = {name: self.root / (name + ".json") for name in ("report", "history", "lock", "native", "recovery")}
        def run():
            return review.run_review(self.root, report_path=files["report"], history_path=files["history"],
                                     lock_path=files["lock"], native_log=files["native"], recovery_log=files["recovery"])
        self.assertEqual(run()["decision_counts"], {"collecting": 1})
        self.assertEqual(len(files["history"].read_text().splitlines()), 1)
        run()
        self.assertEqual(len(files["history"].read_text().splitlines()), 1)
        self.pair("one", guardrails="regressed")
        self.assertEqual(run()["decision_counts"], {"removal-ready": 1})
        self.assertEqual(len(files["history"].read_text().splitlines()), 2)

    def test_sync_notice_only_announces_new_action(self):
        report = self.root / "report.json"
        notice = self.root / "notice.json"
        report.write_text(json.dumps({"trials": [{"change": "trial-one", "revision": self.revision,
                                                  "decision": "promotion-ready", "next_action": "prepare-proposal"}]}))
        with patch.dict("os.environ", {"MARBLE_REVIEW_DISABLE_BACKGROUND": "0"}):
            first = io.StringIO()
            with redirect_stdout(first):
                review.review_notice(report, notice)
            self.assertIn("1 promotion-ready", first.getvalue())
            repeated = io.StringIO()
            with redirect_stdout(repeated):
                review.review_notice(report, notice)
            self.assertEqual(repeated.getvalue(), "")

    def test_background_scheduler_is_detached_and_force_refreshes(self):
        path = self.root / "report.json"
        with patch.object(review, "REPORT", path), patch.object(review, "state_root", return_value=self.root), patch.object(review.subprocess, "Popen") as spawn, patch.dict("os.environ", {"MARBLE_REVIEW_DISABLE_BACKGROUND": "0"}):
            review.schedule_review()
            self.assertEqual(spawn.call_count, 1)
            self.assertTrue(spawn.call_args.kwargs["start_new_session"])
            self.assertIn("--recover", spawn.call_args.args[0])
            path.write_text("{}")
            review.schedule_review()
            self.assertEqual(spawn.call_count, 1)
            review.schedule_review(force=True)
            self.assertEqual(spawn.call_count, 2)


if __name__ == "__main__":
    unittest.main()
