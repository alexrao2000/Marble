"""Replay and independently audit matching design-study prototypes."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import base64
import hashlib
import json
from pathlib import Path
import time

from convention_audit import audit_instructions, audit_errors
from self_critique import invoke, write_json
from viewport_profiles import LEGACY_VIEWPORTS, embedded_profiles


def collision_explained(feedback):
    """Accept natural stock- or occupancy-based rejection wording."""
    return any(word in feedback.casefold() for word in (
        "occupied", "collision", "overlap", "unavailable", "cannot", "can't", "can’t",
        "already", "blocked", "holds", "taken", "in use",
    ))


def replay_tasks(page, brief_id, expect):
    """Each check observes actual UI state after the prescribed interaction."""
    passed, failed = [], []

    def check(name, test):
        try:
            test()
            passed.append(name)
        except Exception as error:
            failed.append({"task": name, "error": str(error)[:450]})

    def select_parcel(identifier):
        page.locator(f'[data-parcel="{identifier}"]').click(timeout=2500)
        expect(page.locator(f'[data-parcel="{identifier}"]')).to_have_attribute("aria-pressed", "true", timeout=1800)

    def slot(name, occupant):
        expect(page.locator(f'[data-slot="{name}"]')).to_have_attribute("data-occupant", occupant, timeout=2000)

    def parcel_first():
        select_parcel("P1")
        page.locator('[data-slot="B1"]').click(timeout=2500)
        slot("B1", "P1")
        slot("B2", "P1")
        slot("A2", "FIXED")

    def parcel_collision():
        select_parcel("P2")
        page.locator('[data-slot="B2"]').click(timeout=2500)
        slot("B2", "P1")
        slot("B1", "P1")
        feedback = page.locator("#feedback").inner_text(timeout=2000).lower()
        assert collision_explained(feedback), feedback

    def parcel_finish():
        page.locator('[data-slot="C3"]').click(timeout=2500)
        slot("C3", "P2")
        slot("B1", "P1")
        slot("B2", "P1")

    def select_proof(identifier):
        page.locator(f'[data-proof="{identifier}"]').click(timeout=2500)

    def delta(value):
        text = page.locator("#delta").inner_text(timeout=2000)
        assert str(value) in text, text

    def swatch(selector, color):
        import re
        expect(page.locator(selector)).to_have_attribute("data-color", re.compile(f"^{re.escape(color)}$", re.I), timeout=2000)

    def proof_first():
        select_proof("P2")
        delta(5.2)
        swatch("#reference-swatch", "#CB6048")
        swatch("#actual-swatch", "#B54F42")
        expect(page.locator('[data-action="approve"]')).to_be_disabled(timeout=2000)

    def proof_correct():
        page.locator('[data-control="profile"]').select_option("neutral", timeout=2500)
        delta(1.4)
        swatch("#reference-swatch", "#CB6048")
        swatch("#actual-swatch", "#C75E46")
        page.locator('[data-action="approve"]').click(timeout=2500)
        expect(page.locator('[data-proof="P2"]')).to_have_attribute("data-status", "approved", timeout=2000)

    def proof_locked():
        select_proof("P3")
        expect(page.locator('[data-control="profile"]')).to_be_disabled(timeout=2000)
        expect(page.locator('[data-action="approve"]')).to_be_disabled(timeout=2000)
        delta(0.8)

    def cue(identifier, value):
        page.locator('[data-control="cue"]').select_option(identifier, timeout=2500)
        expect(page.locator('[data-channel="key"]')).to_have_value(str(value), timeout=2000)

    def cue_save():
        cue("C3", 40)
        key = page.locator('[data-channel="key"]')
        key.fill("80", timeout=2500)
        expect(key).to_have_value("80", timeout=2000)
        page.locator('[data-action="save"]').click(timeout=2500)

    def cue_locked():
        cue("C2", 55)
        expect(page.locator('[data-channel="key"]')).to_be_disabled(timeout=2000)
        expect(page.locator('[data-action="save"]')).to_be_disabled(timeout=2000)

    def cue_restore():
        cue("C3", 80)
        cue("C1", 70)

    tasks = {
        "parcel-staging": [("valid two-slot placement", parcel_first), ("collision protects allocation", parcel_collision), ("independent valid placement", parcel_finish)],
        "print-proof": [("measured discrepancy blocks approval", proof_first), ("correction permits approval", proof_correct), ("approved proof locked", proof_locked)],
        "stage-lighting": [("draft level updated and saved", cue_save), ("locked cue remains read-only", cue_locked), ("saved draft and other cue preserved", cue_restore)],
    }
    for name, test in tasks[brief_id]:
        check(name, test)
    return passed, failed


def comparable_geometry(page, brief_id):
    def measure():
        return page.evaluate("""() => {
            const regions = {};
            for (const key of ['workspace','inspector']) {
                const element = document.querySelector(`[data-region="${key}"]`);
                if (!element) continue;
                const r = element.getBoundingClientRect();
                regions[key] = {width:r.width,height:r.height,top:r.top+scrollY,left:r.left+scrollX};
            }
            return regions;
        }""")

    try:
        if brief_id == "parcel-staging":
            page.locator('[data-parcel="P1"]').click(timeout=2000)
        elif brief_id == "print-proof":
            page.locator('[data-proof="P1"]').click(timeout=2000)
        else:
            page.locator('[data-control="cue"]').select_option("C1", timeout=2000)
        first = measure()
        if brief_id == "parcel-staging":
            page.locator('[data-parcel="P2"]').click(timeout=2000)
        elif brief_id == "print-proof":
            page.locator('[data-proof="P2"]').click(timeout=2000)
        else:
            page.locator('[data-control="cue"]').select_option("C3", timeout=2000)
        second = measure()
        if set(first) != {"workspace", "inspector"} or set(second) != set(first):
            return {"measured": False, "reason": "Missing region hooks"}
        shift = max(abs(first[region][key] - second[region][key]) for region in first for key in first[region])
        return {"measured": True, "max_shift_px": round(shift, 2), "before": first, "after": second,
                "transition": "Comparable record selection, not an async network response"}
    except Exception as error:
        return {"measured": False, "reason": str(error)[:300]}


def reset_help(page):
    from playwright.sync_api import expect
    try:
        reset = page.locator('[data-action="reset"]')
        expect(reset).to_be_visible(timeout=2000)
        name = reset.get_attribute("aria-label") or ""
        # Visible text excludes hidden help and SVG internals.
        caption = reset.evaluate("""element=>{
            const copy=element.cloneNode(true);
            copy.querySelectorAll('svg,[role=tooltip],.ds-tooltip,.tooltip,[data-tooltip],[aria-hidden=true]').forEach(node=>node.remove());
            return copy.textContent.trim();
        }""")
        iconic = not any(c.isalpha() for c in caption)
        tooltip_text = """() => [...document.querySelectorAll('[role=tooltip], .ds-tooltip, .tooltip, [data-tooltip]')]
          .filter(node => {const s=getComputedStyle(node),r=node.getBoundingClientRect();return s.visibility==='visible'&&s.display!=='none'&&Number(s.opacity)>0&&r.width>0&&r.height>0})
          .some(node => /reset|start over|clear/i.test(node.innerText||node.textContent||''))"""
        reset.hover(timeout=1800)
        try:
            page.wait_for_function(tooltip_text, timeout=1300)
            hover = True
        except Exception:
            hover = False
        page.mouse.move(0, 0)
        reset.focus(timeout=1800)
        page.keyboard.press("Tab")
        page.keyboard.press("Shift+Tab")
        try:
            page.wait_for_function(tooltip_text, timeout=1300)
            focus = reset.evaluate("element=>element===document.activeElement")
        except Exception:
            focus = False
        return {"named": bool(name), "label": name, "icon_only": iconic, "hover": hover, "focus": focus}
    except Exception as error:
        return {"named": False, "icon_only": False, "hover": False, "focus": False, "reason": str(error)[:200]}


# Critical participants come from the scripted task contract. At desktop width,
# these should fit together without a focus-induced or manual scroll.
TASK_CONTEXT = {
    "parcel-staging": ['[data-parcel="P1"]', '[data-parcel="P2"]', '[data-slot="B1"]', '[data-slot="B2"]', '[data-slot="C3"]'],
    "print-proof": ['[data-proof="P2"]', '#reference-swatch', '#actual-swatch', '#delta', '[data-control="profile"]', '[data-action="approve"]'],
    "stage-lighting": ['[data-control="cue"]', '[data-channel="key"]', '[data-action="save"]'],
}


def task_context_visibility(page, brief_id):
    page.evaluate("window.scrollTo(0,0)")
    participants = page.evaluate("""selectors => selectors.map(selector => {
        const element = document.querySelector(selector);
        if (!element) return {selector, visible: false, reason: 'missing'};
        const rect = element.getBoundingClientRect(), style = getComputedStyle(element);
        const visible = !!rect.width && !!rect.height && style.visibility !== 'hidden' &&
            rect.top >= -1 && rect.left >= -1 && rect.bottom <= innerHeight + 1 && rect.right <= innerWidth + 1;
        return {selector, visible, top: Math.round(rect.top), bottom: Math.round(rect.bottom)};
    })""", TASK_CONTEXT[brief_id])
    return {"passed": all(row["visible"] for row in participants), "participants": participants}


def native_select_keyboard(page):
    select = page.locator('select[data-control]:visible:enabled').first
    if not select.count():
        return {"measured": False, "reason": "No enabled native select"}
    options = select.locator('option:not([disabled])').evaluate_all(
        "nodes => nodes.map(node => ({value: node.value, label: node.label.trim()}))"
    )
    if len(options) < 2:
        return {"measured": False, "reason": "Fewer than two enabled options"}
    target = options[1]
    # macOS Chromium opens a browser-owned popup for the arrow keys. Native
    # typeahead is observable in a headless browser and still uses keyboard input.
    prefix = next((target["label"][:size] for size in range(1, len(target["label"]) + 1)
                   if sum(option["label"].casefold().startswith(target["label"][:size].casefold())
                          for option in options) == 1), None)
    if not prefix:
        return {"measured": False, "reason": "No unique option label for native typeahead"}
    try:
        select.select_option(value=options[0]["value"], timeout=1500)
        select.focus(timeout=1500)
        page.keyboard.type(prefix, delay=20)
        page.keyboard.press("Enter")
        observed = select.input_value(timeout=1500)
        return {"measured": True, "passed": observed == target["value"], "expected": target["value"], "observed": observed}
    except Exception as error:
        return {"measured": False, "reason": str(error)[:250]}


def browser_review(source, destination, brief, browser_executable=None, extended_checks=False, viewports=LEGACY_VIEWPORTS, motion_checks=False):
    from playwright.sync_api import expect, sync_playwright
    destination.mkdir(parents=True, exist_ok=True)
    result = {"devices": {}, "repair_findings": [], "prototype": source.is_file(), "expected_viewports": len(viewports)}
    if not source.exists():
        result["repair_findings"].append("No index.html prototype was produced.")
        result["passed"] = False
        write_json(destination / "browser.json", result)
        return result
    start = time.monotonic()
    with sync_playwright() as playwright:
        launch = {"headless": True, "args": ["--no-sandbox"]}
        launch.update({"executable_path": browser_executable} if browser_executable else {"channel": "chrome"})
        browser = playwright.chromium.launch(**launch)
        for profile in viewports:
            name, width, height = profile["id"], profile["width"], profile["height"]
            page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            try:
                page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(("file:", "data:", "about:")) else route.abort())
                page.goto(source.resolve().as_uri(), timeout=10000)
                page.screenshot(path=str(destination / f"{name}.png"), animations="disabled", timeout=10000)
                layout = page.evaluate("""() => {
                    const selectors=[...document.querySelectorAll('select[data-control]')].filter(el=>el.getClientRects().length);
                    const chevrons=selectors.map(el=>{
                        const wrapper=el.closest('.ds-select')||el.parentElement;
                        const arrow=wrapper.querySelector('[data-chevron],.ds-chevron');
                        if(!arrow)return {measured:false,native:true};
                        const a=el.getBoundingClientRect(),b=arrow.getBoundingClientRect();
                        return {measured:true,delta:Math.abs(a.top+a.height/2-b.top-b.height/2),inset:a.right-b.right,inside:b.left>=a.left&&b.right<=a.right};
                    });
                    return {overflow:Math.max(0,document.documentElement.scrollWidth-innerWidth),chevrons,document_height:document.documentElement.scrollHeight};
                }""")
                icon = reset_help(page)
                geometry = comparable_geometry(page, brief["id"])
                extended = {}
                if extended_checks:
                    extended["task_context"] = task_context_visibility(page, brief["id"])
                    extended["native_keyboard"] = native_select_keyboard(page)
                page.reload(timeout=10000)
                tasks, failures = replay_tasks(page, brief["id"], expect)
                page.evaluate("window.scrollTo(0,0)")
                page.screenshot(path=str(destination / f"{name}-state.png"), animations="disabled", timeout=10000)
                results = {**layout, **extended, "iconTooltips": [icon], "layout_stability": geometry, "tasks": tasks, "task_failures": failures, "page_errors": errors}
                if motion_checks:
                    from motion_replay import prototype_state_motion
                    results["state_transition_motion"] = prototype_state_motion(browser, source, brief["id"], {"width": width, "height": height})
                result["devices"][name] = results
            except Exception as error:
                result["devices"][name] = {"failure": str(error)[:400], "page_errors": errors}
            finally:
                page.close()
        browser.close()
    findings = result["repair_findings"]
    for name, device in result["devices"].items():
        if "failure" in device:
            findings.append(f"{name}: {device['failure']}")
            continue
        if device["overflow"]:
            findings.append(f"{name}: page overflows horizontally by {device['overflow']}px.")
        for error in device["page_errors"]:
            findings.append(f"{name}: JavaScript error: {error[:200]}")
        for failure in device["task_failures"]:
            findings.append(f"{name}: {failure['task']}: {failure['error']}")
        if not all(icon.get(key, False) for icon in device["iconTooltips"] for key in ("named", "icon_only", "hover", "focus")):
            findings.append(f"{name}: reset must be accessible and icon-only, with both hover and keyboard-focus help.")
        if not device["chevrons"] or any(not c.get("measured") or c["delta"]>1 or c["inset"]<=0 or not c["inside"] for c in device["chevrons"]):
            findings.append(f"{name}: native select is missing or its measured chevron is misaligned.")
        context = device.get("task_context")
        if name == "desktop" and context and not context["passed"]:
            hidden = ", ".join(row["selector"] for row in context["participants"] if not row["visible"])
            findings.append(f"{name}: frequent task controls are not co-visible at the first viewport: {hidden}.")
        keyboard = device.get("native_keyboard")
        if keyboard and not keyboard.get("passed"):
            findings.append(f"{name}: native keyboard option selection did not pass: {keyboard}.")
        geometry = device["layout_stability"]
        if not geometry["measured"] or geometry.get("max_shift_px", 0)>1:
            findings.append(f"{name}: comparable-record selection has unverified or unstable region geometry ({geometry.get('max_shift_px','unmeasured')}px).")
        motion = device.get("state_transition_motion")
        if motion and not motion["passed"]:
            findings.append(f"{name}: selection transition did not pass normal and reduced-motion checks: {motion['modes']}.")
    result["passed"] = not findings and len(result["devices"]) == len(viewports)
    result["replay_seconds"] = round(time.monotonic()-start, 2)
    write_json(destination / "browser.json", result)
    return result


def browser_conventions(report):
    """Record only measured contributions; semantic review still needs visual evidence."""
    devices = list(report.get("devices", {}).values())
    if len(devices) != report.get("expected_viewports", 2) or any("failure" in d for d in devices):
        return {}
    check = {}
    icons = [row for d in devices for row in d["iconTooltips"]]
    check["familiar_icon_actions"] = bool(icons) and all(all(row.get(k) for k in ("named", "icon_only", "hover", "focus")) for row in icons)
    chevrons = [row for d in devices for row in d["chevrons"]]
    if chevrons and all(row.get("measured") for row in chevrons):
        check["dropdown_alignment"] = all(row["delta"]<=1 and row["inset"]>0 and row["inside"] for row in chevrons)
    elif not chevrons:
        check["dropdown_alignment"] = False
    measures = [d["layout_stability"] for d in devices]
    if all(row["measured"] for row in measures):
        check["dimension_stability"] = all(row["max_shift_px"]<=1 for row in measures)
    motion = [device.get("state_transition_motion") for device in devices]
    if all(item is not None for item in motion):
        check["state_transition_motion"] = all(item["passed"] for item in motion)
    context = report.get("devices", {}).get("desktop", {}).get("task_context")
    if context is not None and not context["passed"]:
        check["information_navigation"] = False
    keyboard = [device.get("native_keyboard") for device in devices]
    if all(item is not None for item in keyboard):
        if any(item.get("measured") and not item.get("passed") for item in keyboard):
            check["dropdown_alignment"] = False
        elif not all(item.get("measured") for item in keyboard):
            check.pop("dropdown_alignment", None)
    return check


def contact_sheet(paths, output, browser_executable=None):
    """One small, blinded image reduces repeated reviewer image-read overhead."""
    from playwright.sync_api import sync_playwright
    rows = []
    for side, directory in paths.items():
        pictures = []
        names = ["desktop", "phone"]
        if any((item / "agent-pane.png").exists() for item in paths.values()):
            names.insert(1, "agent-pane")
        for name in names:
            path = directory / f"{name}.png"
            if path.exists():
                payload = base64.b64encode(path.read_bytes()).decode()
                pictures.append(f'<img class="{name}" src="data:image/png;base64,{payload}">')
            else:
                pictures.append(f'<div class="missing">{name.title()} unavailable</div>')
        rows.append(f'<section><h2>{side}</h2><div>{"".join(pictures)}</div></section>')
    document = ("<!doctype html><meta charset=utf-8><style>*{box-sizing:border-box}body{margin:0;padding:12px;"
                "background:#e5e9ef;font:18px system-ui}h2{margin:0 0 7px;font-size:22px}main{display:grid;"
                "grid-template-columns:1fr 1fr;gap:16px}section{min-width:0}section>div{display:grid;gap:10px;"
                "justify-items:center}img{display:block;border:1px solid #a9b2be;max-width:100%;height:auto}"
                ".desktop{width:850px}.agent-pane{width:540px}.phone{width:300px}.missing{padding:40px;background:white;width:100%}</style>"
                f"<main>{''.join(rows)}</main>")
    with sync_playwright() as playwright:
        launch = {"headless": True, "args": ["--no-sandbox"]}
        launch.update({"executable_path": browser_executable} if browser_executable else {"channel": "chrome"})
        browser = playwright.chromium.launch(**launch)
        page = browser.new_page(viewport={"width": 1740, "height": 1340}, reduced_motion="reduce")
        page.set_content(document)
        page.screenshot(path=str(output), full_page=True, type="jpeg", quality=85)
        browser.close()


def compact_report(report):
    return {"browser_conventions": browser_conventions(report), "passed": report.get("passed"),
            "devices": {name: {"overflow": d.get("overflow"), "tasks": d.get("tasks", []),
                               "task_failures": d.get("task_failures", []), "chevrons": d.get("chevrons"),
                               "reset": d.get("iconTooltips"), "layout_stability": d.get("layout_stability"),
                               "task_context": d.get("task_context"), "native_keyboard": d.get("native_keyboard"),
                               **({"state_transition_motion": d["state_transition_motion"]} if "state_transition_motion" in d else {}),
                               "errors": d.get("page_errors", [])} for name, d in report.get("devices", {}).items()}}


def review_pair(root, brief, designer, phase, reports, conventions, timeout, executable):
    pair = root / brief["id"] / designer / f"review-{phase}"
    pair.mkdir(parents=True, exist_ok=True)
    output = pair / "result.json"
    if output.exists():
        return json.loads(output.read_text())
    conditions = list(reports)
    if int(hashlib.sha256(f"{brief['id']}:{designer}".encode()).hexdigest(), 16) % 2:
        conditions.reverse()
    labels = dict(zip(("A", "B"), conditions))
    directories = {side: Path(reports[condition]["directory"]) for side, condition in labels.items()}
    workspace = pair / "workspace"
    workspace.mkdir(exist_ok=True)
    sheet = workspace / "comparison.jpg"
    contact_sheet(directories, sheet, executable)
    evidence = {side: compact_report(reports[condition]["report"]) for side, condition in labels.items()}
    prompt = ("Independently inspect comparison.jpg, two anonymized prototypes of the same product. "
              "A and B are randomly assigned; do not guess author or condition. Review the available desktop, docked-pane and phone captures and actual browser evidence. "
              "Write audit.json with keys A and B, each a complete convention audit, and optional comparative_reason. "
              "Focus on visible task-specific composition, typography, large-surface depth, actual compact copy, and measurable behavior. "
              "For a missing screenshot use unverified. Do not infer keyboard, tooltip, or geometry success from a still image. "
              "Keep each evidence field concise and concrete. Return the JSON file promptly without editing any other file.\n"
              + ("These are offline, single-file fixtures. Evaluate dimension stability across the measured comparable-record transitions when no asynchronous workflow is present. The native keyboard result exercises typeahead on the actual select. Use task-context geometry as evidence, and consider the visibility and relationship of other necessary information independently.\n"
                 if any(item["report"].get("devices", {}).get("desktop", {}).get("task_context") is not None for item in reports.values()) else "")
              + audit_instructions(conventions) + "\nRULES\n" + json.dumps(conventions) +
              "\nPRODUCT\n" + brief["brief"] + "\nBROWSER EVIDENCE\n" + json.dumps(evidence))
    judge = "codex" if designer == "claude" else "claude"
    result = invoke(judge, workspace, prompt, pair, timeout, [sheet], skills=False)
    audit_file = workspace / "audit.json"
    mapped = {}
    if audit_file.exists():
        try:
            audited = json.loads(audit_file.read_text())
            for side, condition in labels.items():
                if not audit_errors(audited.get(side), conventions):
                    mapped[condition] = audited[side]
        except (ValueError, TypeError):
            pass
    result.update(designer=designer, brief=brief["id"], phase=phase, audits=mapped, complete_audits=len(mapped), order=labels)
    write_json(output, result)
    print(json.dumps({"brief": brief["id"], "designer": designer, "review_phase": phase,
                      "judge": judge, "status": result["status"], "audits": len(mapped)}), flush=True)
    return result


def collect_browsers(args, jobs, phase):
    def evaluate(job):
        brief, agent, condition = job
        folder = args.out / brief["id"] / agent / condition / phase
        directory = folder / "browser"
        source = folder / "index.html"
        report_path = directory / "browser.json"
        report = json.loads(report_path.read_text()) if report_path.exists() else browser_review(source, directory, brief, args.browser_executable, getattr(args, "extended_checks", False), getattr(args, "viewports", LEGACY_VIEWPORTS), getattr(args, "motion_checks", False))
        return (brief["id"], agent, condition), {"directory": str(directory), "report": report}
    available = [job for job in jobs if (args.out / job[0]["id"] / job[1] / job[2] / phase / "result.json").exists()]
    with ThreadPoolExecutor(max_workers=min(3,args.workers)) as executor:
        output = dict(executor.map(evaluate, available))
    for key, item in output.items():
        print(json.dumps({"case": key, "browser_phase": phase, "passed": item["report"]["passed"],
                          "findings": len(item["report"]["repair_findings"])}), flush=True)
    return output


def visual_reviews(args, config, reports, phase):
    conditions = config.get("conditions", ("direct", "reasoning-first"))
    jobs = [(brief, agent) for brief in config["briefs"] for agent in ("claude", "codex")
            if all((brief["id"], agent, condition) in reports for condition in conditions)
            and (all if phase == "initial" else any)(reports[(brief["id"], agent, condition)]["report"].get("prototype") for condition in conditions)]
    results = {}
    if args.phase == "summarize":
        for brief, agent in jobs:
            path = args.out / brief["id"] / agent / f"review-{phase}" / "result.json"
            if path.exists():
                results[(brief["id"], agent)] = json.loads(path.read_text())
        return results
    with ThreadPoolExecutor(max_workers=min(args.workers, 6)) as executor:
        futures = {executor.submit(review_pair, args.out, brief, agent, phase,
                    {condition: reports[(brief["id"],agent,condition)] for condition in conditions},
                    config["conventions"], args.review_timeout, args.browser_executable): (brief["id"],agent) for brief,agent in jobs}
        for future in as_completed(futures):
            key = futures[future]
            try:
                results[key] = future.result()
            except Exception as error:
                results[key] = {"status": "failed", "audits": {}, "error": str(error)[:400]}
    return results


def replay_embedded_panes(args, jobs):
    """Replay saved prototypes at pane profiles without changing the original comparison."""
    profiles = embedded_profiles()
    def replay(job):
        brief, agent, condition = job
        case = args.out / brief["id"] / agent / condition
        phase = "repair" if (case / "repair/index.html").exists() else "initial"
        source = case / phase / "index.html"
        if not source.exists():
            return None
        folder = case / phase / "pane-browser"
        path = folder / "browser.json"
        report = json.loads(path.read_text()) if path.exists() else browser_review(
            source, folder, brief, args.browser_executable, True, profiles)
        result = {"brief": brief["id"], "agent": agent, "condition": condition, "phase": phase,
                  "directory": str(folder), "report": report}
        print(json.dumps({"brief": brief["id"], "agent": agent, "condition": condition,
                          "pane_browser_passed": report["passed"]}), flush=True)
        return result
    with ThreadPoolExecutor(max_workers=min(3, args.workers)) as executor:
        results = [row for row in executor.map(replay, jobs) if row is not None]
    write_json(args.out / "pane-summary.json", {"profiles": profiles, "cases": results})
    return results


def compliance(report, audit, conventions):
    measured = browser_conventions(report)
    dispositions = {}
    for rule in conventions:
        ident = rule["id"]
        item = (audit or {}).get(ident, {})
        status = item.get("status", "unverified")
        if measured.get(ident) is False:
            status = "fail"
        elif rule.get("browser_check") and ident not in measured and status == "pass":
            status = "unverified"
        dispositions[ident] = status
    counts = {status: list(dispositions.values()).count(status) for status in ("pass","exception","not_applicable","fail","unverified")}
    return {"rules": dispositions, "counts": counts, "applicable": len(conventions)-counts["not_applicable"]}


def repairs_needed(initial, initial_reviews, jobs):
    result = {}
    for brief, agent, condition in jobs:
        key = (brief["id"], agent, condition)
        if key not in initial:
            continue
        report = initial[key]["report"]
        findings = list(report["repair_findings"])
        review = initial_reviews.get((brief["id"],agent), {})
        audit = review.get("audits", {}).get(condition, {})
        for ident, entry in audit.items():
            if entry.get("status") == "fail":
                findings.append(f"Independent visual review {ident}: {entry.get('evidence','')} ({entry.get('reason','')})")
        if findings:
            result[key] = findings[:18]
    return result


def strict_ui_acceptance(report, audit, convention_result):
    """Require both the browser gate and a complete applicable independent audit."""
    return (report["passed"] and audit is not None and
            convention_result["counts"]["fail"] == 0 and convention_result["counts"]["unverified"] == 0)


def task_checks(report):
    # Three tasks per configured viewport for all three briefs. A missing
    # prototype earns no task credit, and the expected denominator is retained.
    return sum(len(device.get("tasks", [])) for device in report.get("devices", {}).values())


DISPOSITION_STATUSES = ("pass", "exception", "not_applicable", "fail", "unverified")


def rule_breakdown(rows, phase, conventions):
    audited = [row for row in rows if row[f"independent_{phase}_audit"]]
    rules = {rule["id"]: {status: 0 for status in DISPOSITION_STATUSES} for rule in conventions}
    for row in audited:
        for ident, disposition in row[f"{phase}_compliance"]["rules"].items():
            rules[ident][disposition] += 1
    return rules


def reported_usage_summary(rows):
    attempts = [attempt for row in rows for attempt in (row["initial"], row["repair"]) if attempt is not None]
    totals, coverage = {}, {}
    for attempt in attempts:
        for key, value in (attempt.get("reported_usage") or {}).items():
            if type(value) in (int, float):
                totals[key] = totals.get(key, 0) + value
                coverage[key] = coverage.get(key, 0) + 1
    return {"native_attempts": len(attempts), "reported_totals": totals, "reported_attempts_by_metric": coverage}


def summarize(args, config, jobs, initial, final, initial_reviews, final_reviews):
    from statistics import median

    conditions = config.get("conditions", ("direct", "reasoning-first"))
    cases = []
    for brief, agent, condition in jobs:
        key = (brief["id"], agent, condition)
        if key not in initial:
            continue
        base = args.out / brief["id"] / agent / condition
        original = json.loads((base / "initial/result.json").read_text())
        repair_path = base / "repair/result.json"
        repair = json.loads(repair_path.read_text()) if repair_path.exists() else None
        first_report, last_report = initial[key]["report"], final[key]["report"]
        pair = (brief["id"], agent)
        initial_review = initial_reviews.get(pair, {})
        final_review = final_reviews.get(pair, {})
        initial_audit = initial_review.get("audits", {}).get(condition)
        final_audit = final_review.get("audits", {}).get(condition)
        elapsed = round(original["seconds"] + (repair["seconds"] if repair else 0), 1)
        browser_pass_seconds = None
        if first_report["passed"]:
            browser_pass_seconds = original["seconds"]
        elif last_report["passed"]:
            browser_pass_seconds = elapsed
        first_compliance = compliance(first_report, initial_audit, config["conventions"])
        last_compliance = compliance(last_report, final_audit, config["conventions"])
        first_accepted = strict_ui_acceptance(first_report, initial_audit, first_compliance)
        last_accepted = strict_ui_acceptance(last_report, final_audit, last_compliance)
        selected = "repair" if repair and last_accepted else "initial" if first_accepted else None
        if not repair and last_accepted:
            selected = "initial"
        cases.append({
            "brief": brief["id"], "agent": agent, "condition": condition,
            "initial": original, "repair": repair,
            "attempts": 1 + bool(repair), "native_seconds": elapsed,
            "native_seconds_to_browser_pass": browser_pass_seconds,
            "initial_task_checks_passed": task_checks(first_report),
            "final_task_checks_passed": task_checks(last_report),
            "task_checks_expected": 3 * first_report.get("expected_viewports", 2),
            "initial_browser_passed": first_report["passed"],
            "final_browser_passed": last_report["passed"],
            "initial_compliance": first_compliance,
            "final_compliance": last_compliance,
            "initial_strict_acceptance": first_accepted,
            "final_strict_acceptance": last_accepted,
            "selected_prototype": selected,
            "independent_initial_audit": initial_audit is not None,
            "independent_final_audit": final_audit is not None,
            "initial_review_status": initial_review.get("status"),
            "final_review_status": final_review.get("status"),
            "final_prototype": last_report.get("prototype", False),
            "final_directory": final[key]["directory"],
        })

    def completed(row):
        return (row["repair"] or row["initial"])["status"] == "completed"

    aggregates = {}
    for agent in ("all", "claude", "codex"):
        for condition in conditions:
            rows = [row for row in cases if row["condition"] == condition
                    and (agent == "all" or row["agent"] == agent)]
            if not rows:
                continue
            complete = [row for row in rows if completed(row)]
            reviewed = [row for row in rows if row["independent_final_audit"]]
            passed_times = [row["native_seconds_to_browser_pass"] for row in rows
                            if row["native_seconds_to_browser_pass"] is not None]
            counts = {
                status: sum(row["final_compliance"]["counts"][status] for row in reviewed)
                for status in DISPOSITION_STATUSES
            }
            first_writes = [row["initial"] for row in rows if row["initial"]["first_code_seconds"] is not None]
            initial_reviewed = [row for row in rows if row["independent_initial_audit"]]
            aggregates[f"{agent}/{condition}"] = {
                "runs": len(rows),
                "completed": len(complete),
                "prototypes": sum(row["final_prototype"] for row in rows),
                "initial_prototypes": sum(row["initial"]["prototype"] for row in rows),
                "initial_native_completed": sum(row["initial"]["status"] == "completed" for row in rows),
                "first_pass_decisions_before_code": sum(row["initial"]["decision_before_code"] for row in rows),
                "initial_browser_passed": sum(row["initial_browser_passed"] for row in rows),
                "final_browser_passed": sum(row["final_browser_passed"] for row in rows),
                "initial_task_checks_passed": sum(row["initial_task_checks_passed"] for row in rows),
                "final_task_checks_passed": sum(row["final_task_checks_passed"] for row in rows),
                "task_checks_expected": sum(row["task_checks_expected"] for row in rows),
                "median_native_seconds_all": median(row["native_seconds"] for row in rows),
                "median_native_seconds_completed": median(row["native_seconds"] for row in complete) if complete else None,
                "median_native_seconds_to_browser_pass": median(passed_times) if passed_times else None,
                "mean_attempts": round(sum(row["attempts"] for row in rows) / len(rows), 2),
                "observed_first_code_writes": len(first_writes),
                "median_first_code_seconds": median(row["first_code_seconds"] for row in first_writes) if first_writes else None,
                "median_seconds_after_first_code": median(row["seconds"] - row["first_code_seconds"] for row in first_writes) if first_writes else None,
                "observed_initial_index_writes": sum(
                    sum(event["file"] == "index.html" for event in row["initial"]["observations"]) for row in rows
                ),
                "independent_initial_audits": len(initial_reviewed),
                "initial_reviewed_rule_counts": {
                    status: sum(row["initial_compliance"]["counts"][status] for row in initial_reviewed)
                    for status in DISPOSITION_STATUSES
                },
                "initial_rule_breakdown": rule_breakdown(rows, "initial", config["conventions"]),
                "final_rule_breakdown": rule_breakdown(rows, "final", config["conventions"]),
                "independent_audits": len(reviewed),
                "initial_strict_acceptance_runs": sum(row["initial_strict_acceptance"] for row in rows),
                "final_strict_acceptance_runs": sum(row["final_strict_acceptance"] for row in rows),
                "conservative_selection_runs": sum(row["selected_prototype"] is not None for row in rows),
                "repair_browser_regressions": sum(row["initial_browser_passed"] and not row["final_browser_passed"] for row in rows),
                "reviewed_rule_counts": counts,
                "reported_usage": reported_usage_summary(rows) if agent != "all" else None,
                "strict_compliance_runs": sum(
                    row["final_compliance"]["counts"]["fail"] == 0
                    and row["final_compliance"]["counts"]["unverified"] == 0
                    for row in reviewed
                ),
            }
    pairs = []
    for brief in config["briefs"]:
        for agent in ("claude", "codex"):
            by_condition = {row["condition"]: row for row in cases
                            if row["brief"] == brief["id"] and row["agent"] == agent}
            if len(by_condition) != 2:
                continue
            direct, reasoning = (by_condition[condition] for condition in conditions)
            both_reviewed = direct["independent_final_audit"] and reasoning["independent_final_audit"]
            both_passed = direct["final_browser_passed"] and reasoning["final_browser_passed"]
            pairs.append({
                "brief": brief["id"], "agent": agent,
                "baseline_condition": conditions[0], "candidate_condition": conditions[1],
                "both_completed": completed(direct) and completed(reasoning),
                "both_reviewed": both_reviewed,
                "both_browser_passed": both_passed,
                "native_seconds_delta_candidate_minus_baseline": round(reasoning["native_seconds"] - direct["native_seconds"], 1),
                "native_seconds_to_browser_pass_delta": (
                    round(reasoning["native_seconds_to_browser_pass"] - direct["native_seconds_to_browser_pass"], 1)
                    if both_passed else None
                ),
                "attempt_delta_candidate_minus_baseline": reasoning["attempts"] - direct["attempts"],
                "compliance_pass_delta_candidate_minus_baseline": (
                    reasoning["final_compliance"]["counts"]["pass"] - direct["final_compliance"]["counts"]["pass"]
                    if both_reviewed else None
                ),
            })
    if list(conditions) == ["direct", "reasoning-first"]:
        for pair in pairs:
            for metric in ("native_seconds_delta", "attempt_delta", "compliance_pass_delta"):
                pair[metric + "_reasoning_minus_direct"] = pair[metric + "_candidate_minus_baseline"]
    summary = {"cases": cases, "aggregates": aggregates, "matched_pairs": pairs}
    write_json(args.out / "summary.json", summary)
    print(json.dumps(aggregates, indent=2), flush=True)
    return summary


def finish_study(args, config, jobs):
    from decision_first_study import LEGACY_PROTOCOLS, run_native
    conditions = config.get("conditions", ("direct", "reasoning-first"))
    args.motion_checks = any(rule["id"] == "state_transition_motion" for rule in config.get("conventions", ()))
    initial = collect_browsers(args,jobs,"initial")
    # When a pair lacks a prototype, its deterministic problems are already
    # known. Start those repairs while the independent reviewer sees the
    # complete pairs, using at most the configured number of native workers.
    incomplete = {(brief["id"], agent) for brief, agent, _ in jobs
                  if not all(initial.get((brief["id"],agent,condition),{}).get("report",{}).get("prototype") for condition in conditions)}
    early = {}
    if args.phase in ("repair","all"):
        early = {key:value for key,value in repairs_needed(initial,{},jobs).items() if (key[0],key[1]) in incomplete}
        with ThreadPoolExecutor(max_workers=max(1,args.workers-1)) as executor:
            futures = [executor.submit(run_native, brief, agent, condition, args.out, config["repair_timeout"], config["conventions"], "repair", early[(brief["id"],agent,condition)], config.get("viewports"), config.get("protocols", LEGACY_PROTOCOLS))
                       for brief,agent,condition in jobs if (brief["id"],agent,condition) in early]
            initial_reviews = visual_reviews(args,config,initial,"initial")
            for future in as_completed(futures):future.result()
        needed = {key:value for key,value in repairs_needed(initial,initial_reviews,jobs).items() if key not in early}
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = [executor.submit(run_native, brief, agent, condition, args.out, config["repair_timeout"], config["conventions"], "repair", needed[(brief["id"],agent,condition)], config.get("viewports"), config.get("protocols", LEGACY_PROTOCOLS))
                       for brief,agent,condition in jobs if (brief["id"],agent,condition) in needed]
            for future in as_completed(futures):future.result()
    else:
        initial_reviews = visual_reviews(args,config,initial,"initial")
    repaired = collect_browsers(args,jobs,"repair")
    final = {**initial,**repaired}
    if repaired:
        changed_pairs = set((key[0],key[1]) for key in repaired)
        selected = {key:item for key,item in final.items() if (key[0],key[1]) in changed_pairs}
        unchanged_reviews = {key: value for key, value in initial_reviews.items() if key not in changed_pairs}
        final_reviews = {**unchanged_reviews, **visual_reviews(args, config, selected, "final")}
    else:
        final_reviews = initial_reviews
    return summarize(args,config,jobs,initial,final,initial_reviews,final_reviews)
