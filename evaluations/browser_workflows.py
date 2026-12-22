"""Replay the dashboard interactions verified during Marble UI development."""
import argparse
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    "/": ("dashboard/index.html", "text/html"),
    "/app.js": ("dashboard/app.js", "text/javascript"),
    "/style.css": ("dashboard/style.css", "text/css"),
    "/controls.css": ("design-system/web/controls.css", "text/css"),
    "/favicon.svg": ("dashboard/favicon.svg", "image/svg+xml"),
}


def fixture():
    now = datetime.now(timezone.utc)
    dates = [(now - timedelta(days=i)).isoformat() for i in range(3)]
    agents = [("claude", "Example Claude"), ("codex", "Example Codex")]
    sessions = [{"agent": agent, "model": model, "started": dates[i], "lookups": 1 - i,
                 "lookup_seconds": 1.3, "peak_context_tokens": 80000, "maintenance": False,
                 "native_tracking": True, "opened": {}} for i, (agent, model) in enumerate(agents)]
    sessions.append({**sessions[0], "started": dates[2], "maintenance": True})
    access = []
    for i, (agent, model) in enumerate(agents):
        base = {"agent": agent, "model": model, "session": f"s{i}", "at": dates[i],
                "title": ["Refactor Export", "Add Search"][i], "project": "Example Project",
                "maintenance": False}
        task = f"turn{i}"
        access.append({**base, "event": "task", "task": task, "number": 1})
        access.append({**base, "event": "access", "kind": "index", "scope": "personal",
                       "path": "memory/MEMORY.md", "method": "context-load"})
        access.extend({**base, "event": "access", "task": task, "number": 1, "scope": "personal",
                       "kind": "memory", "path": "memory/design.md", "method": "read"}
                      for _ in range(i + 1))
    access.append({**access[1], "session": "maintenance", "maintenance": True})
    skills = [{"agent": a, "model": m, "skill": "compact-metadata", "at": dates[i],
               "method": "native-invocation" if i == 0 else "skill-read"} for i, (a, m) in enumerate(agents)]
    changes = [{"id": f"change-{i}", "date": dates[i][:10], "origin": "self-detected",
                "why": f"Example Change {i + 1}", "criterion": "Verify the workflow.",
                "checks": [{"date": dates[i][:10], "result": result, "evidence": "Synthetic fixture."}]}
               for i, result in enumerate(("helped", "inconclusive"))]
    return {"generated": now.isoformat(), "personal": False, "sessions": sessions,
            "access": access, "skills": skills, "skill_catalog": ["compact-metadata", "aligned-dropdowns"],
            "changes": changes, "indexes": [{"path": "memory/MEMORY.md", "lines": 110, "bytes": 11520}]}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/metrics":
            body, mime = json.dumps(fixture()).encode(), "application/json"
        elif self.path in ASSETS:
            path, mime = ASSETS[self.path]
            body = (ROOT / path).read_bytes()
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


def assert_chevrons(page):
    bounds = page.locator(".ds-select:visible").evaluate_all("""nodes=>nodes.map(el=>{
        const a=el.querySelector('select').getBoundingClientRect(), b=el.querySelector('.ds-chevron').getBoundingClientRect();
        return {id:el.querySelector('select').id,delta:Math.abs(a.top+a.height/2-b.top-b.height/2),inset:a.right-b.right};
    })""")
    assert bounds and all(row["delta"] <= 1 and row["inset"] > 0 for row in bounds), bounds
    return bounds


def replay_marble_dashboard(visual_dir=None, executable=None):
    from playwright.sync_api import sync_playwright, expect
    report = {"cases": [], "chevrons": []}
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as p:
            launch = {"headless": True, "args": ["--no-sandbox"]}
            if executable:
                launch["executable_path"] = executable
            else:
                launch["channel"] = "chrome"
            browser = p.chromium.launch(**launch)
            page = browser.new_page(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url)
            expect(page.locator(".lookup-gauge strong")).to_have_text("50%")
            expect(page.locator("#dock-memory-total")).to_have_text("6")
            assert page.evaluate("document.documentElement.scrollHeight<=innerHeight")
            report["cases"].append("overview scope, ordinary-session ratio, and desktop co-visibility")
            report["chevrons"].extend(assert_chevrons(page))

            cell = page.locator('.access-map-cell[aria-label*="memory/design.md"][aria-label*="Refactor Export"]')
            cell.click()
            expect(page.locator("#task-file-filter")).to_have_text("memory/design.md")
            expect(page.locator("#access-tasks details[open]")).to_have_count(1)
            expect(page.locator("#access-tasks details[open] summary")).to_be_focused()
            expect(page.locator(".access-map-cell[aria-pressed=true]")).to_have_count(1)
            report["cases"].append("access-to-task drill-down and focus")
            if visual_dir:
                page.screenshot(path=str(visual_dir / "marble-memory.png"), animations="disabled")

            page.locator('[data-view="skills"]').click()
            page.locator("#skill-search").fill("compact-metadata")
            expect(page.locator("#skill-rows tr")).to_have_count(1)
            expect(page.locator("#dock-skill-total")).to_have_text("2")
            expect(page.locator("#skill-models")).to_contain_text("Example Claude")
            page.locator('[data-view="improvements"]').click()
            page.locator("#outcome").select_option("helped")
            expect(page.locator(".change-row")).to_have_count(1)
            expect(page.locator("#change-inspector")).to_contain_text("Example Change 1")
            report["chevrons"].extend(assert_chevrons(page))
            if visual_dir:
                page.screenshot(path=str(visual_dir / "marble-improvements.png"), animations="disabled")
            page.locator('[data-view="memory"]').click()
            expect(page.locator("#task-file-filter")).to_have_text("memory/design.md")
            expect(page.locator(".access-map-cell[aria-pressed=true]")).to_have_count(1)
            page.locator('[data-lens="indexes"]').click()
            expect(page.locator("#indexes .index-row")).to_have_count(1)
            expect(page.locator("#task-file-filter")).to_have_text("memory/design.md")
            page.locator('[data-view="skills"]').click()
            expect(page.locator("#skill-search")).to_have_value("compact-metadata")
            report["cases"].append("cross-view selection, index disclosure, skill search and outcome selection")

            page.locator('[data-view="memory"]').click()
            page.locator('[data-lens="map"]').click()
            page.locator("#clear-access-file").click()
            expect(page.locator("#task-file-filter")).to_have_text("")
            page.locator("#access-activity").select_option("ordinary")
            expect(page.locator("#dock-memory-total")).to_have_text("5")
            page.locator("#access-kind").select_option("memory")
            expect(page.locator(".access-map-table tbody tr")).to_have_count(1)
            page.locator("#access-search").fill("no-match")
            expect(page.locator("#access-map")).to_contain_text("No Matching Files")
            page.locator("#access-search").fill("")
            page.locator("#agent").select_option("codex")
            expect(page.locator("#dock-memory-total")).to_have_text("3")
            report["cases"].append("maintenance, file-kind, empty search and agent filters")

            report["responsive_viewports"] = []
            report["tab_scroll"] = []
            profiles = json.loads((ROOT / "design-system/viewports.json").read_text())["profiles"]
            for profile in profiles:
                if profile["id"] == "desktop":
                    continue  # The full desktop workflow above already covers this viewport.
                page.set_viewport_size({"width": profile["width"], "height": profile["height"]})
                for view in ("skills", "memory", "improvements"):
                    button = page.locator(f'[data-view="{view}"]')
                    button.scroll_into_view_if_needed()
                    before = page.evaluate("scrollY")
                    button.click()
                    expect(button).to_have_attribute("aria-pressed", "true")
                    expect(page.locator(f"#{view}-view")).to_be_visible()
                    scroll = page.evaluate("({y:scrollY, maximum:Math.max(0,document.documentElement.scrollHeight-innerHeight)})")
                    expected = min(before, scroll["maximum"])
                    assert abs(scroll["y"] - expected) <= 1, (profile, view, before, scroll)
                    report["tab_scroll"].append({"viewport": profile["id"], "view": view, "before": before, "after": scroll["y"], "expected": expected})
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), profile
                    report["chevrons"].extend(assert_chevrons(page))
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), profile
                report["responsive_viewports"].append(profile["id"])
                if visual_dir:
                    page.screenshot(path=str(visual_dir / f"marble-{profile['id']}.png"), animations="disabled")
            assert not errors, errors
            report["cases"].append("docked-pane and phone tab selection preserves scroll, contained overflow, dropdown geometry and no browser errors")
            sys.path.insert(0, str(ROOT / "evaluations/design-reasoning"))
            from motion_replay import measure_transition
            report["tab_motion"] = {}
            for reduced in ("no-preference", "reduce"):
                for width, height in ((600, 760), (390, 844)):
                    motion_page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion=reduced)
                    motion_page.goto(url)
                    expect(motion_page.locator("#dock-memory-total")).to_have_text("6")
                    motion_page.evaluate('window.scrollTo(0, Math.max(1, document.querySelector(".focus-rail").getBoundingClientRect().top+scrollY - 300))')
                    button = motion_page.locator('[data-view="skills"]')
                    button.scroll_into_view_if_needed()
                    before = motion_page.evaluate("scrollY")
                    assert before > 0, (width, before)
                    outcome = measure_transition(motion_page, button.click, "#skills-view")
                    assert outcome["animated"] == (reduced == "no-preference"), (reduced, outcome)
                    scroll = motion_page.evaluate("({y:scrollY, maximum:Math.max(0,document.documentElement.scrollHeight-innerHeight)})")
                    assert abs(scroll["y"] - min(before, scroll["maximum"])) <= 1, (width, before, scroll)
                    report["tab_motion"][f"{reduced}-{width}"] = {**outcome, "scroll_before": before, "scroll_after": scroll["y"]}
                    motion_page.close()
            report["cases"].append("tab content animates in normal motion and remains immediate under reduced motion")
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    report["passed"] = True
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--browser-executable")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(exist_ok=True, parents=True)
    result = replay_marble_dashboard(args.screenshots, args.browser_executable)
    text = json.dumps(result, indent=2)
    if args.report:
        args.report.write_text(text + "\n")
    print(text)
