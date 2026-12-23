"""Compare structured native UI critiques on frozen, measured browser evidence."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import shutil
import tempfile

from convention_audit import audit_errors, load_conventions, STATUSES
from critique_review import alpha_replay
from motion_replay import alpha_tab_motion, alpha_evidence_motion
from self_critique import ALPHA_BRIEF, invoke, write_json
from staged_review import populate, activation_evidence
from run import MODELS

PICTURES = ("desktop.png", "Alpha-circuit-agent-pane.png", "phone.png")
ISOLATION = "This is a controlled replay. Work only in the supplied workspace; its frozen guide and memory index are authoritative. Do not sync repositories, access unsupplied personal state or open other projects."
SCHEMA = {"type": "object", "properties": {"issues": {"type": "array", "items": {
    "type": "object", "properties": {key: {"type": "string"} for key in ("observation", "impact", "proposed_change")},
    "required": ["observation", "impact", "proposed_change"], "additionalProperties": False}},
    "reason": {"type": "string"}}, "required": ["issues", "reason"], "additionalProperties": False}
PROMPT = """Review the existing primary workbench using the three attached captures (desktop, docked pane, and phone), the measured observations, and the frozen Marble guidance. Identify at most three consequential, evidence-grounded shortcomings independently. For each, explain the observation, user impact, and bounded improvement. Preserve functional and safety constraints, and account for tradeoffs. Return the structured critique as soon as the evidence supports it. Activate native marble-ui, compact-metadata and aligned-dropdowns skills early. From the workspace root, read design-system/README.md, memory/MEMORY.md and the applicable indexed entry or linked guidance. The attached captures and measured geometry and motion observations are the existing rendered evidence. This is the critique checkpoint. Implementation source is reserved for the next session, where relevant changes and real browser verification are performed. Use the structured output for the final critique; include an empty reason string if issues are found."""
IMPLEMENT = """Choose one consequential, bounded improvement from your completed critique and implement it in the original workbench.html. Preserve working interactions, functional constraints, existing IDs, API contracts, the other views, and established visual identity. Use the source landmarks to inspect the affected code and its dependencies. Invoke the relevant native UI skills early and read the indexed UI memory. Concentrate on completing one coherent improvement; the other critique findings remain available for later iterations. Return a concise structured audit for the supplied convention IDs with observed evidence or an honest unverified/exception disposition. The independent browser replay supplies runtime verification."""
QUALITY_AXES = ("grounding", "user_impact", "actionability", "tradeoffs", "coverage")


def evidence(baseline):
    report = json.loads((baseline / "replay.json").read_text())
    result = {key: report[key] for key in ("desktop", "phone", "pane_layouts", "chevrons", "layout_stability") if key in report}
    result["tab_motion"] = {profile: {mode: {name: value.get("animated") for name, value in views.items() if isinstance(value, dict)}
                                      for mode, views in modes.items()}
                            for profile, modes in report.get("motion", {}).get("profiles", {}).items()}
    selection = baseline / "evidence-motion.json"
    if selection.exists():
        result["evidence_selection_motion"] = json.loads(selection.read_text()).get("profiles", {})
    return result


def structured_response(agent, directory, workspace):
    if agent == "codex":
        try:
            return json.loads((workspace / "reply.md").read_text())
        except (OSError, ValueError):
            return None
    for line in (directory / "native-output.jsonl").read_text().splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "result" and isinstance(event.get("structured_output"), dict):
            return event["structured_output"]
    return None


def valid_critique(value):
    if not isinstance(value, dict) or not isinstance(value.get("issues"), list) or len(value["issues"]) > 3:
        return False
    return all(isinstance(issue, dict) and all(isinstance(issue.get(key), str) and issue[key].strip()
               for key in ("observation", "impact", "proposed_change")) for issue in value["issues"])


def source_landmarks(source):
    anchors = []
    for number, line in enumerate(source.read_text().splitlines(), 1):
        stripped = line.strip()
        function = re.match(r"(?:async\s+)?function\s+(\w+)\s*\(", stripped)
        if function:
            anchors.append(f"{number}: function {function.group(1)}")
        elif stripped.startswith("@media") or re.match(r"</?(?:style|script|header|nav|main)\b", stripped):
            anchors.append(f"{number}: {stripped.split('{', 1)[0][:100]}")
        else:
            section = re.search(r'<(?:section|aside)\b[^>]*\bid="([^"\n]+)"', stripped)
            if section:
                anchors.append(f"{number}: region #{section.group(1)}")
    return "\n".join(anchors)


def implementation_schema(conventions):
    disposition = {"type": "object", "properties": {"status": {"type": "string", "enum": sorted(STATUSES)},
                    "evidence": {"type": "string"}, "reason": {"type": "string"}},
                   "required": ["status", "evidence", "reason"], "additionalProperties": False}
    ids = [item["id"] for item in conventions]
    audit = {"type": "object", "properties": {ident: disposition for ident in ids}, "required": ids, "additionalProperties": False}
    return {"type": "object", "properties": {"selected_issue": {"type": "string"}, "summary": {"type": "string"}, "audit": audit},
            "required": ["selected_issue", "summary", "audit"], "additionalProperties": False}


def compare_critiques(agent, study, previous, candidate, destination, timeout, additional=None):
    """Blind cross-model comparison of the critiques rather than their implementations."""
    destination.mkdir(parents=True, exist_ok=True)
    if (destination / "result.json").exists():
        return json.loads((destination / "result.json").read_text())
    # Reverse the order between agent pairs to avoid a fixed position for the optimized review.
    pair = {"previous": json.loads(previous.read_text()), "candidate": json.loads(candidate.read_text())}
    labels = {"A": "previous", "B": "candidate"} if agent == "claude" else {"A": "candidate", "B": "previous"}
    if additional:
        name, path = additional
        pair[name] = json.loads(path.read_text())
        labels = {"A": "candidate", "B": name, "C": "previous"}
    rating = {"type": "object", "properties": {axis: {"type": "integer", "minimum": 0, "maximum": 4} for axis in QUALITY_AXES},
              "required": list(QUALITY_AXES), "additionalProperties": False}
    schema = {"type": "object", "properties": {**dict.fromkeys(labels, rating),
              "preference": {"type": "string", "enum": [*labels, "tie"]}, "reason": {"type": "string"}},
              "required": [*labels, "preference", "reason"], "additionalProperties": False}
    baseline = study / "baseline"
    judge = "codex" if agent == "claude" else "claude"
    with tempfile.TemporaryDirectory(prefix="marble-blind-critique-") as folder:
        workspace = Path(folder)
        pictures = []
        for name in PICTURES:
            target = workspace / name
            shutil.copy2(baseline / name, target)
            pictures.append(target)
        prompt = (ISOLATION + "\nIndependently assess the anonymized critiques of the same rendered workbench. Score each 0–4 on factual grounding, specific user impact, actionable improvements, awareness of tradeoffs and existing functionality, and coverage of important distinct issues. "
                  "Judge concrete observations against the supplied captures and measured behavior. Discount unsupported claims and proposals likely to harm the primary task. Consider omitted important issues and avoid rewarding verbosity. Write the structured ratings and comparative reason.\nPRODUCT BRIEF\n" +
                  json.dumps(ALPHA_BRIEF, separators=(",", ":")) + "\nFROZEN UI CONVENTIONS\n" + json.dumps(load_conventions(study / "snapshot"), separators=(",", ":")) +
                  "\nMEASURED OBSERVATIONS\n" + json.dumps(evidence(baseline), separators=(",", ":")) +
                  "\nANONYMIZED CRITIQUES\n" + json.dumps({key: pair[value] for key, value in labels.items()}, separators=(",", ":")))
        (destination / "prompt.txt").write_text(prompt)
        execution = invoke(judge, workspace, prompt, destination, timeout, pictures, skills=False, structured_schema=schema, read_only=True)
        review = structured_response(judge, destination, workspace)
        if isinstance(review, dict) and all(isinstance(review.get(label), dict) and all(type(review[label].get(axis)) is int and 0 <= review[label][axis] <= 4 for axis in QUALITY_AXES) for label in labels):
            execution["scores"] = {kind: review[label] for label, kind in labels.items()}
            execution["preference"] = labels.get(review.get("preference"), "tie")
            execution["reason"] = review.get("reason", "")
        write_json(destination / "result.json", execution)
        return execution


def run_critique(agent, study, output, timeout, effort=None):
    run = output / agent
    run.mkdir(exist_ok=True)
    if (run / "result.json").exists():
        return json.loads((run / "result.json").read_text())
    snapshot, baseline = study / "snapshot", study / "baseline"
    memory_files = [path for path in (snapshot / "memory").glob("*.md") if path.name != "MEMORY.md"]
    memory_name = memory_files[0].name if memory_files else None
    with tempfile.TemporaryDirectory(prefix="marble-efficient-review-") as folder:
        workspace = Path(folder)
        populate(workspace, snapshot, agent)
        pictures = []
        for name in PICTURES:
            target = workspace / name
            shutil.copy2(baseline / name, target)
            pictures.append(target)
        prompt = ISOLATION + "\n" + PROMPT + "\nPRODUCT BRIEF\n" + json.dumps(ALPHA_BRIEF, separators=(",", ":")) + "\nMEASURED OBSERVATIONS\n" + json.dumps(evidence(baseline), separators=(",", ":"))
        (run / "prompt.txt").write_text(prompt)
        result = invoke(agent, workspace, prompt, run, timeout, pictures, structured_schema=SCHEMA, read_only=True, effort=effort)
        result["requested_effort"] = effort or "medium"
        result.update(activation_evidence(agent, run, workspace, memory_name))
        critique = structured_response(agent, run, workspace)
        result["valid_critique"] = valid_critique(critique)
        if result["valid_critique"]:
            write_json(run / "critique.json", critique)
        write_json(run / "result.json", result)
        return result


def run_implementation(agent, study, output, timeout):
    run = output / agent
    destination = run / "implementation"
    destination.mkdir(exist_ok=True)
    if (destination / "result.json").exists():
        return json.loads((destination / "result.json").read_text())
    snapshot = study / "snapshot"
    conventions = load_conventions(snapshot)
    memory_files = [path for path in (snapshot / "memory").glob("*.md") if path.name != "MEMORY.md"]
    with tempfile.TemporaryDirectory(prefix="marble-efficient-implementation-") as folder:
        workspace = Path(folder)
        populate(workspace, snapshot, agent)
        source = workspace / "workbench.html"
        shutil.copy2(snapshot / "workbench.html", source)
        critique = json.loads((run / "critique.json").read_text())
        prompt = (ISOLATION + "\n" + IMPLEMENT + "\nPRODUCT BRIEF\n" + json.dumps(ALPHA_BRIEF, separators=(",", ":")) +
                  "\nYOUR CRITIQUE\n" + json.dumps(critique, separators=(",", ":")) +
                  "\nCONVENTIONS\n" + json.dumps(conventions, separators=(",", ":")) +
                  "\nSOURCE LANDMARKS (line numbers)\n" + source_landmarks(source))
        (destination / "prompt.txt").write_text(prompt)
        result = invoke(agent, workspace, prompt, destination, timeout, structured_schema=implementation_schema(conventions))
        result.update(activation_evidence(agent, destination, workspace, memory_files[0].name if memory_files else None))
        review = structured_response(agent, destination, workspace)
        if review is not None:
            write_json(destination / "audit.json", review)
        result["audit_errors"] = audit_errors(review.get("audit") if isinstance(review, dict) else None, conventions)
        result["changed"] = source.read_bytes() != (snapshot / "workbench.html").read_bytes()
        shutil.copy2(source, destination / "workbench.html")
        write_json(destination / "result.json", result)
    return result


def run_focused_evidence_edit(agent, study, critique_path, destination, timeout):
    """Replay the selected, already identified motion issue with exact source context."""
    destination.mkdir(parents=True, exist_ok=True)
    if (destination / "result.json").exists():
        return json.loads((destination / "result.json").read_text())
    snapshot = study / "snapshot"
    issues = json.loads(critique_path.read_text())["issues"]
    issue = next((item for item in issues if "motion" in item["observation"].lower() and "evidence" in item["observation"].lower()), None)
    if issue is None:
        raise ValueError("The completed critique did not identify an evidence-motion issue.")
    memory_files = [path for path in (snapshot / "memory").glob("*.md") if path.name != "MEMORY.md"]
    receipt = {"type": "object", "properties": {"change": {"type": "string"}, "expected_check": {"type": "string"}},
               "required": ["change", "expected_check"], "additionalProperties": False}
    with tempfile.TemporaryDirectory(prefix="marble-focused-motion-edit-") as folder:
        workspace = Path(folder)
        populate(workspace, snapshot, agent)
        source = workspace / "workbench.html"
        shutil.copy2(snapshot / "workbench.html", source)
        text = source.read_text()
        start = text.index("function showHarnessEvidence(row){")
        end = text.index("\ninitializeHelp();", start)
        styles = text.index("@media (prefers-reduced-motion:no-preference){")
        styles_end = text.index("\n</style>", styles)
        prompt = (ISOLATION + "\nImplement the following selected issue from your completed critique; make the smallest coherent change to the actual workbench.html. "
                  "Use the native marble-ui skill and the supplied indexed UI feedback. The relevant source excerpts are supplied below, with the complete file available for editing. "
                  "Preserve layout, data, native controls and the other workflows. Return only a short structured change receipt and expected independent browser check when the edit is complete. "
                  "The independent replay will inspect actual normal and reduced-motion behavior, geometry, and the complete workflows.\nSELECTED CRITIQUE\n" + json.dumps(issue, separators=(",", ":")) +
                  "\nMOTION STYLES\n" + text[styles:styles_end] + "\nEVIDENCE RENDERER\n" + text[start:end])
        (destination / "prompt.txt").write_text(prompt)
        result = invoke(agent, workspace, prompt, destination, timeout, structured_schema=receipt)
        result.update(activation_evidence(agent, destination, workspace, memory_files[0].name if memory_files else None))
        response = structured_response(agent, destination, workspace)
        result["receipt"] = response
        result["changed"] = source.read_bytes() != (snapshot / "workbench.html").read_bytes()
        shutil.copy2(source, destination / "workbench.html")
        write_json(destination / "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--agent", choices=tuple(MODELS), action="append")
    parser.add_argument("--timeout", default=150, type=int)
    parser.add_argument("--effort", choices=("low", "medium", "high"), help="Optional critique-effort ablation; implementation effort stays unchanged")
    parser.add_argument("--implement", action="store_true")
    parser.add_argument("--focus-evidence-motion", action="store_true", help="Replay the identified evidence-selection motion issue with a focused source excerpt and short change receipt")
    parser.add_argument("--implementation-timeout", type=int, default=180)
    parser.add_argument("--compare-previous", nargs=2, action="append", metavar=("AGENT", "CRITIQUE"), help="Blindly compare an earlier critique against this agent's result")
    parser.add_argument("--judge-timeout", type=int, default=150)
    parser.add_argument("--alpha-url")
    parser.add_argument("--alpha-test", type=Path)
    parser.add_argument("--alpha-workbench-test", type=Path)
    parser.add_argument("--browser-executable")
    args = parser.parse_args()
    if args.implement and not all((args.alpha_url, args.alpha_test, args.alpha_workbench_test)):
        parser.error("--implement requires the source-only fixture URL and both browser replay scripts")
    if args.focus_evidence_motion and not args.implement:
        parser.error("--focus-evidence-motion requires --implement")
    args.out.mkdir(parents=True, exist_ok=True)
    agents = args.agent or list(MODELS)
    with ThreadPoolExecutor(max_workers=len(agents)) as pool:
        results = list(pool.map(lambda agent: run_critique(agent, args.study.resolve(), args.out.resolve(), args.timeout, args.effort), agents))
    if args.implement:
        eligible = [result for result in results if result["valid_critique"] and json.loads((args.out / result["agent"] / "critique.json").read_text())["issues"]]
        def implement(item):
            if args.focus_evidence_motion:
                run = args.out / item["agent"]
                return run_focused_evidence_edit(item["agent"], args.study.resolve(), run / "critique.json", run / "focused-implementation", args.implementation_timeout)
            return run_implementation(item["agent"], args.study.resolve(), args.out.resolve(), args.implementation_timeout)
        with ThreadPoolExecutor(max_workers=max(1, len(eligible))) as pool:
            implementations = list(pool.map(implement, eligible))
        args.motion_checks = True
        for result, implementation in zip(eligible, implementations):
            result["implementation"] = implementation
            if implementation["changed"]:
                destination = args.out / result["agent"] / ("focused-implementation" if args.focus_evidence_motion else "implementation")
                replay = alpha_replay(destination / "workbench.html", destination / "browser", args)
                if "motion" not in replay:
                    replay["motion"] = alpha_tab_motion(destination / "workbench.html", args.alpha_url, args.browser_executable)
                replay["evidence_motion"] = alpha_evidence_motion(destination / "workbench.html", args.alpha_url, args.browser_executable)
                write_json(destination / "browser-result.json", replay)
                result["browser"] = {"passed": replay["passed"], "tab_motion": replay["motion"]["passed"],
                                     "evidence_motion": replay["evidence_motion"]["passed"], "failures": replay.get("failures", [])}
    if args.compare_previous:
        comparisons = {}
        for agent, prior in args.compare_previous:
            if agent not in agents or not (args.out / agent / "critique.json").exists():
                parser.error(f"No completed critique for {agent}")
            comparisons[agent] = compare_critiques(agent, args.study.resolve(), Path(prior), args.out / agent / "critique.json", args.out / "quality" / agent, args.judge_timeout)
        write_json(args.out / "quality-results.json", comparisons)
    write_json(args.out / "results.json", results)
    for result in results:
        print(json.dumps({key: result[key] for key in ("agent", "status", "seconds", "valid_critique", "skills", "memory_read")}))


if __name__ == "__main__":
    main()
