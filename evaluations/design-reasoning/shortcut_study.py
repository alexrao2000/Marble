"""Compare a historical dashboard, bounded design passes, and a decision-record revision."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time

from self_critique import invoke, write_json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from browser_workflows import ASSETS, ROOT, fixture

BASELINE = "e5eb6b6"
GUIDANCE = ("README.md", "creative-direction.md", "conventions.json", "data-views.md", "web/components.md")
DESIGN_PROMPT = """Improve this early local memory and evaluation dashboard. It tracks
ordinary sessions, lookup coverage, context and timing, daily activity, index size,
opened memories, model activity, and improvement outcomes. Use the frozen source
and screenshot. Use blue as the central accent and aim for desktop (1280×900) and
phone (390px) use. Preserve data and behavior, including #metrics, #chart, #models,
#agent, #period, #outcome, #changes, day and outcome filtering. Keep #outcome
reachable directly or through a [data-view="improvements"] control. Review the
provided guidance. Modify only the three dashboard implementation files and an
optional design record. Do not access other workspaces, the internet, install
packages, or delegate. Aim to finish in one implementation pass in the time budget.
"""
REASONING_PROMPT = """Before editing, write decision-record.json with five short decisions:
primary work and related regions; complementary information and local disclosure;
large-area depth and a coherent light direction; semantic text roles and concise
copy; precise browser and visual pass conditions. For each include the observed
baseline weakness and a predicted change. Consider another composition before
selecting one. Then implement the decisions in one pass and briefly inspect the
result. Record remaining exceptions and evidence; avoid lengthy analysis.
"""


def capture_snapshot(ref, destination):
    for relative, _mime in ASSETS.values():
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if ref == "working":
            shutil.copy2(ROOT / relative, target)
        else:
            target.write_bytes(subprocess.check_output(["git", "show", f"{ref}:{relative}"], cwd=ROOT))


def historical_fixture():
    data = fixture()
    # The first dashboard reads opened memories from session summaries; current
    # revisions read access events. Give both authentic representative fields.
    data["sessions"][0]["opened"] = {"memory/design.md": 2, "memory/interface.md": 1}
    data["sessions"][1]["opened"] = {"memory/design.md": 1}
    data["indexes"].append({"path": "memory/project.md", "lines": 45, "bytes": 4200})
    return data


def capture_dashboard(directory, evidence, data, browser_executable=None):
    from playwright.sync_api import sync_playwright, expect

    evidence.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data).encode()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/api/metrics":
                body, mime = payload, "application/json"
            elif self.path in ASSETS:
                relative, mime = ASSETS[self.path]
                body = (directory / relative).read_bytes()
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    report = {"browser": {}, "tasks": {}, "errors": []}
    start = time.monotonic()
    try:
        with sync_playwright() as playwright:
            launch = {"headless": True, "args": ["--no-sandbox"]}
            launch.update({"executable_path": browser_executable} if browser_executable else {"channel": "chrome"})
            browser = playwright.chromium.launch(**launch)
            for device, (width, height) in {"desktop": (1280, 900), "phone": (390, 844)}.items():
                page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
                page.on("pageerror", lambda error: report["errors"].append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                expect(page.locator("#metrics")).to_contain_text("50%", timeout=15000)
                page.screenshot(path=str(evidence / f"{device}.png"), animations="disabled")
                report["browser"][device] = page.evaluate("""() => {
                    const visible = selector => {
                        const el = document.querySelector(selector);
                        if (!el || !el.getClientRects().length) return false;
                        const rect = el.getBoundingClientRect();
                        return rect.top >= 0 && rect.bottom <= innerHeight && rect.left >= 0 && rect.right <= innerWidth;
                    };
                    const metrics = visible('#metrics'), chart = visible('#chart'), models = visible('#models');
                    return {
                        width: innerWidth, height: innerHeight,
                        documentHeight: document.documentElement.scrollHeight,
                        overflow: Math.max(0, document.documentElement.scrollWidth - innerWidth),
                        metricsVisible: metrics, chartVisible: chart, modelsVisible: models,
                        overviewTogether: metrics && chart && models,
                        improvementsDirect: visible('[data-view="improvements"]') || visible('#outcome'),
                        indexVisible: visible('#indexes') || visible('#index-budget-summary')
                    };
                }""")
                if device == "desktop":
                    page.locator("#agent").select_option("claude")
                    expect(page.locator("#metrics")).to_contain_text("100%")
                    report["tasks"]["agent_filter"] = True
                    page.locator("#agent").select_option("all")
                    expect(page.locator("#metrics")).to_contain_text("50%")
                    bar = page.locator("#chart button").last
                    bar.click()
                    expect(bar).to_have_attribute("aria-pressed", "true")
                    report["tasks"]["day_selection"] = True
                    if not page.locator("#outcome").is_visible():
                        page.locator('[data-view="improvements"]').click()
                    page.locator("#outcome").select_option("helped")
                    expect(page.locator("#changes")).to_contain_text("Example Change 1")
                    expect(page.locator("#changes")).not_to_contain_text("Example Change 2")
                    report["tasks"]["outcome_filter"] = True
                    page.evaluate("window.scrollTo(0,0)")
                    page.screenshot(path=str(evidence / "improvements.png"), animations="disabled")
                page.close()
            browser.close()
    except Exception as error:
        report["failure"] = str(error)[:1000]
    finally:
        server.shutdown()
        server.server_close()
    report["replay_seconds"] = round(time.monotonic() - start, 2)
    report["passed"] = (not report["errors"] and "failure" not in report and len(report["tasks"]) == 3
                        and all(device["overflow"] == 0 for device in report["browser"].values()))
    write_json(evidence / "report.json", report)
    return report


def run_condition(condition, args, baseline, data):
    folder = args.out / condition
    candidate = folder / "source"
    shutil.copytree(baseline, candidate, dirs_exist_ok=False)
    for name in GUIDANCE:
        target = candidate / "guidance" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.check_output(["git", "show", f"{args.guidance_ref}:design-system/{name}"], cwd=ROOT))
    screenshot = candidate / "baseline.png"
    shutil.copy2(args.out / "first/render/desktop.png", screenshot)
    if condition == "decision-handoff":
        record = json.loads(args.decision_record.read_text())
        conventions = (candidate / "guidance/conventions.json").read_text()
        files = {name: (candidate / name).read_text() for name in
                 ("dashboard/index.html", "dashboard/style.css", "dashboard/app.js")}
        prompt = (
            "Implement a focused structural improvement to this initial Marble dashboard using the supplied "
            "design-decision record, source and conventions. Preserve all existing IDs, data and task behavior. "
            "Use blue. Act immediately on the supplied material; avoid rereading the same guides or doing another "
            "discovery phase. Prefer a small coherent HTML/CSS change and only necessary JavaScript, followed by "
            "one brief verification. Do not access other workspaces or the internet. Write only the three "
            "dashboard files and concise notes on exceptions.\nDECISIONS\n" + json.dumps(record, indent=2) +
            "\nCONVENTIONS\n" + conventions + "\nFROZEN SOURCE\n" + json.dumps(files, indent=2)
        )
    else:
        prompt = DESIGN_PROMPT + (REASONING_PROMPT if condition == "reasoning-first" else "Improve the dashboard using the same guidance. Record concise notes afterward.")
    execution = folder / "execution"
    execution.mkdir()
    images = [] if condition == "decision-handoff" else [screenshot]
    result = invoke(args.agent, candidate, prompt, execution, args.timeout, images, skills=False)
    result["changed_files"] = [relative for relative in ("dashboard/index.html", "dashboard/style.css", "dashboard/app.js")
                               if (candidate / relative).read_bytes() != (baseline / relative).read_bytes()]
    result["decision_record"] = (candidate / "decision-record.json").exists()
    result["decision_record_input"] = condition == "decision-handoff"
    result["browser"] = capture_dashboard(candidate, folder / "render", data, args.browser_executable)
    write_json(execution / "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline", default=BASELINE)
    parser.add_argument("--current", default="working")
    parser.add_argument("--guidance-ref", default="HEAD")
    parser.add_argument("--candidate", action="append", nargs=2, metavar=("NAME", "PATH"), default=[])
    parser.add_argument("--run-agents", action="store_true", help="Run equal-budget native control and reasoning-first conditions")
    parser.add_argument("--decision-record", type=Path, help="Replay a native implementation pass directly from a saved decision record")
    parser.add_argument("--agent", choices=("codex", "claude"), default="codex")
    parser.add_argument("--timeout", type=int, default=155)
    parser.add_argument("--browser-executable")
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    data = historical_fixture()
    results = {}
    for name, ref in (("first", args.baseline), ("current", args.current)):
        source = args.out / name / "source"
        capture_snapshot(ref, source)
        results[name] = capture_dashboard(source, args.out / name / "render", data, args.browser_executable)
        print(name, json.dumps(results[name]), flush=True)
    if args.run_agents:
        with ThreadPoolExecutor(max_workers=2) as pool:
            conditions = ("conventions-only", "reasoning-first")
            for name, result in zip(conditions, pool.map(lambda name: run_condition(name, args, args.out / "first/source", data), conditions)):
                results[name] = result
                print(name, json.dumps(result), flush=True)
    if args.decision_record:
        result = run_condition("decision-handoff", args, args.out / "first/source", data)
        results["decision-handoff"] = result
        print("decision-handoff", json.dumps(result), flush=True)
    for name, path in args.candidate:
        if Path(name).name != name or name in results or name in (".", ".."):
            parser.error("Each candidate needs a distinct simple name.")
        results[name] = capture_dashboard(Path(path).resolve(), args.out / name / "render", data, args.browser_executable)
        print(name, json.dumps(results[name]), flush=True)
    write_json(args.out / "study.json", {"baseline": args.baseline, "current": args.current, "guidance_ref": args.guidance_ref,
                                         "agent": args.agent, "timeout": args.timeout, "results": results})


if __name__ == "__main__":
    main()
