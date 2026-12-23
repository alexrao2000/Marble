"""Run matched native-agent UI studies using frozen design-system revisions."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import shutil
import subprocess
import tarfile
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
BRIEFS = Path(__file__).with_name("briefs.json")
REVISIONS = {"baseline": "8d5234425096", "reasoning": "83f798f52b59"}
MODELS = {"claude": "opus", "codex": "gpt-6.2-sol"}
INSTRUCTIONS = """This is a controlled synthetic UI design assignment. Follow the pinned
design-system/README.md and its relevant linked guidance in this workspace.
Use only the provided files and the product brief below. For this experiment,
do not use personal memory, sync repositories, load other projects, access the
internet, delegate, or install dependencies. Keep all file work in this isolated
workspace. Use the supplied design workflow as written.

Build a compelling, accessible primary product workspace as an interactive,
self-contained index.html (embedded CSS and JavaScript, no external dependencies).
Use the supplied data and make the listed user tasks genuinely work; preserve
the constraints. Optimize for a normal desktop viewport and a narrow phone
viewport. Use a small amount of text and meaningful visual hierarchy. Write
design-notes.md with the considered concepts, chosen concept, actual aesthetic
choices, and how the user can execute the listed tasks. Preserve any additional
design-workflow artifacts you produce. No need to deploy or open a browser.
Complete the implementation within this one session.
"""


def archive_design_system(revision, workspace):
    archive = subprocess.run(
        ["git", "archive", revision, "design-system"], cwd=ROOT,
        check=True, capture_output=True
    ).stdout
    from io import BytesIO
    with tarfile.open(fileobj=BytesIO(archive)) as source:
        source.extractall(workspace, filter="data")


def install_study_skills(workspace, snapshot, agent):
    shutil.copytree(snapshot / "design-system", workspace / "design-system")
    native = workspace / (".claude" if agent == "claude" else ".agents")
    shutil.copytree(snapshot / "skills", native / "skills")
    # Native skill entrypoints refer to the guide from their installed paths.
    # In an isolated workspace both paths resolve to the same frozen files.
    (native / "design-system").symlink_to("../design-system", target_is_directory=True)


def command(agent, workspace, skills=False, session_id=None):
    if agent == "claude":
        return [
            "claude", *([] if skills else ["--safe-mode", "--no-session-persistence"]), "--print",
            "--setting-sources", "project", "--strict-mcp-config",
            *(["--session-id", session_id, "--settings", '{"autoMemoryEnabled":false,"disableAllHooks":true}'] if skills else []),
            "--permission-mode", "acceptEdits", "--tools", "Read,Write,Edit,Bash,Glob,Grep" + (",Skill" if skills else ""),
            "--allowedTools", "Read,Write,Edit,Glob,Grep,Bash(python3:*),Bash(python3.15:*)" + (",Skill" if skills else ""),
            "--effort", "medium", "--model", MODELS[agent], "--output-format", "stream-json", "--verbose",
        ]
    return [
        "codex", "-a", "never", "exec", "--ignore-user-config", *([] if skills else ["--ephemeral"]),
        "--skip-git-repo-check", "--sandbox", "workspace-write",
        "--disable", "hooks", "--disable", "plugins", "--disable", "multi_agent",
        "-m", MODELS[agent], "-c", 'model_reasoning_effort="medium"',
        "-c", "project_doc_max_bytes=0", "--json",
        "-o", str(workspace / "reply.md"), "-",
    ]


def run_one(brief, agent, condition, output, timeout, snapshot=None, family=None):
    run = output / brief["id"] / agent / condition
    run.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix="marble-design-study-") as temp:
        workspace = Path(temp)
        skills = condition == "skills"
        if skills:
            install_study_skills(workspace, snapshot, agent)
        else:
            archive_design_system(REVISIONS[condition], workspace)
        (workspace / "AGENTS.md").write_text(INSTRUCTIONS)
        (workspace / "brief.json.input").write_text(json.dumps(brief, indent=2))
        prompt = INSTRUCTIONS
        if family:
            prompt += (f"\nThe shared reproducible visual-family draw for this product is {family}. "
                       "Use it as the dominant screen treatment unless it conflicts with a supplied constraint. "
                       "Document any evidence-based rejection. Reason about the primary working surface and the "
                       "whole-screen composition before arranging components. Record the composition and family in design-notes.md.\n")
        prompt += "\nPRODUCT BRIEF\n" + json.dumps(brief, indent=2)
        (run / "prompt.txt").write_text(prompt)
        session_id = str(uuid.uuid4()) if agent == "claude" and skills else None
        started = time.monotonic()
        status, exit_code = "completed", None
        try:
            with (run / "native-output.jsonl").open("wb") as stdout, (run / "stderr.log").open("wb") as stderr:
                invocation = subprocess.run(command(agent, workspace, skills, session_id), cwd=workspace, input=prompt.encode(),
                    stdout=stdout, stderr=stderr, timeout=timeout, check=False)
                exit_code = invocation.returncode
                if exit_code:
                    status = "failed"
        except subprocess.TimeoutExpired:
            status = "timeout"
        if skills:
            # Retain native evidence locally even when a terminated CLI never
            # flushed its stream. No prompts or tool outputs enter shared metrics.
            if agent == "claude":
                config = Path.home() / ".claude" / "projects"
                transcripts = list(config.glob(f"*/{session_id}.jsonl"))
            else:
                session = None
                with (run / "native-output.jsonl").open() as stream:
                    for line in stream:
                        try:
                            event = json.loads(line)
                            if event.get("type") == "thread.started":
                                session = event.get("thread_id")
                                break
                        except ValueError:
                            continue
                config = Path.home() / ".codex" / "sessions"
                transcripts = list(config.glob(f"*/*/*/*{session}.jsonl")) if session else []
            if transcripts:
                shutil.copy2(transcripts[0], run / "native-transcript.jsonl")
        for artifact in workspace.iterdir():
            if artifact.is_file() and artifact.name not in {"AGENTS.md", "brief.json.input"}:
                if artifact.suffix in {".html", ".md", ".json", ".css", ".js"}:
                    shutil.copy2(artifact, run / artifact.name)
        result = {"brief": brief["id"], "agent": agent, "condition": condition,
                  "requested_model": MODELS[agent], "effort": "medium",
                  "revision": "frozen working snapshot" if skills else REVISIONS[condition], "status": status, "exit_code": exit_code,
                  "skills_enabled": skills, "visual_family_draw": family,
                  "seconds": round(time.monotonic() - started, 1),
                  "prototype": (run / "index.html").exists(),
                  "notes": (run / "design-notes.md").exists(),
                  "files": sorted(p.name for p in run.iterdir())}
        (run / "result.json").write_text(json.dumps(result, indent=2))
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--brief", action="append", help="Restrict to a brief ID; repeat for multiple")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--skills", action="store_true", help="Run the four matched briefs with native project skills and current frozen guidance")
    parser.add_argument("--contrast", action="store_true", help="Use a reproducible, nonrepeating draw of large-area visual families for the skill study")
    args = parser.parse_args()
    if args.workers < 1 or args.timeout < 1:
        parser.error("Workers and timeout must be positive.")
    if args.contrast and not args.skills:
        parser.error("Contrast draws require the current skills snapshot.")
    briefs = json.loads(BRIEFS.read_text())
    if args.brief:
        briefs = [brief for brief in briefs if brief["id"] in args.brief]
        if {brief["id"] for brief in briefs} != set(args.brief):
            parser.error("Unknown brief ID.")
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    snapshot = None
    conditions = ["skills"] if args.skills else REVISIONS
    if args.skills:
        snapshot = output / "snapshot"
        if not snapshot.exists():
            shutil.copytree(ROOT / "design-system", snapshot / "design-system")
            for name in ("compact-metadata", "aligned-dropdowns"):
                shutil.copytree(ROOT / "skills" / name, snapshot / "skills" / name)
    families = {}
    if args.contrast:
        import importlib.util
        spec = importlib.util.spec_from_file_location("frozen_direction", snapshot / "design-system/direction.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        families = module.sample_families([brief["id"] for brief in briefs], "marble-contrast-2026-12-20",
                                         ("light-chromatic", "dark-chromatic", "split-contrast", "dark-neutral"))
        print(f"Visual family draw: {families}", flush=True)
    jobs = [(brief, agent, condition) for brief in briefs for agent in MODELS for condition in conditions]
    random.Random(717).shuffle(jobs)
    jobs = [job for job in jobs if not (output / job[0]["id"] / job[1] / job[2] / "result.json").exists()]
    print(f"Running {len(jobs)} isolated native sessions.", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = [executor.submit(run_one, *job, output, args.timeout, snapshot, families.get(job[0]["id"])) for job in jobs]
        for future in as_completed(futures):
            result = future.result()
            print(json.dumps(result), flush=True)
    results = [json.loads(path.read_text()) for path in sorted(output.glob("*/*/*/result.json"))]
    with tempfile.NamedTemporaryFile(mode="w", dir=output, delete=False, encoding="utf-8") as summary:
        json.dump({"recorded": datetime.now(timezone.utc).isoformat(), "revisions": REVISIONS,
                   "requested_models": MODELS, "results": results}, summary, indent=2)
    Path(summary.name).replace(output / "results.json")


if __name__ == "__main__":
    main()
