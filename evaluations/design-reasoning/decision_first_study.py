"""Matched native UI design study with a decision-first condition and bounded replay repairs."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import threading
import time

from convention_audit import load_conventions
from self_critique import invoke, write_json
from viewport_profiles import LEGACY_VIEWPORTS, load_viewport_profiles, profile_instruction

BRIEFS = Path(__file__).with_name("decision-first-briefs.json")
CONDITIONS = ("direct", "reasoning-first")
REFINED_CONDITIONS = ("reasoning-first", "convention-first")
AGENTS = ("claude", "codex")
BASE_PROMPT = """Build an attractive, functional, product-specific primary workspace as a single index.html with embedded CSS and JavaScript. Use only the supplied synthetic records; do not access external sites, personal memory, other repositories, install dependencies or delegate. Work at desktop 1280×900 and phone 390×844. Implement all three listed tasks and the exact browser hooks; they are instrumentation, not a prescribed layout. Use one native select with a trailing measurable chevron (marked data-chevron and in the select wrapper, the native select has data-control). Provide an icon-only accessible reset button [data-action=reset] with aria-label and explicit hover AND keyboard-focus tooltip, resetting only local fixture state. Mark the main working area data-region=workspace and its comparable-record inspection area data-region=inspector. The inspector should keep its size for ordinary comparable record changes. Keep labels concise and in Title Case; preserve actual data and necessary state. Use the concise shared convention registry below. Preserve all task behavior. Write index.html as soon as ready; verify briefly within the time budget. Do not build supporting files, except an optional design-notes.md or the requested decision record. No screenshot output or deployment needed.\n"""
TREATMENT = """Before editing index.html, write a concise decision-record.json with five entries: primary_work, information, depth, text, verification. Each has the product-specific decision and why, and a concrete expected check. Choose a main working region, co-visible context and deliberate disclosure; decide large-area light and depth hierarchy; differentiate text roles by purpose; decide measurable outcomes. Keep the whole record brief (about 200 words). Then implement in one coherent pass."""
REFINED = """Before editing index.html, write a concise decision-record.json with the same five entries: primary_work, information, depth, text, verification. Each names a product-specific decision, why, and a concrete check. Keep it about 200 words. In primary_work, budget the desktop viewport for the actual primary task, and reserve workspace and inspector dimensions across short/long, empty/populated and locked/comparable states; specify the phone reflow. In information, identify the controls and evidence needed together for each frequent decision, verify they are co-visible without scrolling at desktop width, eliminate duplicated values and summaries without a genuine decision purpose, and prefer anchored popovers or modal dialogs for hidden components. Reserve workspace for detail that needs to stay visible alongside the primary work. Justify in-flow expansion by its benefit to the primary task. Choose action-specific icons and verify that temporary disclosure preserves the primary workspace, evidence and scroll position. In depth, choose an overall material hierarchy derived from the product. In text, assign identity, units, state, action and metadata roles once; identify redundant phrases to delete, and keep necessary units visible in comparison values. In verification, plan specific representative state transitions, bounds checks within 1px, and a brief rendered whole-screen scan for duplicate copy, typography, and task co-visibility. Implement the decisions in one coherent pass, then check the actual screen and fix concrete discrepancies within the budget."""
CONTROL = "Implement directly using the same brief, conventions and constraints. You may reason as usual; a pre-implementation record is not required."


PROTOCOLS = {"direct": CONTROL, "reasoning-first": TREATMENT, "convention-first": REFINED}
LEGACY_PROTOCOLS = {**PROTOCOLS, "convention-first": REFINED.replace(
    "and prefer anchored popovers or modal dialogs for hidden components. Reserve workspace for detail that needs to stay visible alongside the primary work. Justify in-flow expansion by its benefit to the primary task. Choose action-specific icons and verify that temporary disclosure preserves the primary workspace, evidence and scroll position.",
    "and give substantial disclosures a clearly clickable full heading and proportionate trigger."
)}


def condition_prompt(brief, condition, conventions, viewports=None, protocols=None):
    protocols = PROTOCOLS if protocols is None else protocols
    return BASE_PROMPT + profile_instruction(viewports) + "\n" + protocols[condition] + "\nCONVENTIONS\n" + json.dumps(conventions, indent=2) + "\nPRODUCT BRIEF\n" + json.dumps(brief, indent=2)


def source_digest(path):
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except FileNotFoundError:
        return None


def run_native(brief, agent, condition, root, timeout, conventions, phase="initial", feedback=None, viewports=None, protocols=None):
    case = root / brief["id"] / agent / condition
    workspace = case / "source"
    workspace.mkdir(parents=True, exist_ok=True)
    execution = case / phase
    execution.mkdir(parents=True, exist_ok=True)
    result_path = execution / "result.json"
    if result_path.exists():
        return json.loads(result_path.read_text())
    prompt = condition_prompt(brief, condition, conventions, viewports, protocols)
    if phase != "initial":
        if condition in REFINED_CONDITIONS and (workspace / "decision-record.json").exists():
            record = (workspace / "decision-record.json").read_text()
            prompt = BASE_PROMPT + profile_instruction(viewports) + "Reuse this existing decision record; do not recreate it.\n" + record + "\nCONVENTIONS\n" + json.dumps(conventions, indent=2) + "\nPRODUCT BRIEF\n" + json.dumps(brief, indent=2)
        prompt = ("Repair the existing prototype in index.html. Keep working UI and constraints. "
                  "Use the existing decision record if present; do not repeat a full design discovery. "
                  "Fix the concrete failures reported below in one focused pass. If no file exists, build it.\n"
                  + prompt + "\nBROWSER FEEDBACK\n" + json.dumps(feedback, indent=2))
    (execution / "prompt.txt").write_text(prompt)
    observed = []
    before = source_digest(workspace / "index.html")
    start = time.monotonic()
    stop = threading.Event()

    def watch():
        previous = {name: source_digest(workspace / name) for name in ("index.html", "decision-record.json")}
        while not stop.is_set():
            for name in previous:
                digest = source_digest(workspace / name)
                if digest != previous[name]:
                    if digest:
                        observed.append({"file": name, "seconds": round(time.monotonic() - start, 2)})
                    previous[name] = digest
            stop.wait(.25)

    watcher = threading.Thread(target=watch, daemon=True)
    watcher.start()
    try:
        result = invoke(agent, workspace, prompt, execution, timeout, skills=False)
    finally:
        stop.set()
        watcher.join()
    after = source_digest(workspace / "index.html")
    record = workspace / "decision-record.json"
    note = workspace / "design-notes.md"
    if after:
        (execution / "index.html").write_bytes((workspace / "index.html").read_bytes())
    for path in (record, note):
        if path.exists():
            (execution / path.name).write_bytes(path.read_bytes())
    first_code = next((entry["seconds"] for entry in observed if entry["file"] == "index.html"), None)
    first_record = next((entry["seconds"] for entry in observed if entry["file"] == "decision-record.json"), None)
    result.update(brief=brief["id"], condition=condition, phase=phase, prototype=after is not None,
                  changed=before != after, observations=observed, first_code_seconds=first_code,
                  decision_before_code=first_record is not None and first_code is not None and first_record <= first_code)
    write_json(result_path, result)
    print(json.dumps({key: result.get(key) for key in ("brief", "agent", "condition", "phase", "status", "seconds", "prototype", "changed", "first_code_seconds", "decision_before_code")}), flush=True)
    return result


def session_limit_evidence(execution):
    """Recognize a provider availability refusal before an implementation began."""
    path = execution / "native-output.jsonl"
    if not path.exists():
        return False
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") == "result" and "you've hit your session limit" in str(event.get("result", "")).casefold():
                return True
    return False


def archive_session_limit_attempt(case):
    initial = case / "initial"
    result_path = initial / "result.json"
    if not result_path.exists():
        return False
    result = json.loads(result_path.read_text())
    if result["status"] != "failed" or result["prototype"] or not session_limit_evidence(initial):
        return False
    archive = case / ("initial-unavailable-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    initial.rename(archive)
    if (case / "source").exists():
        (case / "source").rename(archive / "source")
    return True


def jobs_for(briefs, conditions=CONDITIONS):
    jobs = [(brief, agent, condition) for brief in briefs for agent in AGENTS for condition in conditions]
    random.Random(12021).shuffle(jobs)
    return jobs


def read_config(root):
    return json.loads((root / "study.json").read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--phase", choices=("initial", "repair", "review", "summarize", "panes", "all"), default="all")
    parser.add_argument("--initial-timeout", type=int, default=240)
    parser.add_argument("--repair-timeout", type=int, default=150)
    parser.add_argument("--review-timeout", type=int, default=180)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--browser-executable")
    parser.add_argument("--comparison", choices=("direct", "refined"), default="direct")
    parser.add_argument("--viewports", choices=("default", "legacy"), default="default",
                        help="New studies use the default Marble responsive matrix; legacy preserves the two historical widths.")
    parser.add_argument("--retry-session-limit", action="store_true",
                        help="After the provider resets, retry only failed initial attempts with an explicit session-limit response; archive their evidence.")
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    config_path = args.out / "study.json"
    if not config_path.exists():
        write_json(config_path, {"created": datetime.now(timezone.utc).isoformat(), "briefs": json.loads(BRIEFS.read_text()), "conventions": load_conventions(), "initial_timeout": args.initial_timeout, "repair_timeout": args.repair_timeout, "review_timeout": args.review_timeout, "initial_workers": args.workers,
                                 "conditions": REFINED_CONDITIONS if args.comparison == "refined" else CONDITIONS,
                                 "viewports": load_viewport_profiles() if args.viewports == "default" else LEGACY_VIEWPORTS,
                                 "protocols": PROTOCOLS,
                                 "extended_checks": args.comparison == "refined" or args.viewports == "default"})
    config = read_config(args.out)
    jobs = jobs_for(config["briefs"], config.get("conditions", CONDITIONS))
    args.extended_checks = config.get("extended_checks", False)
    args.viewports = config.get("viewports", LEGACY_VIEWPORTS)
    if args.phase == "panes":
        from decision_first_review import replay_embedded_panes
        replay_embedded_panes(args, jobs)
        return
    if args.phase in ("initial", "all"):
        if args.retry_session_limit:
            for brief, agent, condition in jobs:
                if archive_session_limit_attempt(args.out / brief["id"] / agent / condition):
                    print(f"Archived unavailable attempt for {brief['id']}/{agent}/{condition}", flush=True)
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = [executor.submit(run_native, brief, agent, condition, args.out, config["initial_timeout"], config["conventions"], viewports=args.viewports, protocols=config.get("protocols", LEGACY_PROTOCOLS)) for brief, agent, condition in jobs]
            for future in as_completed(futures):
                future.result()
    if args.phase != "initial":
        from decision_first_review import finish_study
        finish_study(args, config, jobs)


if __name__ == "__main__":
    main()
