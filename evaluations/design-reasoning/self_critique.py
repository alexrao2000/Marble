"""Replay a designer's own frozen UI, then assess its autonomous revision."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import time
import uuid
from urllib.parse import unquote, urlparse

from run import BRIEFS, MODELS, ROOT, command, install_study_skills
from convention_audit import audit_instructions, load_conventions, audit_errors
from viewport_profiles import load_viewport_profiles

REVISION_PROMPT = """Review the supplied existing interactive UI as its designer. You have
the original brief, implementation, and a screenshot of its actual populated state.
No user or reviewer feedback is supplied. Follow the frozen design-system guidance.
Inspect the image and implementation, critically identify important shortcomings
yourself, and record them in critique.json BEFORE editing the interface. Use a JSON
object with issues (each an object with observation, impact, and proposed_change),
considered_concepts, and chosen_concept. Be candid even if the UI appears adequate.
If there is a meaningful issue, implement a stronger candidate in the supplied HTML
file. Preserve the actual task behavior, data, constraints, existing IDs and data
hooks used for interaction. Do not add canned explanations to the UI. Keep all
work in this workspace. Do not access the internet, personal memory, other
repositories, or install dependencies. Do not delegate. The UI will be rendered
and its workflows replayed independently after the session. The supplied screenshots
are the browser captures of the existing running fixture. Use those as render
evidence, write the critique promptly, and focus the available time on the highest
impact changes. The independent replay supplies runtime verification, so do not
construct a substitute render or mock application in this isolated workspace.
After the implementation,
write convention-audit.json with an explicit disposition and evidence for each
convention in design-system/conventions.json. Audit the complete declared
scope, including each named workspace and inherited controls you did not edit.
"""

ALPHA_BRIEF = {
    "id": "harness-workbench",
    "name": "Evaluation workbench",
    "brief": "A developer selects agent steps to bypass, runs fresh paired ablations with a trusted local replay adapter, compares quality and efficiency with the full harness, and inspects exact case evidence for a component. The screenshot shows a completed scripted evaluation. The application is an existing server-backed workbench.",
    "constraints": [
        "Preserve the existing application and all other views. Do not change backend API contracts, authentication placeholders, fixture values, or safety confirmations.",
        "Use red as the central brand color. Keep the circuit derived from the actual ordered recipe and preserve accessible native controls.",
        "Only edit the supplied workbench.html and record critique.json and convention-audit.json. Retain existing IDs and data hooks for the independent browser test.",
    ],
    "tasks": [
        "Choose bypassable components and keep the non-bypassable component disabled.",
        "Configure and run the built-in scripted ablation, compare the baseline and candidates, and select a component to inspect paired cases.",
        "Switch views and return to the saved experiment; navigate the circuit and evidence at phone width without page overflow.",
    ],
}


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def native_metadata(agent, stream):
    models = set()
    usage = {}
    cost = None
    thread_id = None
    if stream.exists():
        for line in stream.open(encoding="utf-8"):
            try:
                event = json.loads(line)
            except ValueError:
                continue
            for model in (event.get("model"), event.get("message", {}).get("model") if isinstance(event.get("message"), dict) else None):
                if isinstance(model, str):
                    models.add(model)
            if event.get("type") == "thread.started":
                thread_id = event.get("thread_id")
            if event.get("type") in ("result", "turn.completed"):
                reported = event.get("usage")
                if isinstance(reported, dict):
                    usage = {key: value for key, value in reported.items() if type(value) in (int, float)}
                if type(event.get("total_cost_usd")) in (int, float):
                    cost = event["total_cost_usd"]
    if agent == "codex" and isinstance(thread_id, str):
        for transcript in (Path.home() / ".codex" / "sessions").glob(f"*/*/*/*{thread_id}.jsonl"):
            for line in transcript.open(encoding="utf-8"):
                if '"turn_context"' not in line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get("type") == "turn_context":
                    model = event.get("payload", {}).get("model")
                    if isinstance(model, str):
                        models.add(model)
    return {"observed_models": sorted(models), "reported_usage": usage, "reported_cost_usd": cost}


def invoke(agent, workspace, prompt, output, timeout, images=(), skills=True, structured_schema=None, read_only=False, effort=None, executable=None, native_images=False):
    session = str(uuid.uuid4()) if agent == "claude" and skills else None
    cmd = command(agent, workspace, skills=skills, session_id=session)
    if executable is not None:
        cmd[0] = str(executable)
    if effort is not None:
        if agent == "claude":
            cmd[cmd.index("--effort") + 1] = effort
        else:
            cmd[cmd.index('model_reasoning_effort="medium"')] = f'model_reasoning_effort="{effort}"'
    input_data = prompt.encode()
    if agent == "claude" and (structured_schema is not None or native_images):
        if structured_schema is not None:
            cmd.extend(["--json-schema", json.dumps(structured_schema)])
        cmd.extend(["--input-format", "stream-json"])
        if read_only:
            available = "Read,Skill" if skills else "Read"
            cmd[cmd.index("--tools") + 1] = available
            cmd[cmd.index("--allowedTools") + 1] = available
        content = [{"type": "text", "text": prompt}]
        for path in images:
            media_type = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
            content.append({"type": "image", "source": {"type": "base64", "media_type": media_type,
                                                           "data": base64.b64encode(path.read_bytes()).decode()}})
        input_data = (json.dumps({"type": "user", "message": {"role": "user", "content": content},
                                  "parent_tool_use_id": None, "session_id": session or ""}) + "\n").encode()
    elif agent == "codex" and structured_schema is not None:
        schema_path = workspace / "response-schema.json"
        write_json(schema_path, structured_schema)
        cmd[-3:-3] = ["--output-schema", str(schema_path)]
    if agent == "codex":
        for path in reversed(images):
            cmd[-3:-3] = ["--image", str(path)]
    started = time.monotonic()
    status, exit_code = "completed", None
    try:
        with (output / "native-output.jsonl").open("wb") as stdout, (output / "stderr.log").open("wb") as stderr:
            result = subprocess.run(cmd, cwd=workspace, input=input_data, stdout=stdout,
                                    stderr=stderr, timeout=timeout, check=False)
            exit_code = result.returncode
            if exit_code:
                status = "failed"
    except subprocess.TimeoutExpired:
        status = "timeout"
    stream = output / "native-output.jsonl"
    if skills:
        if agent == "claude":
            transcripts = (Path.home() / ".claude/projects").glob(f"*/{session}.jsonl")
        else:
            thread = None
            for line in stream.open(encoding="utf-8"):
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get("type") == "thread.started":
                    thread = event.get("thread_id")
                    break
            transcripts = (Path.home() / ".codex/sessions").glob(f"*/*/*/*{thread}.jsonl") if thread else ()
        trace = next(iter(transcripts), None)
        if trace:
            shutil.copy2(trace, output / "native-transcript.jsonl")
    return {"agent": agent, "requested_model": MODELS[agent], "status": status,
            "exit_code": exit_code, "seconds": round(time.monotonic() - started, 1),
            **native_metadata(agent, stream)}


def local_request(route, directory):
    url = urlparse(route.request.url)
    if url.scheme in ("data", "about") or (url.scheme == "file" and
            Path(unquote(url.path)).resolve().is_relative_to(directory.resolve())):
        route.continue_()
    else:
        route.abort()


def render_prototype(source, output, browser_executable=None):
    """Capture representative desktop, docked-pane and phone evidence without external requests."""
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
    output.mkdir(exist_ok=True, parents=True)
    output_metrics = {}
    with sync_playwright() as p:
        launch = {"headless": True, "args": ["--no-sandbox"]}
        if browser_executable:
            launch["executable_path"] = browser_executable
        else:
            launch["channel"] = "chrome"
        browser = p.chromium.launch(**launch)
        for profile in load_viewport_profiles():
            label = profile["id"]
            page = browser.new_page(viewport={"width": profile["width"], "height": profile["height"]}, reduced_motion="reduce", device_scale_factor=1)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/*", lambda route: local_request(route, source.parent))
            page.goto(source.resolve().as_uri(), wait_until="load")
            page.screenshot(path=str(output / f"{label}.png"), animations="disabled")
            metrics = page.evaluate("""() => ({
                width:innerWidth,height:innerHeight,overflow:Math.max(0,document.documentElement.scrollWidth-innerWidth),
                pageHeight:document.documentElement.scrollHeight,
                chevrons:[...document.querySelectorAll('.ds-select')].filter(el=>el.getClientRects().length&&el.querySelector('select')&&el.querySelector('.ds-chevron')).map(el=>{
                    const a=el.querySelector('select').getBoundingClientRect(),b=el.querySelector('.ds-chevron').getBoundingClientRect();
                    return {delta:Math.abs(a.top+a.height/2-b.top-b.height/2),inset:a.right-b.right};
                }),
                unlabeledControls:[...document.querySelectorAll('button,input,select,textarea')].filter(el=>el.getClientRects().length&&
                  !el.textContent.trim()&&!el.getAttribute('aria-label')&&!el.getAttribute('aria-labelledby')&&
                  !el.labels?.length&&!el.title&&!el.placeholder).length
            })""")
            icon_checks = []
            for control in page.locator("button.ds-icon-button:visible:enabled").all():
                label_text = control.get_attribute("aria-label")
                tooltip = control.locator(".ds-tooltip, [role=tooltip]").first
                hover_visible = focus_visible = False
                if tooltip.count():
                    try:
                        control.hover(timeout=1500)
                        tooltip.wait_for(state="visible", timeout=1500)
                        hover_visible = tooltip.evaluate("""el=>new Promise(resolve=>requestAnimationFrame(()=>
                            requestAnimationFrame(()=>resolve(parseFloat(getComputedStyle(el).opacity)>0))))""")
                        page.mouse.move(0, 0)
                        control.focus()
                        tooltip.wait_for(state="visible", timeout=1500)
                        focus_visible = tooltip.evaluate("""el=>new Promise(resolve=>requestAnimationFrame(()=>
                            requestAnimationFrame(()=>resolve(parseFloat(getComputedStyle(el).opacity)>0))))""")
                    except PlaywrightTimeout:
                        pass
                    finally:
                        control.evaluate("el=>el.blur()")
                icon_checks.append({"label": label_text, "named": bool(label_text), "hover": hover_visible, "focus": focus_visible})
            metrics["iconTooltips"] = icon_checks
            output_metrics[label] = {**metrics, "errors": errors}
            page.close()
        browser.close()
    write_json(output / "browser.json", output_metrics)
    return output_metrics


def revise(job, snapshot, output, timeout, browser_executable=None):
    brief, agent, source, screenshot = job
    run = output / brief["id"] / agent
    if (run / "revision.json").exists():
        return json.loads((run / "revision.json").read_text())
    run.mkdir(parents=True, exist_ok=True)
    before = run / "before"
    before.mkdir(exist_ok=True)
    baseline = before / source.name
    shutil.copy2(source, baseline)
    if screenshot:
        shutil.copy2(screenshot, before / ("desktop" + screenshot.suffix.lower()))
        for picture in sorted((screenshot.parent / "workspaces").glob("*.png")):
            shutil.copy2(picture, before / picture.name)
    else:
        render_prototype(baseline, before, browser_executable)
    with tempfile.TemporaryDirectory(prefix="marble-self-critique-") as folder:
        workspace = Path(folder)
        install_study_skills(workspace, snapshot, agent)
        shutil.copy2(baseline, workspace / source.name)
        images = []
        for picture in sorted(before.glob("*.png")) + sorted(before.glob("*.jpg")):
            local = workspace / ("before-" + picture.name)
            shutil.copy2(picture, local)
            images.append(local)
        (workspace / "brief.json").write_text(json.dumps(brief, indent=2))
        conventions = load_conventions(snapshot)
        guidance = REVISION_PROMPT
        if (snapshot / "skills/marble-ui/SKILL.md").is_file():
            guidance += "Use the marble-ui skill and its applicable specialist skills for this existing interface.\n"
        if (snapshot / "memory/MEMORY.md").is_file():
            shutil.copytree(snapshot / "memory", workspace / "memory")
            guidance = guidance.replace("personal memory, other", "unsupplied personal memory, other")
            guidance += "Read the supplied memory/MEMORY.md and applicable indexed UI memories.\n"
        prompt = guidance + "\n" + audit_instructions(conventions, brief.get("review_surfaces", ())) + "\nHTML file: " + source.name + "\nRead the supplied screenshots: " + ", ".join(p.name for p in images) + "\nPRODUCT BRIEF\n" + json.dumps(brief, indent=2)
        (workspace / "AGENTS.md").write_text(guidance)
        (run / "revision-prompt.txt").write_text(prompt)
        result = invoke(agent, workspace, prompt, run, timeout, images)
        after = run / "after"
        after.mkdir(exist_ok=True)
        shutil.copy2(workspace / source.name, after / source.name)
        for name in ("critique.json", "convention-audit.json", "reply.md", "design-notes.md"):
            if (workspace / name).exists():
                shutil.copy2(workspace / name, run / name)
    critique = run / "critique.json"
    try:
        assessment = json.loads(critique.read_text())
        issues = assessment["issues"]
        valid = isinstance(issues, list) and bool(issues) and all(
            isinstance(issue, dict) and all(isinstance(issue.get(key), str) and issue[key].strip()
            for key in ("observation", "impact", "proposed_change")) for issue in issues)
    except (OSError, ValueError, KeyError, TypeError):
        valid = False
    try:
        audit = json.loads((run / "convention-audit.json").read_text())
    except (OSError, ValueError):
        audit = None
    result.update(convention_audit=audit, audit_errors=audit_errors(audit, load_conventions(snapshot)),
                  brief=brief["id"], source=source.name, baseline_hash=digest(baseline),
                  candidate_hash=digest(after / source.name), critique=critique.exists(),
                  critique_valid=valid, critique_before_edit=critique.exists() and
                  critique.stat().st_mtime_ns < (after / source.name).stat().st_mtime_ns,
                  changed=digest(baseline) != digest(after / source.name))
    write_json(run / "revision.json", result)
    return result


def eligible_jobs(study, filters=None, agent=None):
    briefs = {case["id"]: case for case in json.loads((study / "study.json").read_text())["cases"]}
    jobs = []
    for entry in json.loads((study / "review-results.json").read_text()):
        if not entry["accepted"] or (filters and entry["brief"] not in filters) or (agent and entry["agent"] != agent):
            continue
        run = study / entry["brief"] / entry["agent"]
        source = study / "selected" / entry["brief"] / entry["agent"] / entry["revision"]["source"]
        screenshot = run / "render-after" / "desktop.png" if entry["brief"] == "harness-workbench" else None
        jobs.append((briefs[entry["brief"]], entry["agent"], source, screenshot))
    return jobs


def run_round(jobs, output, snapshot, args):
    output.mkdir(exist_ok=True, parents=True)
    cases = {brief["id"]: brief for brief, _, _, _ in jobs}
    write_json(output / "study.json", {"created": datetime.now(timezone.utc).isoformat(),
        "models": MODELS, "cases": list(cases.values())})
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for future in as_completed([pool.submit(revise, job, snapshot, output, args.timeout,
                                                 args.browser_executable) for job in jobs]):
            print(json.dumps(future.result()), flush=True)
    results = [json.loads(path.read_text()) for path in sorted(output.glob("*/*/revision.json"))]
    write_json(output / "revisions.json", results)
    if args.review:
        from critique_review import review_study
        review_args = argparse.Namespace(**vars(args))
        review_args.study = output
        review_args.timeout = args.judge_timeout
        review_study(review_args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument("--source", type=Path, help="Frozen earlier native design study")
    sources.add_argument("--continue-study", type=Path, help="Reconsider only accepted candidates from a completed round")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--brief", action="append")
    parser.add_argument("--agent", choices=("claude", "codex"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=360)
    parser.add_argument("--judge-timeout", type=int, default=180)
    parser.add_argument("--alpha-template", type=Path)
    parser.add_argument("--alpha-screenshot", type=Path)
    parser.add_argument("--alpha-url", default="http://127.0.0.1:8781/")
    parser.add_argument("--alpha-test", type=Path)
    parser.add_argument("--alpha-workbench-test", type=Path, help="Also exercise and audit the populated secondary workbench views")
    parser.add_argument("--browser-executable")
    parser.add_argument("--review", action="store_true", help="Replay candidate workflows and run blind cross-model comparison")
    parser.add_argument("--rounds", type=int, choices=(1, 2, 3), default=1,
                        help="Continue only accepted candidates, up to three bounded rounds")
    args = parser.parse_args()
    if args.alpha_screenshot and not args.alpha_template:
        parser.error("A workbench screenshot needs its corresponding template.")
    if args.alpha_template and not (args.alpha_screenshot or args.alpha_test):
        parser.error("Supply the frozen workbench screenshot or its browser replay script.")
    if args.rounds > 1 and not args.review:
        parser.error("Multiple rounds require the independent review and browser gate.")
    output = args.out.resolve()
    output.mkdir(exist_ok=True, parents=True)
    if args.alpha_template and not args.alpha_screenshot:
        from critique_review import alpha_replay
        capture = output / "external-baseline"
        result = alpha_replay(args.alpha_template, capture, args)
        if not result["passed"] or not (capture / "desktop.png").exists():
            parser.error("The external baseline did not pass its browser replay.")
        args.alpha_screenshot = capture / "desktop.png"
    snapshot = output / "snapshot"
    if not snapshot.exists():
        if args.continue_study:
            shutil.copytree(args.continue_study / "snapshot", snapshot)
        else:
            shutil.copytree(ROOT / "design-system", snapshot / "design-system")
            for name in ("marble-ui", "compact-metadata", "aligned-dropdowns"):
                shutil.copytree(ROOT / "skills" / name, snapshot / "skills" / name)
    if not (snapshot / "design-system/conventions.json").exists():
        shutil.copy2(ROOT / "design-system/conventions.json", snapshot / "design-system/conventions.json")
    if args.continue_study:
        jobs = eligible_jobs(args.continue_study, args.brief, args.agent)
    else:
        briefs = json.loads(BRIEFS.read_text())
        jobs = [(brief, agent, args.source / brief["id"] / agent / "skills/index.html", None)
                for brief in briefs for agent in MODELS if not args.brief or brief["id"] in args.brief]
        if args.alpha_template:
            jobs.extend((ALPHA_BRIEF, agent, args.alpha_template, args.alpha_screenshot) for agent in MODELS)
        jobs = [job for job in jobs if not args.agent or job[1] == args.agent]
    if args.alpha_workbench_test:
        expanded = []
        for brief, agent, source, screenshot in jobs:
            if brief["id"] == "harness-workbench":
                brief = dict(brief, review_surfaces=["Harness", "Data", "Methodologies", "Runs", "Improve Tests"])
                brief["constraints"] = [
                    "Preserve all five workspaces, authentic fixture values, backend API contracts, authentication placeholders and safety confirmations.",
                    *brief["constraints"][1:],
                ]
                brief["tasks"] = [*brief["tasks"], "Inspect populated snapshot evidence, edit and run a methodology, compare saved runs, and evaluate a frozen improvement candidate."]
            expanded.append((brief, agent, source, screenshot))
        jobs = expanded
    if args.review and any(job[0]["id"] == "harness-workbench" for job in jobs) and not args.alpha_test:
        parser.error("The harness workbench review requires its browser replay script and fixture URL.")
    for _, _, source, picture in jobs:
        if not source.is_file() or (picture and not picture.is_file()):
            parser.error(f"Missing frozen baseline: {source}")
    random.Random(93).shuffle(jobs)
    current = output
    for number in range(1, args.rounds + 1):
        if not jobs:
            print("No accepted candidates to reconsider.", flush=True)
            break
        run_round(jobs, current, snapshot, args)
        if number < args.rounds:
            jobs = eligible_jobs(current)
            current = output / f"round-{number + 1}"
            # A continuation can itself be resumed with the same frozen guidance.
            if jobs and not (current / "snapshot").exists():
                shutil.copytree(snapshot, current / "snapshot")


if __name__ == "__main__":
    main()
