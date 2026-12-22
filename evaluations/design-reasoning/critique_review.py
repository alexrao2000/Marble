"""Render, replay, blind-review, and conservatively select autonomous UI revisions."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import html
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from self_critique import invoke, local_request, render_prototype, write_json
from convention_audit import audit_instructions, convention_gate, load_conventions

AXES = ("composition", "task_visibility", "product_fit", "visual_craft", "legibility")
JUDGE_PROMPT = """You are independently reviewing two rendered implementations of the
same product. Neither author nor revision order is disclosed. Inspect both supplied
desktop and phone screenshots at equal scale. Rate each implementation from 0 to 4
on each of these axes: composition (clear working surface and visual hierarchy),
task_visibility (related decisions and evidence visible together), product_fit
(interaction and visual form suit the workflow), visual_craft (cohesion, typography,
spacing, color and purposeful depth), legibility (readability and distinguishable
state). 0 is poor, 2 is adequate, 4 is excellent. Favor genuine, coherent visual
improvement. A superficial restyle or more visual clutter should not win.
The screenshots show real rendered states; don't infer unobserved task behavior.
Write judgment.json with keys A and B (each containing the five integer ratings),
preference ("A", "B", or "tie"), reason (one concrete comparative observation),
and conventions (an object with keys A and B, each containing the convention
audit described below). Consider each rendered surface on its own merits.
Don't guess who created the design or which was revised. No other files are needed.
"""


def replay_prototype(source, brief_id, agent, output, browser_executable=None):
    from playwright.sync_api import sync_playwright, expect
    output.mkdir(exist_ok=True, parents=True)
    for name in ("desktop.png", "phone.png", "interaction.png", "browser.json", "replay.json"):
        (output / name).unlink(missing_ok=True)
    metrics = render_prototype(source, output, browser_executable)
    failures, passed = [], []
    with sync_playwright() as p:
        launch = {"headless": True, "args": ["--no-sandbox"]}
        if browser_executable:
            launch["executable_path"] = browser_executable
        else:
            launch["channel"] = "chrome"
        browser = p.chromium.launch(**launch)
        page = browser.new_page(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
        page.route("**/*", lambda route: local_request(route, source.parent))
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(source.resolve().as_uri())
        try:
            if brief_id == "kiln-cooperative" and agent == "claude":
                page.locator('[data-temp="1220"]').click()
                expect(page.locator("#bench-list")).to_contain_text("Cobalt mugs")
                incompatible = page.locator('#bench-list [data-piece="P3"]')
                if incompatible.count() and incompatible.is_visible():
                    assert incompatible.evaluate("e=>parseFloat(getComputedStyle(e).opacity)<0.75")
                passed.append("temperature-compatible pieces")
                p1 = page.locator('[data-assign="P1"]')
                assert p1.locator('option[value="Biscuit-Mon"]').is_disabled()
                assert p1.locator('option[value="Cone6-Thu"]').is_disabled()
                p1.select_option("Cone6-Tue")
                expect(page.locator('#firings [data-piece="P1"]')).to_be_visible()
                passed.append("earliest valid firing and disabled incompatible option")
                page.locator('[data-assign="P2"]').select_option("Cone6-Tue")
                choice = page.locator('[data-assign="P4"] option[value="Cone6-Tue"]')
                if not choice.is_disabled():
                    page.locator('[data-assign="P4"]').select_option("Cone6-Tue")
                    expect(page.locator("#feedback")).to_contain_text("over capacity", ignore_case=True)
                passed.append("capacity conflict")
            elif brief_id == "kiln-cooperative" and agent == "codex":
                page.locator('[data-slot="Cone 6-Tue 10:00"]').click()
                expect(page.locator('[data-piece="P1"] input')).to_be_checked()
                expect(page.locator('[data-piece="P2"] input')).to_be_checked()
                passed.append("temperature-compatible pieces")
                expect(page.locator("#earliest-P1")).to_contain_text("Tue")
                expect(page.locator("#target-title")).to_contain_text("Tue")
                page.locator("#schedule").click()
                expect(page.locator("#scheduled-count")).to_have_text("2")
                passed.append("earliest valid firing scheduled")
                page.locator('[data-piece="P4"] input').check()
                expect(page.locator("#schedule")).to_be_disabled()
                expect(page.locator("#feedback")).to_contain_text("capacity", ignore_case=True)
                passed.append("capacity conflict")
            elif brief_id == "oral-history" and agent == "claude":
                page.locator('#ribbon [data-id="S3"]').click()
                expect(page.locator("#inspector")).to_contain_text("Photograph 16")
                passed.append("timecoded source inspection")
                if not page.locator('#sheet [data-remove="S3"]').count():
                    page.locator("#addBtn").click()
                expect(page.locator("#sheet")).to_contain_text("Neighbors used to trade")
                passed.append("cleared passage included")
                page.locator('#ribbon [data-id="S2"]').click()
                expect(page.locator("#addBtn")).to_have_attribute("aria-disabled", "true")
                expect(page.locator("#sheet")).not_to_contain_text("private ledger")
                page.locator('#ribbon [data-id="S4"]').click()
                expect(page.locator("#addBtn")).to_have_attribute("aria-disabled", "true")
                passed.append("revoked and pending passage restrictions")
            elif brief_id == "oral-history" and agent == "codex":
                page.locator('button.segment-reader[aria-controls="detail-S3"]').click()
                expect(page.locator("#detail-S3")).to_contain_text("Photograph 16")
                passed.append("timecoded source inspection")
                action = page.locator('button.segment-reader[aria-controls="detail-S3"]').locator("..").locator(".segment-action")
                # The row owns both selection and inclusion; its source remains visible.
                if not page.locator('#excerpt-list button[aria-label="Remove S3 from excerpt"]').count():
                    action.click()
                expect(page.locator("#excerpt-list")).to_contain_text("Neighbors used to trade")
                passed.append("cleared passage included")
                for ident in ("S2", "S4"):
                    reader = page.locator(f'button.segment-reader[aria-controls="detail-{ident}"]')
                    reader.click()
                    reader.locator("..").locator(".segment-action").click()
                    expect(page.locator("#excerpt-list")).not_to_contain_text("private ledger" if ident == "S2" else "shop changed hands")
                passed.append("revoked and pending passage restrictions")
            else:
                failures.append("No frozen interaction replay for the selected brief.")
        except Exception as error:
            failures.append(str(error)[:1000])
        failures.extend(errors)
        page.screenshot(path=str(output / "interaction.png"), animations="disabled")
        browser.close()
    result = {"passed": not failures and len(passed) == 3, "cases": passed, "failures": failures, "browser": metrics}
    write_json(output / "replay.json", result)
    return result


def alpha_replay(template, output, args):
    output.mkdir(exist_ok=True, parents=True)
    report = output / "replay.json"
    for generated in ("replay.json", "desktop.png", "phone.png", "Alpha-circuit-desktop.png",
                      "Alpha-circuit-mobile.png", "Alpha-circuit-dark.png"):
        (output / generated).unlink(missing_ok=True)
    cmd = [sys.executable, str(args.alpha_test), "--url", args.alpha_url, "--template", str(template),
           "--screenshots", str(output), "--report", str(report)]
    if args.browser_executable:
        cmd.extend(["--browser-executable", args.browser_executable])
    with (output / "browser.log").open("w") as stream:
        result = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT, timeout=100, check=False)
    if report.exists() and result.returncode == 0:
        value = json.loads(report.read_text())
    else:
        value = {"passed": False, "failures": [(output / "browser.log").read_text()[-1800:]]}
        write_json(report, value)
    for original, target in (("Alpha-circuit-desktop.png", "desktop.png"), ("Alpha-circuit-mobile.png", "phone.png")):
        if (output / original).exists():
            shutil.copy2(output / original, output / target)
    workspace_test = getattr(args, "alpha_workbench_test", None)
    if workspace_test and value["passed"]:
        workspaces = output / "workspaces"
        workspaces.mkdir(exist_ok=True)
        workspace_report = workspaces / "report.json"
        workspace_report.unlink(missing_ok=True)
        command = [sys.executable, str(workspace_test), "--url", args.alpha_url,
                   "--template", str(template), "--screenshots", str(workspaces), "--report", str(workspace_report)]
        if args.browser_executable:
            command.extend(["--browser-executable", args.browser_executable])
        with (workspaces / "browser.log").open("w") as stream:
            replay = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, timeout=150, check=False)
        if replay.returncode or not workspace_report.exists():
            value["passed"] = False
            value.setdefault("failures", []).append((workspaces / "browser.log").read_text()[-1800:])
        else:
            secondary = json.loads(workspace_report.read_text())
            expected = {"Data", "Methodologies", "Runs", "Improve Tests"}
            missing = expected - secondary["surfaces"].keys()
            value["passed"] = secondary["passed"] and not missing
            if missing:
                value.setdefault("failures", []).append("Missing workspaces: " + ", ".join(sorted(missing)))
            surfaces = {"Harness": dict(value)}
            for name, devices in secondary["surfaces"].items():
                surfaces[name] = {"browser": {device: {**measurements, "chevrons": measurements["selects"]}
                                               for device, measurements in devices.items()}}
            value["surface_reports"] = surfaces
        write_json(report, value)
    if getattr(args, "motion_checks", False) and value["passed"]:
        from motion_replay import alpha_tab_motion
        motion = alpha_tab_motion(template, args.alpha_url, args.browser_executable)
        value["motion"] = motion
        value.setdefault("convention_checks", {})["state_transition_motion"] = motion["passed"]
        for name, passed in motion["surfaces"].items():
            surface = value.get("surface_reports", {}).get(name)
            if surface is not None:
                surface.setdefault("convention_checks", {})["state_transition_motion"] = passed
        write_json(report, value)
    return value


def independent_judgment(run, brief, agent, timeout, conventions=None):
    conventions = load_conventions() if conventions is None else conventions
    revision_path = run / "revision.json"
    if revision_path.is_file():
        revision = json.loads(revision_path.read_text())
        if revision.get("status") != "completed" or not revision.get("changed"):
            return {"status": "unverified", "reason": "No completed, changed candidate to compare."}
    review = run / "review"
    review.mkdir(exist_ok=True)
    previous = run / "render-before"
    updated = run / "render-after"
    if not all((path / "desktop.png").exists() for path in (previous, updated)):
        return {"status": "unverified", "reason": "A rendered comparison is missing."}
    # Balance left/right order deterministically without exposing revision order.
    first_is_before = hashlib.sha256(f"{brief['id']}:{agent}".encode()).digest()[0] % 2 == 0
    paths = {"A": previous if first_is_before else updated, "B": updated if first_is_before else previous}
    candidate_label = "B" if first_is_before else "A"
    judge = "codex" if agent == "claude" else "claude"
    with tempfile.TemporaryDirectory(prefix="marble-blind-review-") as temp:
        workspace = Path(temp)
        pictures = []
        for label, directory in paths.items():
            for name in ("desktop.png", "phone.png"):
                if (directory / name).exists():
                    target = workspace / f"{label}-{name}"
                    shutil.copy2(directory / name, target)
                    pictures.append(target)
            for picture in sorted((directory / "workspaces").glob("*.png")):
                target = workspace / f"{label}-{picture.name}"
                shutil.copy2(picture, target)
                pictures.append(target)
        measurements = {}
        for label, directory in paths.items():
            report = directory / "replay.json"
            if report.exists():
                result = json.loads(report.read_text())
                measurements[label] = {key: result[key] for key in ("browser", "desktop", "phone", "chevrons", "layout_stability", "convention_checks", "surface_reports", "motion") if key in result}
        surfaces = sorted({name for result in measurements.values() for name in result.get("surface_reports", {})})
        prompt = (JUDGE_PROMPT + "\n" + audit_instructions(conventions, surfaces) +
                  "\nCONVENTIONS\n" + json.dumps(conventions, indent=2) +
                  "\nBROWSER EVIDENCE (same order as images)\n" + json.dumps(measurements, indent=2) +
                  "\nRead the images " + ", ".join(p.name for p in pictures) +
                  "\nPRODUCT BRIEF\n" + json.dumps(brief, indent=2))
        execution = invoke(judge, workspace, prompt, review, timeout, pictures, skills=False)
        path = workspace / "judgment.json"
        if not path.exists():
            return {**execution, "status": "unverified", "reason": "No judgment returned."}
        try:
            judgment = json.loads(path.read_text())
            for label in ("A", "B"):
                assert set(judgment[label]) >= set(AXES)
                assert all(type(judgment[label][axis]) is int and 0 <= judgment[label][axis] <= 4 for axis in AXES)
            assert judgment["preference"] in ("A", "B", "tie")
            assert isinstance(judgment["reason"], str)
            assert isinstance(judgment.get("conventions"), dict)
        except (ValueError, KeyError, TypeError, AssertionError):
            return {**execution, "status": "unverified", "reason": "Invalid judgment schema."}
    baseline_label = "A" if candidate_label == "B" else "B"
    return {**execution, "execution_status": execution["status"], "status": "judged", "baseline": judgment[baseline_label], "candidate": judgment[candidate_label],
            "preference": "candidate" if judgment["preference"] == candidate_label else "baseline" if judgment["preference"] == baseline_label else "tie",
            "reason": judgment["reason"],
            "baseline_conventions": judgment.get("conventions", {}).get(baseline_label),
            "candidate_conventions": judgment.get("conventions", {}).get(candidate_label)}


def accepted(revision, baseline, candidate, judgment, conventions=None):
    if not (revision["changed"] and revision["critique"] and revision.get("critique_valid", True) and
            revision.get("critique_before_edit", True) and revision.get("status") == "completed" and baseline["passed"] and candidate["passed"]):
        return False
    if judgment.get("preference") != "candidate" or judgment.get("execution_status", "completed") != "completed":
        return False
    if not convention_gate(revision.get("convention_audit"), judgment.get("candidate_conventions"),
                           candidate, conventions)["passed"]:
        return False
    scores_before, scores_after = judgment["baseline"], judgment["candidate"]
    if sum(scores_after.values()) <= sum(scores_before.values()):
        return False
    if any(scores_after[axis] < scores_before[axis] for axis in ("task_visibility", "legibility")):
        return False
    if "browser" in candidate:
        return all(not row.get("errors") and not row.get("overflow") and
                   row.get("unlabeledControls", 0) <= baseline["browser"].get(size, {}).get("unlabeledControls", 0)
                   for size, row in candidate["browser"].items())
    before_desktop, after_desktop = baseline.get("desktop", {}), candidate.get("desktop", {})
    if before_desktop.get("comparisonCoVisible") and not after_desktop.get("comparisonCoVisible"):
        return False
    return after_desktop.get("overflow") == 0 and candidate.get("phone", {}).get("overflow") == 0


def gallery(study, entries):
    output = study / "gallery"
    output.mkdir(exist_ok=True)
    groups = []
    totals = []
    for agent in sorted({item["agent"] for item in entries}):
        rows = [item for item in entries if item["agent"] == agent]
        totals.append(f'<div class="stat"><strong>{sum(row["accepted"] for row in rows)}/{len(rows)}</strong><span>{html.escape(agent.title())} Accepted</span></div>')
    for item in entries:
        run = study / item["brief"] / item["agent"]
        cards = []
        for phase, label in (("render-before", "Original"), ("render-after", "Self-Revision")):
            directory = run / phase
            image = directory / "desktop.png"
            if image.exists():
                target = f"{item['brief']}-{item['agent']}-{phase}.png"
                shutil.copy2(image, output / target)
                cards.append(f'<figure><figcaption>{label}</figcaption><a href="{target}"><img src="{target}" alt="{label} desktop capture"></a></figure>')
            else:
                cards.append(f'<figure><figcaption>{label}</figcaption><p>No rendered candidate</p></figure>')
        verdict = item["judgment"]
        detail = html.escape(verdict.get("reason", "Review unavailable"))
        states = f'<span>Browser {"Pass" if item["candidate"]["passed"] else "Fail"}</span><span>Review {html.escape(verdict.get("preference","unverified").title())}</span><span class="decision">{"Accepted" if item["accepted"] else "Baseline Retained"}</span>'
        score_line = ""
        if "baseline" in verdict and "candidate" in verdict:
            score_line = f'<span>{sum(verdict["baseline"].values())}/20 → {sum(verdict["candidate"].values())}/20</span>'
        critique_file = run / "critique.json"
        issues = []
        if critique_file.exists():
            try:
                issues = json.loads(critique_file.read_text()).get("issues", [])
            except (ValueError, TypeError):
                pass
        observations = "".join(f'<li>{html.escape(str(issue.get("observation", "")))}</li>' for issue in issues if isinstance(issue, dict))
        details = f'<details><summary>Self-Critique</summary><ul>{observations}</ul></details>' if observations else ""
        gate = item.get("convention_gate")
        if gate:
            reasons = "".join(f"<li>{html.escape(reason)}</li>" for reason in gate["reasons"])
            dispositions = []
            for label, audit in (("Designer", item["revision"].get("convention_audit")),
                                 ("Independent Review", verdict.get("candidate_conventions"))):
                if not isinstance(audit, dict):
                    continue
                for ident, entry in audit.items():
                    if isinstance(entry, dict) and entry.get("status") != "pass":
                        message = f'{label} — {ident.replace("_", " ").title()} ({entry.get("status", "").replace("_", " ").title()}). {entry.get("evidence", "")} {entry.get("reason", "")}'
                        dispositions.append(f"<li>{html.escape(message)}</li>")
            details += f'<details><summary>Convention Review ({ "Pass" if gate["passed"] else "Unresolved" })</summary><ul>{reasons}{"".join(dispositions)}</ul></details>'
        groups.append(f'<article><h2>{html.escape(item["brief"].replace("-", " ").title())} <span class="agent">{html.escape(item["agent"].title())}</span></h2><div class="status">{states}{score_line}</div><div class="pair">{"".join(cards)}</div><p>{detail}</p>{details}</article>')
    style = """
    *{box-sizing:border-box}body{font:15px/1.5 system-ui;color:#202e3f;background:#e8edf4;margin:0}
    header{background:#172c48;padding:24px 30px;color:#f3f7fd;display:flex;justify-content:space-between;gap:20px;align-items:center;flex-wrap:wrap}
    h1{font-size:28px;letter-spacing:-.8px;margin:0}.totals{display:flex;gap:18px}
    .stat{display:grid;gap:2px;min-width:100px}.stat strong{font-size:25px;color:#b9d5fa}.stat span{font-size:13px}
    main{max-width:1550px;margin:0 auto;padding:18px}article{margin:0 0 18px;padding:18px;background:white;border:1px solid #c4d3e1;border-radius:10px;box-shadow:0 4px 16px #2b415810}
    h2{margin:0 0 8px;font-size:19px}.agent{font-size:14px;color:#546d89;font-weight:500;margin-left:8px}
    .status{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 12px}.status span{background:#e9f1fa;color:#355475;padding:4px 8px;border-radius:4px;font-size:12px}.status .decision{font-weight:700}
    .pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}figure{margin:0;min-width:0}
    img{width:100%;height:auto;border:1px solid #d1dae0;border-radius:5px}figcaption{font-weight:650;margin-bottom:6px}
    details{border-top:1px solid #d8e3ed;padding:10px 0 0}summary{cursor:pointer;font-weight:650}
    @media(max-width:700px){.pair{grid-template-columns:1fr}header{padding:20px}}
    """
    (output / "index.html").write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Independent Design Critique</title><style>{style}</style><header><h1>Independent Design Critique</h1><div class="totals">{"".join(totals)}</div></header><main>{"".join(groups)}</main></html>')


def review_study(args):
    study = args.study.resolve()
    briefs = {row["id"]: row for row in json.loads((study / "study.json").read_text())["cases"]}
    conventions = load_conventions(study / "snapshot")
    args.motion_checks = any(rule["id"] == "state_transition_motion" for rule in conventions)
    entries = []
    for path in sorted(study.glob("*/*/revision.json")):
        revision = json.loads(path.read_text())
        if getattr(args, "brief", None) and revision["brief"] not in args.brief:
            continue
        if getattr(args, "agent", None) and revision["agent"] != args.agent:
            continue
        run = path.parent
        brief = briefs[revision["brief"]]
        entry = {"brief": brief["id"], "agent": revision["agent"], "revision": revision}
        for phase in ("before", "after"):
            output = run / ("render-" + phase)
            source = run / phase / revision["source"]
            try:
                if brief["id"] == "harness-workbench":
                    replay = alpha_replay(source, output, args)
                else:
                    replay = replay_prototype(source, brief["id"], revision["agent"], output, args.browser_executable)
            except Exception as error:
                replay = {"passed": False, "failures": [str(error)[:1200]]}
                output.mkdir(exist_ok=True, parents=True)
                write_json(output / "replay.json", replay)
            entry["baseline" if phase == "before" else "candidate"] = replay
        entries.append(entry)
        print(f"Replay {entry['brief']}/{entry['agent']}: {entry['baseline']['passed']} -> {entry['candidate']['passed']}", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(independent_judgment, study / item["brief"] / item["agent"],
                   briefs[item["brief"]], item["agent"], args.timeout, conventions): item for item in entries}
        for future in as_completed(futures):
            item = futures[future]
            try:
                item["judgment"] = future.result()
            except Exception as error:
                item["judgment"] = {"status": "unverified", "reason": str(error)[:800]}
            item["convention_gate"] = convention_gate(item["revision"].get("convention_audit"),
                item["judgment"].get("candidate_conventions"), item["candidate"], conventions)
            item["accepted"] = accepted(item["revision"], item["baseline"], item["candidate"], item["judgment"], conventions)
            selected = study / "selected" / item["brief"] / item["agent"]
            selected.mkdir(parents=True, exist_ok=True)
            phase = "after" if item["accepted"] else "before"
            source = study / item["brief"] / item["agent"] / phase / item["revision"]["source"]
            shutil.copy2(source, selected / source.name)
            write_json(study / item["brief"] / item["agent"] / "review.json", item)
            print(json.dumps({"brief": item["brief"], "agent": item["agent"], "accepted": item["accepted"],
                              "judgment": item["judgment"]}), flush=True)
    summary_file = study / "review-results.json"
    summary = {(item["brief"], item["agent"]): item for item in json.loads(summary_file.read_text())} if summary_file.exists() else {}
    summary.update({(item["brief"], item["agent"]): item for item in entries})
    combined = [summary[key] for key in sorted(summary)]
    write_json(summary_file, combined)
    gallery(study, combined)
    return entries


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--alpha-url", default="http://127.0.0.1:8781/")
    parser.add_argument("--alpha-test", type=Path)
    parser.add_argument("--alpha-workbench-test", type=Path)
    parser.add_argument("--browser-executable")
    parser.add_argument("--brief", action="append", help="Replay only specific briefs")
    parser.add_argument("--agent", choices=("claude", "codex"))
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--timeout", type=int, default=210)
    args = parser.parse_args()
    review_study(args)
