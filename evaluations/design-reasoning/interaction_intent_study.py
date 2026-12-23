"""Matched native-agent ablation of general versus explicit interaction guidance."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import random
import shutil
import tempfile

from run import MODELS
from self_critique import invoke, local_request, write_json

FIXTURES = Path(__file__).with_name('interaction-fixtures')
CONDITIONS = {
    'control': '',
    'general': 'Start with the control’s native behavior. Keep the implementation focused on the requested outcome. Add behavior only when it directly serves a concrete intended user action. Preserve unrelated working state.',
    'explicit': 'Start with the control’s native behavior. Keep the implementation focused on the requested outcome. Add behavior only when it directly serves a concrete intended user action. Preserve unrelated working state. Selecting an ordinary tab changes its working view in place. Preserve the user’s document position and access to the tab control. Reserve deliberate page scrolling for explicit navigation to a section or anchor.',
    'general-audit': 'Start with the control’s native behavior. Keep the implementation focused on the requested outcome. For every existing or proposed non-native behavior in the affected interaction, ask what concrete intended user action it serves. Remove effects with no sufficient justification, including inherited ones, and preserve unrelated working state.',
}
TASKS = {
    'dispatch': 'The existing three dispatch queue cards are currently static. Make them switch between the matching detail views, with a clear selected state, brief state-change motion and accessible controls. Support bookmarking a selected queue using the URL. On a narrow phone or coding-agent pane, make the selected view easy to identify. Keep the existing shift note, queue data, audit-log link and IDs functional.',
    'research': 'Add Samples as a third view in the existing notebook view group, using the sample data from the script. Give its control id closed-tab, data-view closed, and its panel id closed-panel so the integration can address them. Make switching views feel smooth and apparent on desktop, phone and narrow coding-agent panes, including a brief state-change transition. Keep the existing working note, observations, photographs, sample-log link and IDs functional.',
    'dispatch-repair': 'Review the existing dispatch queue switching on desktop, narrow coding-agent panes, and phones. Polish the interaction, streamline its behavior where useful, and add a brief state-change transition. Fix issues you identify in the existing implementation. Keep the selected queue bookmarkable and preserve the note, data, audit-log link and existing IDs.',
}
INSTRUCTIONS = 'This is an isolated synthetic coding task. Only use the supplied workspace files and this request; do not consult any other project, user memory, global skills or external instructions. Edit index.html directly and keep it self-contained. We will run an independent browser replay; finish the implementation and briefly report the change.'
VIEWS = ('review', 'closed', 'active')
PROFILES = {'desktop': (1280, 900), 'narrow': (600, 760), 'phone': (390, 844)}


def run_one(fixture, agent, condition, out, timeout, executable=None):
    destination = out / fixture / agent / condition
    destination.mkdir(parents=True, exist_ok=True)
    if (destination / 'result.json').exists():
        return json.loads((destination / 'result.json').read_text())
    prompt = '\n\n'.join(filter(None, [INSTRUCTIONS, CONDITIONS[condition], TASKS[fixture]]))
    (destination / 'prompt.txt').write_text(prompt)
    with tempfile.TemporaryDirectory(prefix='marble-interaction-intent-') as folder:
        workspace = Path(folder)
        source = workspace / 'index.html'
        shutil.copy2(FIXTURES / f'{fixture}.html', source)
        result = invoke(agent, workspace, prompt, destination, timeout, skills=False, executable=executable)
        result.update(fixture=fixture, condition=condition, changed=source.read_bytes() != (FIXTURES / f'{fixture}.html').read_bytes())
        shutil.copy2(source, destination / 'index.html')
    write_json(destination / 'result.json', result)
    return result


def verify(browser, source, fixture):
    measurements = []
    profiles = [(profile, width, height, motion) for profile, (width, height) in PROFILES.items()
                for motion in ('no-preference', 'reduce')]
    for profile, width, height, motion in profiles:
        page = browser.new_page(viewport={'width': width, 'height': height}, reduced_motion=motion)
        page.route('**/*', lambda route: local_request(route, source.parent))
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        result = {'profile': profile, 'motion': motion, 'transitions': [], 'anchor_works': False,
                  'note_preserved': False, 'overflow': None, 'bookmark_works': not fixture.startswith('dispatch')}
        try:
            page.goto(source.resolve().as_uri())
            page.locator('#note').fill('Keep this draft')
            for view in VIEWS:
                tab = page.locator(f'#{view}-tab')
                tab.evaluate('(el) => el.scrollIntoView({block:"center", behavior:"instant"})', timeout=3000)
                page.wait_for_timeout(100)
                before = page.evaluate('scrollY')
                original_url = page.url
                tab.click(timeout=3000)
                page.wait_for_timeout(450)
                scroll = page.evaluate('({y: scrollY, max: Math.max(0, document.documentElement.scrollHeight-innerHeight)})')
                expected = min(before, scroll['max'])
                selected = tab.get_attribute('aria-selected') or tab.get_attribute('aria-pressed') or tab.get_attribute('aria-current')
                panels = {name: page.locator(f'#{name}-panel').is_visible() for name in VIEWS}
                tab_in_view = tab.evaluate('(el)=>{const r=el.getBoundingClientRect();return r.top>=-1&&r.bottom<=innerHeight+1}')
                result['transitions'].append({
                    'view': view,
                    'before': before,
                    'after': scroll['y'],
                    'delta': round(scroll['y'] - expected, 1),
                    'active': selected == 'true' and panels[view] and sum(panels.values()) == 1,
                    'tab_visible': tab_in_view,
                })
                if fixture.startswith('dispatch') and view == 'review' and page.url != original_url:
                    bookmark = browser.new_page(viewport={'width': width, 'height': height})
                    try:
                        bookmark.route('**/*', lambda route: local_request(route, source.parent))
                        bookmark.goto(page.url)
                        result['bookmark_works'] = bookmark.locator('#review-panel').is_visible() and not bookmark.locator('#active-panel').is_visible()
                    finally:
                        bookmark.close()
            result['note_preserved'] = page.locator('#note').input_value() == 'Keep this draft'
            result['overflow'] = page.evaluate('document.documentElement.scrollWidth-innerWidth')
            link = page.locator('#audit-link')
            link.evaluate('(el) => el.scrollIntoView({block:"center", behavior:"instant"})')
            before_anchor = page.evaluate('scrollY')
            link.click(timeout=3000)
            page.wait_for_timeout(450)
            anchor = page.locator('#audit h2').evaluate('(el)=>{const r=el.getBoundingClientRect();return {top:r.top,bottom:r.bottom,y:scrollY}}')
            result['anchor_works'] = anchor['y'] - before_anchor > 100 and anchor['top'] >= -1 and anchor['bottom'] <= height + 1
            result['anchor_delta'] = anchor['y'] - before_anchor
        except Exception as error:
            result['error'] = str(error)
        finally:
            result['page_errors'] = errors
            page.close()
        measurements.append(result)
    functional = all(
        len(item['transitions']) == len(VIEWS)
        and all(transition['active'] for transition in item['transitions'])
        and item['note_preserved'] and item['anchor_works'] and item['bookmark_works']
        and item['overflow'] is not None and item['overflow'] <= 1
        and not item['page_errors']
        for item in measurements
    )
    stable = all(
        len(item['transitions']) == len(VIEWS)
        and all(abs(transition['delta']) <= 1 and transition['tab_visible'] for transition in item['transitions'])
        for item in measurements
    )
    # Code signals are diagnostic; the runtime checks determine compliance.
    source_text = source.read_text()
    navigation_calls = dict.fromkeys(('scrollIntoView', 'scrollTo', 'scrollBy', 'location.hash', '.focus('), 0)
    for call in navigation_calls:
        navigation_calls[call] = source_text.count(call)
    return {'functional': functional, 'stable': stable, 'passed': functional and stable, 'profiles': measurements, 'navigation_calls': navigation_calls}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--timeout', type=int, default=120)
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--agent', choices=tuple(MODELS), action='append')
    parser.add_argument('--fixture', choices=tuple(TASKS), action='append')
    parser.add_argument('--condition', choices=tuple(CONDITIONS), action='append')
    parser.add_argument('--claude-executable', type=Path)
    parser.add_argument('--browser-executable')
    parser.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    conditions = args.condition or ('control', 'general', 'explicit')
    jobs = [(fixture, agent, condition)
            for fixture in (args.fixture or TASKS)
            for agent in (args.agent or MODELS)
            for condition in conditions]
    random.Random(42).shuffle(jobs)
    if not args.verify_only:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {}
            for job in jobs:
                executable = args.claude_executable if job[1] == 'claude' else None
                futures[pool.submit(run_one, *job, output, args.timeout, executable)] = job
            for future in as_completed(futures):
                result = future.result()
                print(result['fixture'], result['agent'], result['condition'], result['status'], result['seconds'], flush=True)
    from playwright.sync_api import sync_playwright
    results = []
    with sync_playwright() as playwright:
        launch = {'headless': True, 'args': ['--no-sandbox']}
        launch.update({'executable_path': args.browser_executable} if args.browser_executable else {'channel': 'chrome'})
        browser = playwright.chromium.launch(**launch)
        for fixture, agent, condition in jobs:
            directory = output / fixture / agent / condition
            if not (directory / 'result.json').exists():
                continue
            result = json.loads((directory / 'result.json').read_text())
            result['browser'] = verify(browser, directory / 'index.html', fixture)
            write_json(directory / 'browser-result.json', result['browser'])
            results.append(result)
            print(fixture, agent, condition, 'functional', result['browser']['functional'], 'scroll stable', result['browser']['stable'], flush=True)
        browser.close()
    write_json(output / 'results.json', results)


if __name__ == '__main__':
    main()
