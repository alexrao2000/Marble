"""Observe rendered state-transition motion under normal and reduced motion."""
import argparse
import json
from pathlib import Path
import re

from viewport_profiles import load_viewport_profiles


def measure_transition(page, action, scope, *, include_descendants=False):
    """Capture new animations across rendered frames after a UI interaction."""
    page.evaluate("""({scope, includeDescendants}) => {
      const roots = [...document.querySelectorAll(scope)];
      const prior = new Set(document.getAnimations());
      const active = new Map();
      const properties = ['opacity','transform','translate','scale','rotate','clipPath',
          'filter','height','width','gridTemplateRows','gridTemplateColumns',
          'backgroundColor','color','boxShadow'];
      let frame;
      function sample() {
        for (const animation of document.getAnimations()) {
          if (prior.has(animation)) continue;
          const effect = animation.effect;
          if (!effect || !effect.getKeyframes) continue;
          const target = effect.target;
          const pseudo = effect.pseudoElement || target?.type || '';
          if (!String(pseudo).includes('view-transition') &&
              !roots.some(root => root === target ||
                (includeDescendants && target instanceof Element && root.contains(target)))) continue;
          const timing = effect.getComputedTiming();
          if (timing.iterations === Infinity || !Number.isFinite(timing.duration) || timing.duration <= 20) continue;
          const keyframes = effect.getKeyframes();
          const changing = properties.filter(property =>
            new Set(keyframes.map(keyframe => keyframe[property]).filter(value => value !== undefined)).size > 1);
          if (!changing.length) continue;
          const entry = active.get(animation) || {duration_ms: timing.duration,
              properties: changing, target: target?.id || target?.tagName || String(pseudo), frames: 0};
          entry.frames += 1;
          active.set(animation, entry);
        }
        frame = requestAnimationFrame(sample);
      }
      frame = requestAnimationFrame(sample);
      window.__marbleMotionStop = () => {
        cancelAnimationFrame(frame);
        delete window.__marbleMotionStop;
        return [...active.values()].filter(entry => entry.frames >= 2);
      };
    }""", {"scope": scope, "includeDescendants": include_descendants})
    try:
        action()
        page.wait_for_timeout(400)
    finally:
        animations = page.evaluate("() => window.__marbleMotionStop?.() || []")
    return {"animated": bool(animations), "animations": animations}


def prototype_state_motion(browser, source, brief_id, viewport):
    """Probe a meaningful selection change in each matched design brief."""
    import functools
    controls = {
        "parcel-staging": ("[data-parcel='P1']", "[data-parcel='P2']", None),
        "print-proof": ("[data-proof='P1']", "[data-proof='P2']", None),
        "stage-lighting": ("[data-control='cue']", "[data-control='cue']", ("C1", "C3")),
    }
    before, after, options = controls[brief_id]
    modes = {}
    for reduced in ("no-preference", "reduce"):
        page = browser.new_page(viewport=viewport, reduced_motion=reduced)
        try:
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(("file:", "data:", "about:")) else route.abort())
            page.goto(source.resolve().as_uri(), timeout=10000)
            if options:
                page.locator(before).select_option(options[0], timeout=2000)
                action = functools.partial(page.locator(after).select_option, options[1], timeout=2000)
            else:
                page.locator(before).click(timeout=2000)
                action = functools.partial(page.locator(after).click, timeout=2000)
            page.wait_for_timeout(400)
            modes[reduced] = measure_transition(page, action, "[data-region='workspace'], [data-region='inspector']", include_descendants=True)
        except Exception as error:
            modes[reduced] = {"error": str(error)[:500]}
        finally:
            page.close()
    return {"passed": modes["no-preference"].get("animated") is True and modes["reduce"].get("animated") is False,
            "modes": modes}


ALPHA_VIEWS = {"data": "Data", "build": "Methodologies", "results": "Runs",
               "improve": "Improve Tests", "harness": "Harness"}


def open_alpha_template(page, source, url):
    from playwright.sync_api import expect

    def override(route):
        response = route.fetch()
        token = re.search(r'<meta name="alpha-token" content="([^"]+)"', response.text())
        if not token or "__ALPHA_TOKEN__" not in source:
            raise ValueError("Missing workbench token placeholder")
        route.fulfill(response=response, body=source.replace("__ALPHA_TOKEN__", token.group(1)))

    page.route(url, override)
    page.goto(url)
    expect(page.locator("#status")).to_have_text("Ready", timeout=20000)


def alpha_tab_motion(template, url, browser_executable=None, profiles=None):
    """Check all five existing workbench view changes with real browser frames."""
    from playwright.sync_api import expect, sync_playwright
    profiles = load_viewport_profiles() if profiles is None else profiles
    source = template.read_text(encoding="utf-8")
    measurements = {}
    with sync_playwright() as p:
        launch = {"headless": True, "args": ["--no-sandbox"]}
        launch.update({"executable_path": browser_executable} if browser_executable else {"channel": "chrome"})
        browser = p.chromium.launch(**launch)
        for profile in profiles:
            modes = {}
            for reduced in ("no-preference", "reduce"):
                page = browser.new_page(viewport={"width": profile["width"], "height": profile["height"]}, reduced_motion=reduced)
                mode = {}
                try:
                    open_alpha_template(page, source, url)
                    page.locator('nav button[data-view="data"]').click()
                    for key in ("build", "results", "improve", "harness", "data"):
                        target = f"#{key}View"
                        button = page.locator(f'nav button[data-view="{key}"]')
                        outcome = measure_transition(page, button.click, target)
                        expect(page.locator(target)).to_be_visible(timeout=5000)
                        mode[ALPHA_VIEWS[key]] = outcome
                except Exception as error:
                    mode["error"] = str(error)[:500]
                finally:
                    page.close()
                modes[reduced] = mode
            measurements[profile["id"]] = modes
        browser.close()
    surfaces = {}
    for name in ALPHA_VIEWS.values():
        surfaces[name] = all(
            modes["no-preference"].get(name, {}).get("animated") is True and
            modes["reduce"].get(name, {}).get("animated") is False
            for modes in measurements.values())
    return {"passed": all(surfaces.values()), "surfaces": surfaces, "profiles": measurements}


def alpha_evidence_motion(template, url, browser_executable=None):
    """Observe the evidence panel when the user selects a different measured variant."""
    from playwright.sync_api import expect, sync_playwright
    source = template.read_text(encoding="utf-8")
    profiles = [profile for profile in load_viewport_profiles() if profile["id"] in ("desktop", "agent-pane", "phone")]
    evidence = {}
    with sync_playwright() as p:
        launch = {"headless": True, "args": ["--no-sandbox"]}
        launch.update({"executable_path": browser_executable} if browser_executable else {"channel": "chrome"})
        browser = p.chromium.launch(**launch)
        for profile in profiles:
            modes = {}
            for reduced in ("no-preference", "reduce"):
                page = browser.new_page(viewport={"width": profile["width"], "height": profile["height"]}, reduced_motion=reduced)
                try:
                    open_alpha_template(page, source, url)
                    page.locator('nav button[data-view="harness"]').click()
                    expect(page.locator("#harnessRecipe input")).to_have_count(5, timeout=20000)
                    expect(page.locator("#harnessAdapter")).to_have_value("support")
                    page.locator("#harnessTrusted").check()
                    page.locator("#harnessRun").click()
                    expect(page.locator("#harnessResults tbody tr")).to_have_count(5, timeout=30000)
                    page.wait_for_timeout(400)
                    variant = page.locator('#harnessResults tbody tr:not([data-selected="true"]) button').first
                    # Either the evidence surface or its replaced content may carry the transition.
                    modes[reduced] = measure_transition(page, variant.click, "#harnessDetail", include_descendants=True)
                except Exception as error:
                    modes[reduced] = {"error": str(error)[:500]}
                finally:
                    page.close()
            evidence[profile["id"]] = modes
        browser.close()
    return {"passed": all(modes["no-preference"].get("animated") is True and modes["reduce"].get("animated") is False
                          for modes in evidence.values()), "profiles": evidence}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--url", required=True)
    parser.add_argument("--browser-executable")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--evidence-selection", action="store_true", help="Measure a selected evidence panel rather than switching workbench views")
    args = parser.parse_args()
    probe = alpha_evidence_motion if args.evidence_selection else alpha_tab_motion
    result = probe(args.template, args.url, args.browser_executable)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2))
    summary = {"passed": result["passed"], "profiles": result["profiles"]} if args.evidence_selection else {"passed": result["passed"], "surfaces": result["surfaces"]}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
