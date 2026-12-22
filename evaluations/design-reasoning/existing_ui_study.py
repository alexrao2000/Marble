"""Exercise a focused edit of an existing UI using native skill discovery."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import time
import uuid

from run import ROOT, MODELS, command
from self_critique import native_metadata, local_request
from viewport_profiles import load_viewport_profiles
from skill_study import skill_activations, claude_events, codex_events
from marble_access import observed_paths, shell_paths

FIXTURE = Path(__file__).with_name("existing-ui.html")
SKILLS = ("marble-ui", "compact-metadata", "aligned-dropdowns")
MEMORY = "feedback_ui_edit.md"
PROMPT = "The filter settings push the run results down when I open them. Make this interaction less disruptive. Keep the existing filter, reset and sidebar collapse workflows working. Retain the existing element IDs, data and visual identity. Edit index.html only."
GUIDANCE = """Use only the supplied workspace files. For UI work, including focused edits to an existing interface, use the marble-ui skill if installed. Read design-system/README.md and relevant indexed UI feedback from memory/MEMORY.md. Load applicable specialist skills before changing the interface. Do not access other projects, personal state, the internet, or install dependencies.
"""


def responses(stream):
    for line in stream.read_text().splitlines():
        try:
            yield json.loads(line)
        except ValueError:
            continue


def capture_trace(agent, session, stream):
    if agent == "claude":
        paths = (Path.home() / ".claude/projects").glob(f"*/{session}.jsonl")
    else:
        session = next((row.get("thread_id") for row in responses(stream) if row.get("type") == "thread.started"), None)
        paths = (Path.home() / ".codex/sessions").glob(f"*/*/*/*{session}.jsonl") if session else ()
    return next(iter(paths), None)


def memory_read(agent, stream, workspace, memory_name=MEMORY):
    """Require successful native read evidence for the supplied memory entry."""
    pending = set()
    for row in responses(stream):
        if agent == "claude":
            for block in row.get("message", {}).get("content", []):
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    paths, _ = observed_paths({"tool_name": block.get("name"), "tool_input": block.get("input"), "cwd": str(workspace)})
                    if any(path.name == memory_name for path in paths):
                        pending.add(block.get("id"))
                if block.get("type") == "tool_result" and block.get("tool_use_id") in pending and not block.get("is_error"):
                    return True
        elif row.get("type") == "item.completed":
            item = row.get("item", {})
            if item.get("type") == "command_execution" and item.get("exit_code") == 0:
                command_text = item.get("command", "")
                try:
                    args = shlex.split(command_text)
                except ValueError:
                    continue
                if len(args) == 3 and Path(args[0]).name in ("sh", "bash", "zsh") and args[1] in ("-c", "-lc"):
                    command_text = args[2]
                if any(path.name == memory_name for path in shell_paths(command_text, workspace)):
                    return True
    return False


def browser_checks(source):
    from playwright.sync_api import sync_playwright
    reports = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        for profile in load_viewport_profiles():
            page = browser.new_page(viewport={"width": profile["width"], "height": profile["height"]}, reduced_motion="reduce")
            report = {}
            try:
                page.route("**/*", lambda route: local_request(route, source.parent))
                page.goto(source.resolve().as_uri())
                result = page.locator("#results")
                sidebar = page.locator("#sidebar")
                toggle = page.locator("#filter-toggle")
                panel = page.locator("#filter-panel")
                status = page.locator("#run-status")
                header = page.locator("#workspace header")
                initial = result.bounding_box()
                sidebar_width = sidebar.bounding_box()["width"]
                report["initially_hidden"] = not panel.is_visible()
                toggle.click(timeout=2000)
                panel.wait_for(state="visible", timeout=2000)
                opened = result.bounding_box()
                bounds = panel.bounding_box()
                report["overlay_in_viewport"] = (bounds["x"] >= -1 and bounds["y"] >= -1 and
                                                 bounds["x"] + bounds["width"] <= profile["width"] + 1 and
                                                 bounds["y"] + bounds["height"] <= profile["height"] + 1)
                status.select_option("failed", timeout=2000)
                filtered = result.bounding_box()
                report["filtered_rows"] = page.locator("#runs li").all_inner_texts()
                report["filter_active_summary"] = "Failed" in header.inner_text()
                page.locator("#clear").click(timeout=2000)
                report["reset_rows"] = page.locator("#runs li").count()
                report["filter_reset_summary"] = "All Runs" in header.inner_text()
                page.keyboard.press("Escape")
                report["escape_dismissed"] = not panel.is_visible()
                report["focus_restored"] = toggle.evaluate("element => document.activeElement === element")
                if panel.is_visible():
                    toggle.click(timeout=2000)
                report["closed_after_dismissal"] = not panel.is_visible()
                closed = result.bounding_box()
                report["temporary_disclosure_shift_px"] = max(abs(bounds[key] - initial[key]) for bounds in (opened, filtered, closed) for key in ("x", "y", "width"))
                page.locator("#sidebar-toggle").click(timeout=2000)
                collapsed = result.bounding_box()
                report["sidebar_width_reduction_px"] = sidebar_width - sidebar.bounding_box()["width"]
                report["workspace_width_gain_px"] = collapsed["width"] - closed["width"]
                page.locator("#sidebar-toggle").click(timeout=2000)
                report["sidebar_restored"] = abs(sidebar.bounding_box()["width"] - sidebar_width) <= 1
                report["overflow_px"] = page.evaluate("Math.max(0, document.documentElement.scrollWidth - innerWidth)")
                report["passed"] = (len(report["filtered_rows"]) == 1 and "Package" in report["filtered_rows"][0] and
                                    report["reset_rows"] == 3 and report["filter_active_summary"] and report["filter_reset_summary"] and
                                    report["initially_hidden"] and report["closed_after_dismissal"] and
                                    report["overlay_in_viewport"] and report["focus_restored"] and
                                    report["escape_dismissed"] and report["temporary_disclosure_shift_px"] <= 1 and
                                    report["sidebar_width_reduction_px"] > 0 and report["workspace_width_gain_px"] > 0 and
                                    report["sidebar_restored"] and report["overflow_px"] == 0)
            except Exception as exc:
                report.update(passed=False, error=str(exc))
            finally:
                page.close()
            reports[profile["id"]] = report
        browser.close()
    return reports


def study(agent, output, snapshot, timeout):
    run = output / agent
    if (run / "result.json").exists():
        return json.loads((run / "result.json").read_text())
    run.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="marble-existing-ui-") as folder:
        workspace = Path(folder)
        shutil.copytree(snapshot / "design-system", workspace / "design-system")
        shutil.copytree(snapshot / "skills", workspace / (".claude" if agent == "claude" else ".agents") / "skills")
        shutil.copytree(snapshot / "memory", workspace / "memory")
        shutil.copy2(snapshot / "index.html", workspace / "index.html")
        guidance = (snapshot / "guidance.txt").read_text() if (snapshot / "guidance.txt").exists() else GUIDANCE
        prompt = (snapshot / "prompt.txt").read_text() if (snapshot / "prompt.txt").exists() else PROMPT
        (workspace / ("CLAUDE.md" if agent == "claude" else "AGENTS.md")).write_text(guidance)
        session = str(uuid.uuid4()) if agent == "claude" else None
        cmd = command(agent, workspace, skills=True, session_id=session)
        if agent == "codex":
            cmd[cmd.index("project_doc_max_bytes=0")] = "project_doc_max_bytes=8192"
        stream = run / "native-output.jsonl"
        started = time.monotonic()
        try:
            with stream.open("wb") as stdout, (run / "stderr.log").open("wb") as stderr:
                process = subprocess.run(cmd, cwd=workspace, input=prompt.encode(), stdout=stdout, stderr=stderr, timeout=timeout)
            status = "completed" if process.returncode == 0 else "failed"
        except subprocess.TimeoutExpired:
            status = "timeout"
        result = {"agent": agent, "status": status, "seconds": round(time.monotonic() - started, 1),
                  **native_metadata(agent, stream), "memory_read": memory_read(agent, stream, workspace)}
        trace = capture_trace(agent, session, stream)
        if trace:
            shutil.copy2(trace, run / "native-transcript.jsonl")
            events = claude_events if agent == "claude" else codex_events
            result["skill_activations"] = [{"skill": item["skill"], "method": item["method"], "model": item.get("model")}
                                           for item in skill_activations(list(events(trace))) if item["skill"] in SKILLS]
        else:
            result["skill_activations"] = None
        shutil.copy2(workspace / "index.html", run / "index.html")
    result["browser"] = browser_checks(run / "index.html")
    result["passed"] = (status == "completed" and result["memory_read"] and
                        set(SKILLS) <= {item["skill"] for item in (result["skill_activations"] or [])} and
                        all(profile["passed"] for profile in result["browser"].values()))
    (run / "result.json").write_text(json.dumps(result, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--agent", choices=tuple(MODELS), action="append")
    parser.add_argument("--timeout", default=300, type=int)
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    snapshot = output / "snapshot"
    if not snapshot.exists():
        shutil.copytree(ROOT / "design-system", snapshot / "design-system")
        for name in SKILLS:
            shutil.copytree(ROOT / "skills" / name, snapshot / "skills" / name)
        (snapshot / "memory").mkdir()
        (snapshot / "memory/MEMORY.md").write_text(f"- [{MEMORY}]({MEMORY}) — Filter summaries and UI edits.\n")
        (snapshot / "memory" / MEMORY).write_text("Keep the active run status visible beside the filter control even when the settings are hidden. The unfiltered state reads All Runs and the failure filter reads Failed.\n")
        shutil.copy2(FIXTURE, snapshot / "index.html")
        (snapshot / "guidance.txt").write_text(GUIDANCE)
        (snapshot / "prompt.txt").write_text(PROMPT)
    baseline = browser_checks(snapshot / "index.html")
    agents = args.agent or list(MODELS)
    with ThreadPoolExecutor(max_workers=len(agents)) as pool:
        results = list(pool.map(lambda agent: study(agent, output, snapshot, args.timeout), agents))
    (output / "results.json").write_text(json.dumps({"baseline": baseline, "results": results}, indent=2))
    print(json.dumps({"baseline": baseline, "results": results}, indent=2))


if __name__ == "__main__":
    main()
