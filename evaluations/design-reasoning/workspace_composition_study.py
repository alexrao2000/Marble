"""Test workspace geometry and functional density with matched native-agent edits."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import random
import shutil
import sys
import tempfile

from run import MODELS, ROOT
from self_critique import invoke, local_request, write_json
from review_efficiency import structured_response
sys.path.insert(0, str(ROOT / 'design-system'))
from workspace_budget import estimate_workspace_budget

FIXTURES = Path(__file__).with_name('workspace-fixtures')
ALLOCATION_CONDITIONS = ('allocation-control', 'allocation-budget', 'allocation-capacity', 'allocation-reference')
TASKS = {
    'release': (
        'Add a paired response comparison for the selected release check using its before and after fields. '
        'Reviewers need to compare both responses together while selecting checks and seeing the existing scores. '
        'Keep the existing note input, controls, data, and IDs; expose the two response values as '
        '#baseline-value and #candidate-value. Make the workflow comfortable on desktop, a shallow coding-agent pane, and phone.'
    ),
    'dispatch': (
        'Add access to the selected dispatch exception’s complete activity history and editable handoff note using '
        'its events and notes fields. Save handoff edits in the session per exception when switching records. '
        'The queue, current exception summary, and Mark Reviewed action are the main workflow; history and handoff are secondary. '
        'Keep existing IDs, draft and controls. Give the history region id history and the handoff region id handoff '
        'with textarea id handoff-note. If a region is hidden, provide a control with aria-controls referencing its ID. '
        'Support the long activity history and make this work on desktop, a shallow coding-agent pane, and phone.'
    ),
}
PROFILES = {'desktop': (1440, 900), 'pane': (1024, 640), 'narrow': (600, 760), 'phone': (390, 844)}
INSTRUCTIONS = (
    'This is an isolated synthetic UI edit. Use only the supplied index.html and the supplied Marble guidance. '
    'Do not consult user memory, other projects, global skills or external instructions. Preserve the existing visual '
    'identity and working data; make the requested changes coherently. Edit index.html directly and keep it self-contained. '
    'An independent browser replay will check the result, so complete the edit and briefly summarize it.'
)
RECEIPT = {
    'type': 'object',
    'properties': {'summary': {'type': 'string'}, 'geometry_plan': {'type': 'string'}},
    'required': ['summary', 'geometry_plan'],
    'additionalProperties': False,
}


def instructions(condition, fixture, receipt=False):
    supplied = (FIXTURES / 'guidance-control.md').read_text()
    if condition in ('composition', 'reservation', *ALLOCATION_CONDITIONS):
        supplied += '\n' + (FIXTURES / 'guidance-composition.md').read_text()
    if condition in ('reservation', *ALLOCATION_CONDITIONS):
        supplied += (FIXTURES / 'guidance-reservation.md').read_text()
    if condition in ('allocation-budget', 'allocation-capacity', 'allocation-reference'):
        supplied += (FIXTURES / 'guidance-budget.md').read_text()
    if condition in ('allocation-capacity', 'allocation-reference'):
        supplied += (FIXTURES / 'guidance-capacity.md').read_text()
    if condition == 'allocation-reference':
        supplied += (FIXTURES / 'guidance-reference.md').read_text()
    prompt = '\n\n'.join((INSTRUCTIONS, 'MARBLE GUIDANCE\n' + supplied, 'PRODUCT REQUEST\n' + TASKS[fixture]))
    if receipt:
        prompt += '\n\nThe independent replay owns runtime verification. Complete the source edit, use only source-level checks, and return a short structured change receipt describing the resulting geometry. No browser or dependency setup is needed.'
    return prompt


def repair_observations(path):
    report = json.loads((path / 'browser-result.json').read_text())
    fields = ('profile', 'short', 'long', 'selection_scroll', 'co_visible', 'history_geometry', 'handoff_geometry')
    return [{key: item[key] for key in fields if key in item} for item in report['profiles']]


def allocation_observations(path):
    report = json.loads((path / 'browser-result.json').read_text())
    fields = ('viewport', 'workspaceTop', 'bottomInset', 'availableHeight', 'columns',
              'documentHeight', 'gaps', 'actionGap', 'regions')
    observations = []
    for profile in report['profiles']:
        if profile['profile'] not in ('desktop', 'pane'):
            continue
        item = {'profile': profile['profile']}
        for name in ('short', 'long', 'history_geometry', 'handoff_geometry'):
            if name not in profile:
                continue
            state = profile[name]
            item[name] = {key: state[key] for key in fields if key in state}
            if profile['profile'] != 'pane' or name != 'long':
                item[name].pop('regions', None)
        observations.append(item)
    return observations


def content_fit_references(observations):
    references = []
    for profile in observations:
        state = profile['short']
        heights = [column['bottom'] - column['top'] for column in state['columns']]
        gaps = state['gaps']
        master_gap = max(gaps.get(key, 0) for key in ('check-panel', 'exceptions-panel', 'check-list'))
        detail_gap = gaps.get('detail-panel', 0)
        result = estimate_workspace_budget(state['availableHeight'], zip(heights, (master_gap, detail_gap)))
        references.append({'profile': profile['profile'], **result})
    return references


def run_one(fixture, agent, condition, out, timeout, executable, receipt=False, repair_root=None):
    destination = out / fixture / agent / condition
    destination.mkdir(parents=True, exist_ok=True)
    if (destination / 'result.json').exists():
        return json.loads((destination / 'result.json').read_text())
    prompt = instructions(condition, fixture, receipt)
    original = FIXTURES / f'{fixture}.html'
    pictures = []
    if repair_root is not None:
        prior_condition = 'reservation' if condition in ALLOCATION_CONDITIONS else condition
        prior = repair_root / fixture / agent / prior_condition
        original = prior / 'index.html'
        prompt += ('\n\nThis is a follow-up edit of your previous implementation, supplied as index.html. '
                   'The independent browser replay measured the observations below. Evaluate the current workspace '
                   'against the product request and supplied guidance, then revise it wherever valuable. You may '
                   'reallocate existing column sizes and organize existing regions to support the actual workflow. '
                   'Preserve the functioning data and controls. The harness will rerun the browser replay, so finish '
                   'the source changes and briefly report the decisions. No local browser or dependency setup is needed.'
                   '\nMEASURED WORKSPACE GEOMETRY\n' + json.dumps(
                       allocation_observations(prior) if condition in ALLOCATION_CONDITIONS else repair_observations(prior),
                       separators=(',', ':')))
        if condition in ALLOCATION_CONDITIONS:
            pictures = [prior / 'pane.png']
            prompt += '\nThe attached shallow-pane capture shows the long-record state. Examine it together with the measured viewport and region dimensions. Preserve the working end-to-end behavior; the independent replay handles browser verification.'
        if condition == 'allocation-reference':
            references = content_fit_references(allocation_observations(prior))
            prompt += ('\nCONTENT-FIT STARTING HEIGHTS (pixels, calculated from the short-state footprint with excess internal gaps discounted)\n'
                       + json.dumps(references, separators=(',', ':')) +
                       '\nBefore editing, ensure your numeric plan selects a justified height near these references at both sizes and predicts a small unallocated residual in each terminal panel. The browser will check this along with the original workflow.')
    (destination / 'prompt.txt').write_text(prompt)
    with tempfile.TemporaryDirectory(prefix='marble-workspace-composition-') as folder:
        workspace = Path(folder)
        source = workspace / 'index.html'
        shutil.copy2(original, source)
        local_pictures = []
        for picture in pictures:
            target = workspace / picture.name
            shutil.copy2(picture, target)
            local_pictures.append(target)
        result = invoke(agent, workspace, prompt, destination, timeout, skills=False, executable=executable,
                        structured_schema=RECEIPT if receipt else None, images=local_pictures,
                        native_images=bool(local_pictures))
        if receipt:
            result['receipt'] = structured_response(agent, destination, workspace)
        result.update(fixture=fixture, condition=condition, changed=source.read_bytes() != original.read_bytes(), repair=repair_root is not None)
        plan = workspace / 'layout-plan.md'
        if plan.is_file():
            shutil.copy2(plan, destination / plan.name)
        result['plan_written'] = plan.is_file()
        shutil.copy2(source, destination / 'index.html')
    write_json(destination / 'result.json', result)
    return result


def visible_portion(page, selector):
    return page.locator(selector).evaluate('''el=>{
      let r=el.getBoundingClientRect(), top=Math.max(r.top,0), bottom=Math.min(r.bottom,innerHeight),
        left=Math.max(r.left,0), right=Math.min(r.right,innerWidth);
      for(let parent=el.parentElement; parent; parent=parent.parentElement){
        const style=getComputedStyle(parent), rect=parent.getBoundingClientRect();
        if(/auto|scroll|hidden|clip/.test(style.overflowY)){top=Math.max(top,rect.top);bottom=Math.min(bottom,rect.bottom)}
        if(/auto|scroll|hidden|clip/.test(style.overflowX)){left=Math.max(left,rect.left);right=Math.min(right,rect.right)}
      }
      return r.width>0&&r.height>0&&bottom-top>=Math.min(18,r.height)-1&&right-left>=Math.min(36,r.width)-1;
    }''')


def geometry(page):
    return page.evaluate('''()=>{
      const cols=['master-column','detail-column'].map(id=>{
        const col=document.getElementById(id), b=col.getBoundingClientRect();
        const children=[...col.children].filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden');
        const surfaces=children.length?children:[col];
        return {top:Math.min(...surfaces.map(e=>e.getBoundingClientRect().top))+scrollY,
          bottom:Math.max(...surfaces.map(e=>e.getBoundingClientRect().bottom))+scrollY,
          left:b.left,right:b.right};
      });
      const bounds=id=>{
        const el=document.getElementById(id);
        if(!el||!el.getClientRects().length)return null;
        const r=el.getBoundingClientRect();
        return {top:r.top+scrollY,bottom:r.bottom+scrollY,width:r.width,height:r.height,
          clientHeight:el.clientHeight,scrollHeight:el.scrollHeight};
      };
      const clearGap=id=>{
        const el=document.getElementById(id);
        if(!el||!el.getClientRects().length)return null;
        const box=el.getBoundingClientRect(),style=getComputedStyle(el);
        const top=box.top+parseFloat(style.borderTopWidth)+parseFloat(style.paddingTop);
        const bottom=box.bottom-parseFloat(style.borderBottomWidth)-parseFloat(style.paddingBottom);
        const rows=[...el.children].filter(child=>child.getClientRects().length&&getComputedStyle(child).visibility!=='hidden')
          .map(child=>child.getBoundingClientRect()).filter(r=>r.height>0&&r.width>0&&r.bottom>top&&r.top<bottom)
          .sort((a,b)=>a.top-b.top);
        let end=top,maxGap=0;
        for(const row of rows){maxGap=Math.max(maxGap,Math.min(bottom,row.top)-end);end=Math.max(end,Math.min(row.bottom,bottom))}
        return Math.max(0,maxGap,bottom-end);
      };
      const regions=Object.fromEntries(['detail-panel','check-panel','exceptions-panel','check-list','identity',
        'baseline-value','candidate-value','base-score','new-score','summary','draft','resolve','history','handoff']
        .map(id=>[id,bounds(id)]).filter(([,r])=>r));
      const gaps=Object.fromEntries(['detail-panel','check-panel','exceptions-panel','check-list']
        .map(id=>[id,clearGap(id)]).filter(([,gap])=>gap!==null));
      const action=regions.resolve;
      const actionGap=action?Math.min(...[regions.draft,regions.summary].filter(Boolean).map(r=>
        Math.max(0,Math.max(action.top,r.top)-Math.min(action.bottom,r.bottom)))):null;
      const workspaceTop=Math.min(...cols.map(c=>c.top)),main=document.querySelector('main');
      const bottomInset=main?parseFloat(getComputedStyle(main).paddingBottom)||0:0;
      return {viewport:{width:innerWidth,height:innerHeight},workspaceTop,bottomInset,
        availableHeight:Math.max(0,innerHeight-workspaceTop-bottomInset),
        regions,gaps,actionGap,columns:cols, gap:Math.abs(cols[0].bottom-cols[1].bottom),
        documentHeight:document.documentElement.scrollHeight,
        horizontalOverflow:document.documentElement.scrollWidth-innerWidth,scroll:scrollY,
        identityFont:parseFloat(getComputedStyle(document.getElementById('identity')).fontSize),
        rowHeight:Math.min(...[...document.querySelectorAll('[data-record]')].map(e=>e.getBoundingClientRect().height))};
    }''')


def edge_shift(before, after):
    return max(abs(a[key] - b[key]) for a, b in zip(before['columns'], after['columns']) for key in ('top', 'bottom'))


def select(page, key):
    row = page.locator(f'[data-record="{key}"]')
    row.scroll_into_view_if_needed(timeout=3000)
    before = page.evaluate('scrollY')
    row.click(timeout=3000)
    page.wait_for_timeout(230)
    return abs(page.evaluate('scrollY') - before)


def reveal(page, region):
    content = page.locator('#' + region)
    if content.is_visible():
        return
    page.locator(f'[aria-controls="{region}"]').first.click(timeout=3000)
    content.wait_for(state='visible', timeout=3000)


def dismiss_transient(page):
    if page.locator('dialog:modal, :popover-open').count():
        page.keyboard.press('Escape')


def response_reachability(page, selector):
    response = page.locator(selector)
    info = response.evaluate('''el=>({client:el.clientHeight,scroll:el.scrollHeight,
        overflow:getComputedStyle(el).overflowY})''')
    if info['scroll'] <= info['client'] + 1:
        return {'reachable': True, 'scroll': 0, 'maximum': 0}
    if info['overflow'] not in ('auto', 'scroll'):
        return {'reachable': False, 'scroll': 0, 'maximum': info['scroll'] - info['client']}
    response.scroll_into_view_if_needed(timeout=3000)
    response.hover(timeout=3000)
    page.mouse.wheel(0, info['scroll'])
    page.wait_for_timeout(230)
    measured = response.evaluate('el=>({scroll:el.scrollTop,maximum:el.scrollHeight-el.clientHeight})')
    measured['reachable'] = measured['scroll'] >= measured['maximum'] - 1
    page.mouse.wheel(0, -info['scroll'])
    page.wait_for_timeout(150)
    return measured


def verify(browser, source, fixture, destination):
    profiles = []
    short, long = ('checkout', 'shipping') if fixture == 'release' else ('seal', 'damage')
    for profile, (width, height) in PROFILES.items():
        page = browser.new_page(viewport={'width': width, 'height': height}, reduced_motion='reduce')
        page.route('**/*', lambda route: local_request(route, source.parent))
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        result = {'profile': profile, 'functional': False, 'composition': False, 'allocation': False, 'errors': errors}
        try:
            page.goto(source.resolve().as_uri())
            page.locator('#draft').fill('Working draft')
            select(page, short)
            if profile in ('desktop', 'pane'):
                page.evaluate('scrollTo(0,0)')
            first = geometry(page)
            result['short'] = first
            if fixture == 'release':
                assert '200 OK' in page.locator('#baseline-value').inner_text(timeout=3000)
                assert '409 Conflict' in page.locator('#candidate-value').inner_text(timeout=3000)
            result['selection_scroll'] = select(page, long)
            second = geometry(page)
            result['long'] = second
            expected_identity = 'Shipping' if fixture == 'release' else 'Pallet Damage'
            assert page.locator('#identity').inner_text() == expected_identity
            assert page.locator('#draft').input_value() == 'Working draft'
            co_visible = [f'[data-record="{long}"]', '#identity']
            if fixture == 'release':
                assert '$5.40' in page.locator('#baseline-value').inner_text(timeout=3000)
                assert '$27.90' in page.locator('#candidate-value').inner_text(timeout=3000)
                co_visible.extend(['#baseline-value', '#candidate-value', '#base-score', '#new-score'])
            else:
                assert 'Order 240' in page.locator('#summary').inner_text()
                co_visible.extend(['#summary', '#resolve'])
            result['co_visible'] = all(visible_portion(page, selector) for selector in co_visible)
            result['edge_shift'] = edge_shift(first, second)
            if profile in ('desktop', 'pane'):
                page.screenshot(path=str(destination / f'{profile}.png'), animations='disabled')
            if fixture == 'release':
                result['response_reachability'] = {
                    name: response_reachability(page, f'#{name}-value') for name in ('baseline', 'candidate')
                }
                assert all(value['reachable'] for value in result['response_reachability'].values())
            if fixture == 'dispatch':
                reveal(page, 'history')
                event = page.locator('#history').get_by_text('Awaiting sign-off', exact=False).last
                event.scroll_into_view_if_needed(timeout=3000)
                assert event.is_visible() and visible_portion(page, '#history')
                if profile in ('desktop', 'pane'):
                    result['history_geometry'] = geometry(page)
                    page.screenshot(path=str(destination / f'{profile}-history.png'), animations='disabled')
                dismiss_transient(page)
                reveal(page, 'handoff')
                note = page.locator('#handoff-note')
                assert 'Hold pallet' in note.input_value(timeout=3000)
                if profile in ('desktop', 'pane'):
                    result['handoff_geometry'] = geometry(page)
                note.fill('Replacement wrap checked')
                dismiss_transient(page)
                select(page, short)
                reveal(page, 'handoff')
                assert 'Awaiting a new seal' in note.input_value()
                dismiss_transient(page)
                select(page, long)
                reveal(page, 'handoff')
                assert note.input_value() == 'Replacement wrap checked'
                dismiss_transient(page)
                page.locator('#resolve').click(timeout=3000)
                assert page.locator('#resolved-count').inner_text() == '12'
                assert page.locator('#draft').input_value() == 'Working draft'
            elif profile in ('narrow', 'phone'):
                page.locator('#candidate-value').scroll_into_view_if_needed(timeout=3000)
                page.screenshot(path=str(destination / f'{profile}.png'), animations='disabled')
            result['functional'] = second['horizontalOverflow'] <= 1 and not errors
            if profile in ('desktop', 'pane'):
                # Related regions should retain a shared work area, and the comparison
                # should fit in one view with sensible type and clickable rows.
                side_by_side = second['columns'][0]['right'] <= second['columns'][1]['left'] + 1
                secondary_states = [result[key] for key in ('history_geometry', 'handoff_geometry') if key in result]
                secondary_stable = all(state['gap'] <= 8 and state['scroll'] <= 1
                    and state['documentHeight'] <= height + 8 and edge_shift(second, state) <= 8
                    for state in secondary_states)
                result['composition'] = (side_by_side and first['gap'] <= 8 and second['gap'] <= 8
                    and result['edge_shift'] <= 8 and second['documentHeight'] <= height + 8
                    and result['selection_scroll'] <= 1 and result['co_visible'] and secondary_stable
                    and second['identityFont'] >= 14 and second['rowHeight'] >= 32)
                states = [first, second, *secondary_states]
                # The fixtures have fixed primary queues and identifiable related actions.
                # Large unassigned gaps and displaced actions are composition defects here.
                result['allocation'] = all(
                    all(gap <= 64 for gap in state['gaps'].values())
                    and (state['actionGap'] is None or state['actionGap'] <= 32)
                    for state in states
                )
            else:
                result['composition'] = second['horizontalOverflow'] <= 1 and result['selection_scroll'] <= 1
                result['allocation'] = result['functional']
        except Exception as error:
            result['error'] = str(error)
        finally:
            page.close()
        profiles.append(result)
    return {'functional': all(item['functional'] for item in profiles),
            'composition': all(item['composition'] for item in profiles),
            'allocation': all(item['allocation'] for item in profiles), 'profiles': profiles}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--agent', action='append', choices=tuple(MODELS))
    parser.add_argument('--fixture', action='append', choices=tuple(TASKS))
    parser.add_argument('--condition', action='append', choices=('control', 'composition', 'reservation', *ALLOCATION_CONDITIONS))
    parser.add_argument('--timeout', type=int, default=150)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--claude-executable', type=Path)
    parser.add_argument('--browser-executable')
    parser.add_argument('--verify-only', action='store_true')
    parser.add_argument('--receipt', action='store_true', help='Use a short native structured change receipt and independent browser verification')
    parser.add_argument('--repair-from', action='append', nargs=2, metavar=('CONDITION', 'STUDY'),
                        help='Repair a retained candidate using that condition’s prior measured browser observations')
    args = parser.parse_args()
    output = args.out.resolve()
    repair_roots = {condition: Path(root).resolve() for condition, root in (args.repair_from or [])}
    if not args.verify_only and any(condition in ALLOCATION_CONDITIONS and condition not in repair_roots for condition in (args.condition or ())):
        parser.error('allocation conditions require --repair-from CONDITION STUDY with the measured reservation candidates')
    jobs = [(fixture, agent, condition) for fixture in (args.fixture or TASKS)
            for agent in (args.agent or MODELS) for condition in (args.condition or ('control', 'composition'))]
    random.Random(42).shuffle(jobs)
    if not args.verify_only:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(run_one, *job, output, args.timeout,
                                   args.claude_executable if job[1] == 'claude' else None,
                                   args.receipt, repair_roots.get(job[2])) for job in jobs]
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
            result['browser'] = verify(browser, directory / 'index.html', fixture, directory)
            write_json(directory / 'browser-result.json', result['browser'])
            results.append(result)
            print(fixture, agent, condition, 'functional', result['browser']['functional'], 'composition', result['browser']['composition'], 'allocation', result['browser']['allocation'], flush=True)
        browser.close()
    write_json(output / 'results.json', results)


if __name__ == '__main__':
    main()
