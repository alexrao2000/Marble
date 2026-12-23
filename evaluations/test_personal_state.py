import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from marble_state import budget
from marble_telemetry import append, load


class PersonalStateTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.state = self.base / "personal"
        self.env = {**os.environ, "MARBLE_CONFIG": str(self.base / "config.json"),
                    "CLAUDE_CONFIG_DIR": str(self.base / "claude"), "CODEX_HOME": str(self.base / "codex"), "MARBLE_REVIEW_DISABLE_BACKGROUND": "1",
                    "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.test",
                    "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.test"}

    def command(self, *args, success=True):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/marble.py"), *map(str, args)],
                                env=self.env, capture_output=True, text=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result

    def git(self, *args, cwd=None):
        return subprocess.check_output(["git", "-C", str(cwd or self.state), *args], env=self.env, text=True).strip()

    def initialize(self, *packages):
        self.command("init", "--state", self.state, "--inherit", *packages)
        paths = [".gitignore", ".marble-state.json", "memory", "codex/MEMORY.md", "observations"]
        for path in ("packages.json", "config/preferences.md", "skills", "codex/memory"):
            p = self.state / path
            if p.is_file() or (p.is_dir() and any(p.iterdir())):
                paths.append(path)
        self.command("save", "-m", "Initialize", *paths)

    def memory(self, slug):
        p = self.state / "memory" / f"{slug}.md"
        p.write_text(f"---\nname: {slug}\ndescription: Test {slug}\ntype: feedback\n---\nNote.\n")
        return p

    def test_reviewer_archives_only_confirmed_clean_trial_and_saves_selected_paths(self):
        from hashlib import sha256
        from marble_review import run_review
        self.initialize()
        trial = self.state / "memory/trial.md"
        trial.write_text("---\nname: trial\ndescription: Test hypothesis\nmetadata:\n"
                         "  type: feedback\n  lifecycle: hypothesis\n  evidence_change: trial-one\n---\nOriginal.\n")
        digest = sha256(trial.read_bytes()).hexdigest()
        ledger = self.state / "evidence/history.jsonl"
        ledger.parent.mkdir(exist_ok=True)
        ledger.write_text(json.dumps({"type": "change", "id": "trial-one", "issue": "criterion",
                                      "date": "2026-12-01", "origin": "user-feedback",
                                      "why": "Observed issue", "criterion": "Maintain requirement"}) + "\n")
        config = self.state / "config/hypothesis-review.json"
        config.parent.mkdir(exist_ok=True)
        config.write_text(json.dumps({"defaults": {"auto_archive": True}}))
        self.command("record-check", "--change", "trial-one", "--activity", "replay",
                     "--result", "did-not-help", "--date", "2026-12-22",
                     "--evidence", "Objective paired regression", "--before", "Requirement passed",
                     "--after", "Requirement failed", "--revision", digest, "--unit", "control-1",
                     "--verification", "objective", "--baseline-score", "1", "--candidate-score", "0",
                     "--guardrails", "regressed")
        self.command("index")
        def run():
            return run_review(self.state, apply=True, report_path=self.base / "review.json",
                              history_path=self.base / "review-history.jsonl", lock_path=self.base / "review.lock",
                              native_log=self.base / "native.jsonl", recovery_log=self.base / "recovery.jsonl")
        self.assertEqual(run()["trials"][0]["decision"], "removal-ready")
        self.assertTrue(trial.exists())
        self.command("save", "-m", "Save trial", "memory/trial.md", "evidence/history.jsonl", "config/hypothesis-review.json")
        unrelated = self.memory("unrelated")
        result = run()
        self.assertEqual(result["trials"][0]["decision"], "retired")
        self.assertFalse(trial.exists())
        archive = next((self.state / "memory/retired").glob("trial-*.md"))
        self.assertEqual(sha256(archive.read_bytes()).hexdigest(), digest)
        self.assertTrue(unrelated.exists())
        self.assertIn("memory/unrelated.md", self.git("status", "--short", "--untracked-files=all"))
        self.assertNotIn("trial.md)", (self.state / "memory/MEMORY.md").read_text())
        self.assertEqual(len(run()["retirements"]), 1)

    def test_read_entry_cli_reports_exact_version_and_rejects_other_files(self):
        from hashlib import sha256
        self.initialize()
        file=self.memory("trial")
        result=self.command("read-entry", "memory/trial.md")
        header, body=result.stdout.split("\n",1)
        receipt=json.loads(header.removeprefix("Marble retrieval: "))
        self.assertEqual(receipt["sha256"],sha256(file.read_bytes()).hexdigest())
        self.assertEqual(body,file.read_text())
        self.command("read-entry",".marble-state.json",success=False)

    def test_record_check_cli_distinguishes_activity_and_validates(self):
        self.initialize()
        ledger = self.state / "evidence/history.jsonl"
        ledger.parent.mkdir(exist_ok=True)
        initial = json.dumps({"type": "change", "id": "trial", "issue": "usage",
                              "date": "2026-12-01", "origin": "user-feedback",
                              "why": "Observed issue", "criterion": "Verified outcome"})
        ledger.write_text(initial)
        command = ("record-check", "--change", "trial", "--activity", "development",
                   "--date", "2026-12-21", "--evidence", "Observed outcome without comparator")
        self.command(*command, "--result", "helped", success=False)
        self.assertEqual(ledger.read_text(), initial)
        result = json.loads(self.command(*command, "--result", "inconclusive").stdout)
        self.assertEqual(result["activity"], "development")
        self.assertEqual(len(ledger.read_text().splitlines()), 2)
        self.assertIn("evidence/history.jsonl", self.git("status", "--short", "--untracked-files=all"))
        self.command("save", "-m", "Record outcome", "evidence/history.jsonl")
        self.assertEqual(self.git("status", "--short"), "")

    def test_fresh_selective_save_and_pending_index(self):
        self.initialize()
        self.assertFalse(list((self.state / "memory").glob("feedback_*.md")))
        alpha, beta = self.memory("alpha"), self.memory("beta")
        self.command("index")
        self.git("add", "memory/beta.md")
        self.command("save", "-m", "Save alpha", "memory/alpha.md")
        saved = self.git("show", "HEAD:memory/MEMORY.md")
        self.assertIn("alpha.md", saved)
        self.assertNotIn("beta.md", saved)
        self.assertIn("beta.md", (self.state / "memory/MEMORY.md").read_text())
        self.assertIn("memory/beta.md", self.git("diff", "--cached", "--name-only"))
        self.command("index", "--check")
        self.assertTrue(alpha.exists() and beta.exists())

    def test_inherit_and_keep_edits(self):
        self.initialize("preferences", "skills")
        path = self.state / "memory/feedback_plain_english.md"
        original = path.read_text()
        path.write_text(original + "\nLocal adaptation.\n")
        response = self.command("import", "preferences")
        self.assertEqual(json.loads(response.stdout)["updated"], [])
        self.assertIn("Local adaptation", path.read_text())
        # The original public package remains unchanged and a link in a skill remains functional.
        self.assertEqual((ROOT / "memory/feedback_plain_english.md").read_text(), original)
        self.assertTrue((self.state / "skills/client-names/hooks/commit-msg").is_symlink())

    def test_preexisting_local_file_conflict(self):
        self.initialize()
        target = self.state / "memory/feedback_plain_english.md"
        target.write_text("---\nname: own\ndescription: My preference\n---\nMy own text.\n")
        response = self.command("import", "preferences", success=False)
        self.assertIn("memory/feedback_plain_english.md", json.loads(response.stdout)["conflicts"])
        self.assertIn("My own text", target.read_text())
        self.command("import", "preferences", "--keep-local")
        self.assertIn("My own text", target.read_text())

    def test_sync_only_saved_history_and_restore(self):
        self.initialize()
        remote = self.base / "remote.git"
        subprocess.run(["git", "init", "--bare", "-b", "main", str(remote)], check=True, capture_output=True)
        self.command("remote", remote, "--confirm-private")
        self.memory("pending")
        self.command("sync")
        self.assertNotIn("pending", self.git("ls-tree", "-r", "--name-only", "main", cwd=remote))
        self.command("save", "-m", "Save pending", "memory/pending.md")
        self.command("sync")
        restored = self.base / "second-device"
        self.command("restore", "--state", restored, "--remote", remote, "--confirm-private")
        self.assertTrue((restored / "memory/pending.md").exists())
        self.assertEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "HEAD", cwd=restored))

    def test_adapter_preserves_native_project_memory(self):
        self.initialize()
        claude = self.base / "claude"
        claude.mkdir()
        (claude / "CLAUDE.md").write_text("Existing instruction.\n")
        (claude / "settings.json").write_text('{"theme":"dark","hooks":{"SessionStart":[]}}')
        self.command("install-agents", "--agent", "both")
        self.command("install-agents", "--agent", "both")
        self.assertIn("Existing instruction", (claude / "CLAUDE.md").read_text())
        for loader in (claude / "CLAUDE.md", self.base / "codex/AGENTS.md"):
            guidance = loader.read_text()
            self.assertIn("including focused edits to an existing interface", guidance)
            self.assertIn("use the marble-ui skill", guidance)
        self.assertEqual((claude / "CLAUDE.md").read_text().count("<!-- marble:begin -->"), 1)
        settings = json.loads((claude / "settings.json").read_text())
        self.assertEqual(settings["theme"], "dark")
        self.assertNotIn("autoMemoryDirectory", settings)
        for name in ("one", "two"):
            project = self.base / name
            project.mkdir()
            native = self.base / (name + "-native")
            native.mkdir()
            self.command("project", "--cwd", project, "--native-dir", native, "--redirect", "--id", name)
            destination = self.state / "projects" / name / "memory"
            (destination / "MEMORY.md").write_text(f"Project {name}\n")
            settings = json.loads((project / ".claude/settings.local.json").read_text())
            self.assertEqual(Path(settings["autoMemoryDirectory"]), destination.resolve())
            self.assertFalse(list(native.iterdir()))
            self.assertIn(str(destination.resolve()), self.command("context", "--agent", "codex", "--cwd", project).stdout)
        first = self.state / "projects/one/memory/MEMORY.md"
        self.command("index")
        self.assertEqual(first.read_text(), "Project one\n")

    def test_native_skill_install_includes_ui_edit_workflow(self):
        from marble_adapters import install_skills
        self.initialize()
        target = self.base / "agent-skills"
        install_skills(self.state, target, False)
        for name in ("marble-ui", "compact-metadata", "aligned-dropdowns"):
            self.assertTrue((target / name / "SKILL.md").is_file())
        self.assertIn("focused visual or interaction fixes", (target / "marble-ui/SKILL.md").read_text())

    def test_automatic_save_requires_opt_in_and_exact_evidence(self):
        from hashlib import sha256
        self.initialize()
        entry = self.memory("verified")
        evidence = self.base / "evidence.json"
        evidence.write_text(json.dumps({"entries":{"memory/verified.md":{"validation":"explicit-user-preference","result":"passed","sha256":sha256(entry.read_bytes()).hexdigest(),"evidence":"Confirmed synthetic preference"}}}))
        self.command("save", "--automatic", "--evidence", evidence, "-m", "Save", "memory/verified.md", success=False)
        (self.state / "config").mkdir(exist_ok=True)
        (self.state / "config/persistence.json").write_text('{"automatic_saves":true,"accepted_validations":["explicit-user-preference"]}')
        entry.write_text(entry.read_text() + "changed")
        self.command("save", "--automatic", "--evidence", evidence, "-m", "Save", "memory/verified.md", success=False)
        entry.write_text(entry.read_text().removesuffix("changed"))
        self.command("save", "--automatic", "--evidence", evidence, "-m", "Save", "memory/verified.md")
        self.assertIn("verified.md", self.git("show", "HEAD:memory/MEMORY.md"))
        result = json.loads(self.command("index", "--consider-layout").stdout)
        self.assertFalse(result["layout_considerations"]["consider_restructuring"])

    def test_native_budget_and_sdk_redaction(self):
        index = self.base / "MEMORY.md"
        index.write_text("x\n" * 201)
        self.assertTrue(budget(index)["over_native_limit"])
        index.write_text("x" * 25601)
        self.assertTrue(budget(index)["over_native_limit"])
        log = self.base / "local.jsonl"
        with self.assertRaises(ValueError):
            append(log, {"session":"s", "agent":"codex", "prompt":"private"})
        append(log, {"session":"s", "agent":"codex", "lookups":1})
        self.assertEqual(load(log)[("codex", "s")]["lookups"], 1)
        self.assertNotIn("private", log.read_text())


if __name__ == "__main__":
    unittest.main()
