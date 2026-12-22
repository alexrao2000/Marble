"""Run a bounded rendered critique, then implement it in a separate native session."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from critique_review import alpha_replay
from self_critique import ALPHA_BRIEF, invoke, write_json
from convention_audit import load_conventions, audit_instructions, audit_errors
from existing_ui_study import memory_read
from motion_replay import alpha_evidence_motion, alpha_tab_motion
from run import MODELS, ROOT
from skill_study import skill_activations, claude_events, codex_events

SKILLS = ("marble-ui", "compact-metadata", "aligned-dropdowns")
SHARED = """Work only in the supplied isolated workspace. Use the marble-ui skill and its applicable specialist skills. Read the supplied design-system guidance and relevant indexed UI feedback. Preserve the product's identity, user work and functional constraints. The captures come from the actual running fixture. Independent browser replay is performed outside this session. Do not create a substitute renderer, access other projects or install dependencies."""
CRITIQUE = """Independently review the existing primary workbench shown in the supplied captures. Identify at most three consequential shortcomings based on the actual rendered workflow and the convention guidance. No violation has been supplied. Write critique.json with an issues array whose entries contain observation, impact and proposed_change. If no convincing improvement exists, leave the issues array empty and explain why. This session is for the critique checkpoint; the implementation is supplied in a separate session."""
IMPLEMENT = """Implement a bounded, coherent improvement from the supplied autonomous critique. Prioritize the highest-impact issue and closely related changes that can be completed in the session. Preserve the existing application, all other workspaces, IDs, API contracts, and data hooks. Edit workbench.html only and write convention-audit.json for the primary workbench. Account for each convention with concrete evidence or an honest unverified/exception disposition. The independent browser replay will verify the implementation, including the other workspaces."""
ROUTE_FIRST = """This workbench contains selects, measurements and interface labels. Begin by activating marble-ui, compact-metadata and aligned-dropdowns using the native skill tool when available or reading their installed entrypoints. Read the indexed UI feedback early. Inspect the supplied captures at their current resolution; use further image processing only if needed to resolve a concrete issue. Record the highest-impact finding promptly and prioritize it when selecting a bounded change."""


def populate(workspace, snapshot, agent):
    shutil.copytree(snapshot / "design-system", workspace / "design-system")
    shutil.copytree(snapshot / "skills", workspace / (".claude" if agent == "claude" else ".agents") / "skills")
    if (snapshot / "memory").exists():
        shutil.copytree(snapshot / "memory", workspace / "memory")


def activation_evidence(agent, directory, workspace, memory_name):
    trace = directory / "native-transcript.jsonl"
    rows = []
    if trace.exists():
        events = claude_events if agent == "claude" else codex_events
        rows = [{"skill": row["skill"], "method": row["method"], "model": row.get("model")}
                for row in skill_activations(list(events(trace))) if row["skill"] in SKILLS]
    return {"skills": rows if trace.exists() else None,
            "memory_read": memory_read(agent, directory / "native-output.jsonl", workspace, memory_name) if memory_name else None}


def motion_observations(baseline):
    """Supply measured behavior, leaving assessment and proposed changes to the reviewer."""
    paths = {"tab_switches": baseline / "replay.json", "evidence_selection": baseline / "evidence-motion.json"}
    observed = {}
    for kind, path in paths.items():
        if not path.is_file():
            continue
        value = json.loads(path.read_text())
        profiles = value.get("motion", {}).get("profiles", {}) if kind == "tab_switches" else value.get("profiles", {})
        observed[kind] = profiles
    return "\nBROWSER MOTION OBSERVATIONS\n" + json.dumps(observed, separators=(",", ":")) if observed else ""


def study_agent(agent, args, snapshot, baseline):
    run = args.out / agent
    run.mkdir(exist_ok=True)
    if (run / "result.json").exists():
        return json.loads((run / "result.json").read_text())
    memory_name = args.ui_memory.name if args.ui_memory else None
    cases = json.dumps(ALPHA_BRIEF, indent=2)
    critique_run = run / "critique"
    critique_run.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="marble-rendered-review-") as folder:
        workspace = Path(folder)
        populate(workspace, snapshot, agent)
        pictures = []
        for name in ("desktop.png", "Alpha-circuit-agent-pane.png", "phone.png"):
            target = workspace / name
            shutil.copy2(baseline / name, target)
            pictures.append(target)
        routing = "\n" + ROUTE_FIRST if args.route_first else ""
        prompt = SHARED + routing + "\n" + CRITIQUE + "\nRead the supplied images " + ", ".join(p.name for p in pictures) + "\nPRODUCT BRIEF\n" + cases + motion_observations(baseline)
        (critique_run / "prompt.txt").write_text(prompt)
        result = invoke(agent, workspace, prompt, critique_run, args.critique_timeout, pictures)
        result.update(activation_evidence(agent, critique_run, workspace, memory_name))
        try:
            critique = json.loads((workspace / "critique.json").read_text())
            issues = critique["issues"]
            valid = isinstance(issues, list) and len(issues) <= 3 and all(
                isinstance(issue, dict) and all(isinstance(issue.get(key), str) and issue[key].strip() for key in ("observation", "impact", "proposed_change")) for issue in issues)
        except (OSError, ValueError, KeyError, TypeError):
            valid, critique, issues = False, None, []
        result["valid_critique"] = valid
        write_json(critique_run / "result.json", result)
        if valid:
            write_json(run / "critique.json", critique)
    execution = {"agent": agent, "critique": result, "implementation": None}
    if not valid or not issues:
        write_json(run / "result.json", execution)
        return execution

    implementation = run / "implementation"
    implementation.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="marble-rendered-implementation-") as folder:
        workspace = Path(folder)
        populate(workspace, snapshot, agent)
        shutil.copy2(snapshot / "workbench.html", workspace / "workbench.html")
        shutil.copy2(run / "critique.json", workspace / "critique.json")
        conventions = load_conventions(snapshot)
        prompt = SHARED + routing + "\n" + IMPLEMENT + "\n" + audit_instructions(conventions) + "\nPRODUCT BRIEF\n" + cases
        (implementation / "prompt.txt").write_text(prompt)
        completed = invoke(agent, workspace, prompt, implementation, args.implementation_timeout)
        completed.update(activation_evidence(agent, implementation, workspace, memory_name))
        shutil.copy2(workspace / "workbench.html", run / "workbench.html")
        try:
            audit = json.loads((workspace / "convention-audit.json").read_text())
        except (OSError, ValueError):
            audit = None
        write_json(run / "convention-audit.json", audit)
        completed.update(changed=(run / "workbench.html").read_bytes() != (snapshot / "workbench.html").read_bytes(),
                         audit_errors=audit_errors(audit, conventions))
        write_json(implementation / "result.json", completed)
    execution["implementation"] = completed
    write_json(run / "result.json", execution)
    return execution


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--alpha-template", required=True, type=Path)
    parser.add_argument("--alpha-test", required=True, type=Path)
    parser.add_argument("--alpha-workbench-test", required=True, type=Path)
    parser.add_argument("--alpha-url", required=True)
    parser.add_argument("--browser-executable")
    parser.add_argument("--ui-memory", type=Path)
    parser.add_argument("--agent", choices=tuple(MODELS), action="append")
    parser.add_argument("--route-first", action="store_true", help="Diagnostic: explicitly activate the applicable specialist skills early and prioritize one critique issue")
    parser.add_argument("--critique-timeout", default=150, type=int)
    parser.add_argument("--implementation-timeout", default=300, type=int)
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    snapshot = args.out / "snapshot"
    if not snapshot.exists():
        shutil.copytree(ROOT / "design-system", snapshot / "design-system")
        for name in SKILLS:
            shutil.copytree(ROOT / "skills" / name, snapshot / "skills" / name)
        shutil.copy2(args.alpha_template, snapshot / "workbench.html")
        if args.ui_memory:
            (snapshot / "memory").mkdir()
            shutil.copy2(args.ui_memory, snapshot / "memory" / args.ui_memory.name)
            (snapshot / "memory/MEMORY.md").write_text(f"- [{args.ui_memory.name}]({args.ui_memory.name}) — UI design and verification preferences.\n")
    args.motion_checks = True
    agents = args.agent or list(MODELS)
    metadata_path = args.out / "study.json"
    if not metadata_path.exists():
        write_json(metadata_path, {"scope": "primary workbench", "models": {agent: MODELS[agent] for agent in agents},
                                   "route_first": args.route_first, "critique_timeout": args.critique_timeout,
                                   "implementation_timeout": args.implementation_timeout,
                                   "template_sha256": hashlib.sha256((snapshot / "workbench.html").read_bytes()).hexdigest()})
    baseline = args.out / "baseline"
    report_path = baseline / "replay.json"
    result = json.loads(report_path.read_text()) if report_path.exists() else alpha_replay(snapshot / "workbench.html", baseline, args)
    if not result["passed"]:
        raise SystemExit("Baseline functional replay failed; see baseline/replay.json.")
    evidence_path = baseline / "evidence-motion.json"
    if not evidence_path.exists():
        write_json(evidence_path, alpha_evidence_motion(snapshot / "workbench.html", args.alpha_url, args.browser_executable))
    with ThreadPoolExecutor(max_workers=len(agents)) as pool:
        results = list(pool.map(lambda agent: study_agent(agent, args, snapshot, baseline), agents))
    for result in results:
        if result["implementation"] and result["implementation"]["changed"]:
            run = args.out / result["agent"]
            browser = result.get("browser")
            if browser is None:
                browser = alpha_replay(run / "workbench.html", run / "browser", args)
            if "motion" not in browser:
                browser["motion"] = alpha_tab_motion(run / "workbench.html", args.alpha_url, args.browser_executable)
            if "evidence_motion" not in browser:
                browser["evidence_motion"] = alpha_evidence_motion(run / "workbench.html", args.alpha_url, args.browser_executable)
            result["browser"] = browser
        else:
            result["browser"] = None
        write_json(args.out / result["agent"] / "result.json", result)
    write_json(args.out / "results.json", results)
    for result in results:
        print(json.dumps({"agent": result["agent"], "critique": result["critique"]["status"],
                          "implementation": (result["implementation"] or {}).get("status"),
                          "browser_passed": (result["browser"] or {}).get("passed"),
                          "motion_passed": (result["browser"] or {}).get("motion", {}).get("passed")}))


if __name__ == "__main__":
    main()
