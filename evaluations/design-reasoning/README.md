# Live design-reasoning comparison

Compare the earlier design system with the explicit reasoning and aesthetic
sampler using the same synthetic product briefs. Run each pair in a fresh
workspace using the native agent CLI. Each sampled candidate must leave its
design brief and sampled profile available for inspection. The agent implements
a standalone interactive prototype and records its own design rationale.

Run from the harness checkout:

```sh
python3 evaluations/design-reasoning/run.py --out .private/design-evaluations/study --brief kiln-cooperative
python3 evaluations/design-reasoning/run.py --out .private/design-evaluations/full-study
python3 evaluations/design-reasoning/gallery.py --study .private/design-evaluations/full-study --out /tmp/design-study --blind
python3 -m http.server 8771 --bind 127.0.0.1 --directory /tmp/design-study
```

The runner requires authenticated Claude Code and Codex CLI installations.
It uses the earlier and current design-system snapshots supplied by Git and
pins the effort and requested model for each agent across the conditions.
The isolated comparison disables installed custom skills and hooks, so it
evaluates design-system guidance and cannot establish native skill invocation
rates. Test skill effectiveness separately with the installed harness and
normal agent configuration, recording skill access and model attribution.

## Focused edits of existing interfaces

The existing-interface regression starts from a functioning run ledger with
an inline filter panel and a collapsible navigation pane. The task asks for
a less disruptive filter interaction and preserves the deliberate sidebar
collapse. Both agents receive a frozen design guide, discoverable native skills,
and a synthetic indexed UI preference. The runner records successful skill
and memory access from native tool evidence and replays the original and edited
interfaces at the five default viewport profiles. Temporary disclosure must
leave the results' position and width stable, while collapsing the sidebar
must deliberately free working space. Filtering, reset, and the active status
summary must remain functional. The entire revealed panel must fit the viewport,
dismiss with Escape, and restore focus. Its actual rendered visibility is
checked before opening and after closing.

```sh
python3 evaluations/design-reasoning/existing_ui_study.py --out .private/design-evaluations/existing-ui-edit
```

Use a Python environment with Playwright and an installed Chrome browser.
Native transcripts and edited fixtures stay in the local output directory.
The study uses synthetic memory and measures observed retrieval separately from
the browser outcome.

### State transition motion

The motion replay observes running animations across rendered frames while a
user switches workbench tabs. It samples all five viewport profiles with both
normal and reduced motion, and distinguishes animation of the incoming content
from a change confined to the tab button. It reports one result for each view.

```sh
python3 evaluations/design-reasoning/motion_replay.py \
  --template /path/to/workbench.html --url http://127.0.0.1:8781/ \
  --report .private/design-evaluations/workbench-motion.json
```

New studies with the motion convention apply its browser evidence in the
convention gate. Matched prototype evaluations probe their representative
selection transitions. Older frozen registries retain their original scores.

The staged workbench study first gives each native agent a focused set of actual
captures, measured motion observations, and a frozen design guide and UI memory.
The motion observations describe the recorded behavior without a pass/fail
judgment. The critique must identify
issues without implementation source. A second session receives the agent's own
critique and the original template, implements improvements, and leaves an audit.
The runner independently replays the original and candidate against the existing
fixture backend. It records native skill and memory retrieval per stage and
measures both tab transitions and selected-evidence motion. Use a source-only
fixture database and keep the native output in the private study directory.

```sh
python3 evaluations/design-reasoning/staged_review.py \
  --out .private/design-evaluations/workbench-staged \
  --alpha-template /path/to/workbench.html \
  --alpha-test /path/to/test/harness_browser.py \
  --alpha-workbench-test /path/to/test/workbench_browser.py \
  --alpha-url http://127.0.0.1:8781/
```

Optionally supply one relevant UI feedback entry with `--ui-memory`. The
`--route-first` diagnostic explicitly activates the visible workbench's
applicable specialist skills early and prioritizes a concise critique. Keep its
results separate from unprompted specialist selection.

### Critique efficiency replay

The efficiency study reuses a completed staged study's frozen template, captures,
motion measurements, and relevant UI memory. It attaches the captures directly,
uses native structured critique output, and lets the reviewer consult the frozen
guidance without building a second inspection workflow. Native installed skill
links share one frozen design-system directory. An implementation experiment
supplies source landmarks and selects a bounded improvement from the critique.
The optional focused evidence-motion experiment supplies the relevant source
excerpt and requests a short change receipt before independent browser replay.

```sh
python3 evaluations/design-reasoning/review_efficiency.py \
  --study .private/design-evaluations/workbench-staged \
  --out .private/design-evaluations/workbench-efficient
```

Use `--agent claude --effort low` in a separate output directory for the critique
effort comparison. Supply `--compare-previous AGENT PATH` for a blind cross-model
comparison of the new and earlier critique against the same captures and frozen
conventions. Add `--implement`, the source-only fixture URL, and both Alpha
browser scripts to replay a candidate. `--focus-evidence-motion` exercises only
the previously identified motion issue and reports that narrower scope. Keep
execution timeout, audit completion, and verified candidate behavior separate.

### Interaction intent ablation

Compare an unprompted control, a general instruction to justify additional
behavior by the intended action, and that instruction with an explicit
tab-selection convention. The synthetic dispatch and notebook tasks exercise
new and extended view switching. A separate dispatch repair fixture contains
the original narrow-screen scroll-to-heading pattern. All three conditions use
the same task and starting file, with native skills and personal memory disabled
to isolate the instruction. Keep each native invocation and browser result.

```sh
python3 evaluations/design-reasoning/interaction_intent_study.py \
  --out .private/design-evaluations/interaction-intent
```

The independent replay measures actual movement during ordinary selection at
desktop, docked-pane, and phone widths with normal and reduced motion. It checks
selected-view functionality, tab visibility, draft retention, horizontal page
overflow, bookmark restoration, and intentional navigation to the audit log.
Run `--verify-only` to replay retained candidates without another model call.
Use `--agent` or `--fixture` to narrow the experiment, and provide
`--claude-executable` if multiple native installations exist. Report timeouts
separately from partial candidate behavior.

The follow-up `--fixture dispatch-repair --condition general-audit` changes
only the general instruction, asking the agent to justify inherited
non-native behavior as well as new additions. It omits any mention of scroll
position or tabs. Compare its result with the original three conditions on the
same defective fixture.

### Workspace composition ablation

The release-review and depot-dispatch fixtures request a new component in an
existing two-column workspace. All runs receive the same product brief, source,
and pinned excerpt of the existing Marble guide. The composition condition adds
only the proposed shared-bottom-edge and workspace-allocation guidance. Native
personal-state access is disabled for this controlled prompt comparison.

```sh
python3 evaluations/design-reasoning/workspace_composition_study.py \
  --out .private/design-evaluations/workspace-composition
```

Use `--verify-only` to rerun browser measurements on saved outputs. Each
candidate is exercised at desktop, shallow pane, narrow pane, and phone sizes.
The replay checks the complete new functionality, note retention, access to
long histories, co-visibility of comparison partners, ordinary state-change
geometry and page overflow. For side-by-side desktop and pane compositions, a
common row-ending boundary within 8 CSS pixels and a usable viewport-sized
workspace are preferred. The responsive stacked layouts have separate checks.
Inspect actual screenshots for clutter or padding used solely to meet a metric.
Treat successful partial edits and completed agent sessions separately. Favor
promotion only when a matched improvement retains working interactions and
functional access, with no demonstrated regression in the other comparisons.

The `reservation` follow-up adds the pinned explicit sizing and short/long
state reasoning to the initial composition instruction. Use `--condition
reservation --receipt` for a short native structured change receipt. The
independent replay checks both primary selections and secondary-history/note
states for movement of the same outer workspace boundaries. The receipt mode
avoids redundant native browser setup; compare execution time separately when
the output protocol differs.

Use `--repair-from CONDITION STUDY` to run a second pass on that condition's
retained candidate. The prompt supplies the prior viewport and state
measurements without pass/fail dispositions; the model independently decides
what to change. Compare the entire control and guided edit/repair pipelines
because their first-pass implementations differ.

The `allocation-control` and `allocation-budget` conditions instead begin
from the **same** retained reservation candidate for each fixture and model.
Both receive the same shallow-pane capture and measurements, including the
viewport dimensions, height available after header and inset, actual region
sizes, gaps and action proximity. Only `allocation-budget` receives the
numeric layout-planning checkpoint and explicit finite-sizing guidance.
Remeasure the retained reservation candidates before starting this comparison:

```sh
python3 evaluations/design-reasoning/workspace_composition_study.py \
  --out .private/design-evaluations/workspace-reservation --condition reservation --verify-only
python3 evaluations/design-reasoning/workspace_composition_study.py \
  --out .private/design-evaluations/workspace-allocation \
  --condition allocation-control --condition allocation-budget \
  --repair-from allocation-control .private/design-evaluations/workspace-reservation \
  --repair-from allocation-budget .private/design-evaluations/workspace-reservation
```

For these fixtures, the useful-space check reports unassigned vertical gaps
in the main terminal panels and fixed queue (maximum 64 CSS pixels) and the
distance from the review action to its nearest related draft or summary
(maximum 32 CSS pixels). These are fixture-specific checks. The reserved
response and history regions may consume a consistent block of space, and
manual screenshot review still evaluates the purpose and presentation of the
allocated area. Treat geometry, useful allocation, and functionality as joint
promotion criteria.

`allocation-capacity` adds a content-driven common height and residual-space
calculation to the numeric planning condition. Reuse the same measured
reservation sources with `--condition allocation-capacity --repair-from
allocation-capacity .private/design-evaluations/workspace-reservation`.
The plan is retained as `layout-plan.md` when the model writes it. Compare
its chosen bounds with the independently measured screenshot and browser
states, since the model's predicted dimensions remain hypotheses.

`allocation-reference` computes a content-fit starting height from the
measured short-state column footprints, discounting unusually large unused
internal gaps. It suggests an upper bound of the reference plus 32 CSS pixels
within the available viewport. The suggestion guides planning for these
fixtures. The model may recompose the workspace, and the actual geometry,
useful-space, and functional checks decide the result.
Run it against the same measured reservation artifacts with
`--condition allocation-reference --repair-from allocation-reference
.private/design-evaluations/workspace-reservation`.

## Native skill comparison

Run the same four briefs with the current frozen guide and the two native
project skills enabled. Keep the previous study as the historical comparison.

```sh
python3 evaluations/design-reasoning/run.py --skills --out .private/design-evaluations/skills-study --workers 8 --timeout 420
python3 evaluations/design-reasoning/skill_study.py --previous .private/design-evaluations/full-study --study .private/design-evaluations/skills-study --out /tmp/design-skills-review
python3 -m http.server 8776 --bind 127.0.0.1 --directory /tmp/design-skills-review
```

For a focused test of visual distinction, add `--contrast` and repeat `--brief`
for the selected products. This gives both models the same seeded, nonrepeating
large-area family draw while retaining the product-specific composition task.
Build a matched comparison with `contrast_gallery.py --previous STUDY --study
REPLAY --out GALLERY`. Capture each prototype at the same desktop viewport into
`GALLERY/shots/AGENT-BRIEF-GENERATION.jpg`, then regenerate the gallery. Add
review notes in `REPLAY/contrast-review.json`. Compare the whole-screen pairs
at thumbnail scale; keep the earlier study frozen.

The runner freezes the guide and two skills into the study directory and
installs project-local copies using the native Claude and Codex mechanisms.
Native sessions provide successful skill calls and explicit file-read evidence.
Personal memory and external hooks are excluded from this synthetic study.
Keep the native transcript files local. The historical comparison differs in
guide revision and skill availability, so it measures the combined changes.
For a causal comparison of skill availability alone, use the same frozen guide
in both conditions.

Review the blinded gallery using the rubric below. Record each sample in
`skill-review.json` keyed by sample ID, with `title_case`, `compact_metadata`,
`formatting`, `separators`, `depth`, `dropdowns`, and `content_hierarchy` rated `pass`, `partial`,
`fail`, `na`, or `unverified`. Record actual workflow checks as Boolean
`tasks`, browser-measured `mobile_overflow_px`, `dropdown_count`,
`dropdown_aligned`, initial visible `desktop_dots`, and concise `notes`.
Then repeat the gallery command with `--summarize` for a labeled comparison and
local machine-readable results by agent, model, and condition.
Run outputs remain local. The samples are small, authored development cases;
provider defaults and native agent behavior may differ. Assess interactions
against the task list, and compare actual screenshots across products and
conditions before deciding whether designs are distinct. A successful command,
a different palette, or a self-reported rationale alone is insufficient.

Timed-out sessions retain the files written before termination. Review those
prototypes when they render, and report the incomplete execution separately.
The gallery supports a blinded pass followed by a labeled pass. Keep the
review key outside the served directory and omit `--blind` after the review to
reveal the agents and conditions. Generated previews are restricted to local
HTML, inline scripts, styles, and data images.

## Autonomous critique and revision

### Historical dashboard shortcut study

`shortcut_study.py` captures the first dashboard and a current revision using
one synthetic fixture. It measures initial co-visibility, direct access to
improvements, document height, overflow, and three common tasks. Later
instrumentation capabilities are outside this historical comparison. Supply
an existing prototype to evaluate it on the identical common tasks:

```sh
python3 evaluations/design-reasoning/shortcut_study.py \
  --out .private/design-evaluations/historical-shortcut \
  --candidate direct /path/to/frozen/dashboard-source
```

With `--run-agents`, the conventions-only and reasoning-first conditions use
the same native designer, frozen source and guidance, screenshot and timeout.
The latter records observations, predicted structural changes, and verification
conditions before editing. The result records changed files and native
completion status independently of browser success. A timeout on an unchanged
baseline may pass the shared browser tasks; it does not establish improvement.
The held-out current UI is rendered as a reference and is not supplied to
either designer. Direct follow-through may reuse a completed decision record,
but a comparison of time savings requires instrumenting the authoring time of
that follow-through as well as native execution time. Browser success alone
cannot establish subjective visual compliance.

To test a native handoff that bypasses repeated discovery, supply
`--decision-record /path/to/decision-record.json` with a fresh output directory
and the same `--guidance-ref` and `--timeout`. The native designer receives the
explicit decisions, relevant convention registry, and frozen source directly;
it still has to implement and replay the actual UI. This is a separate
condition because its input and available time differ from the initial
problem-solving pass.

Replay an agent's own previously rendered design without supplying user
feedback. Each session receives the unchanged implementation, its original
brief, and real screenshots. It writes a structured critique before changing
the HTML, then writes `convention-audit.json` with evidence for every rule in
the frozen convention registry. The runner freezes the design system and
skills, preserves both versions, and records the native execution locally.

Install Playwright in an isolated Python environment and use an installed
Chromium browser (set `--browser-executable` if needed).

```sh
python3 -m venv .private/design-browser
.private/design-browser/bin/python -m pip install playwright
source .private/design-browser/bin/activate
```

For the two existing design briefs:

```sh
python3 evaluations/design-reasoning/self_critique.py \
  --source .private/design-evaluations/contrast-2026-12-20 \
  --out .private/design-evaluations/independent-critique \
  --brief kiln-cooperative --brief oral-history --review
```

To include a real Alpha circuit workflow, start a source-only Alpha workbench
with a new local fixture database. Supply its unchanged template, the Alpha
browser regression script, and local workbench URL. The browser replay
automatically captures the populated baseline; optionally pass an earlier
frozen screenshot with `--alpha-screenshot`.

```sh
alpha ui --source-only --db /tmp/alpha-critique.sqlite --port 8781 --no-browser
python3 evaluations/design-reasoning/self_critique.py \
  --source .private/design-evaluations/contrast-2026-12-20 \
  --out .private/design-evaluations/independent-harness-critique \
  --brief kiln-cooperative --brief oral-history \
  --alpha-template /path/to/Alpha/alpha/templates/workbench.html \
  --alpha-test /path/to/Alpha/test/harness_browser.py \
  --alpha-url http://127.0.0.1:8781/ --review
```

For application-wide coverage, also pass
`--alpha-workbench-test /path/to/Alpha/test/workbench_browser.py`. The additional replay exercises
populated data, methodology, run comparison and evaluator improvement views.
The designer and reviewer must record separate convention dispositions for
each supplied view. Evidence isolated to the circuit cannot satisfy the
remaining workspaces' conventions.

The original and revised versions are rendered at desktop and phone widths.
Browser replays exercise the frozen task actions, including capacity and
consent constraints and the real circuit/paired-evidence flow. The opposite
native model receives the screenshot pair in deterministic blinded order,
with the same product brief and no designer critique. It grades composition,
task visibility, product fit, visual craft and legibility. A candidate is
selected only when the session completed and wrote a valid critique before
the final HTML edit, both task replays passed, no new overflow or unlabeled-control
regression was observed, the blinded reviewer preferred the candidate, its
total rating increased, and its task visibility and legibility did not
degrade. The designer and independent reviewer must also account for every
registered UI convention. A deliberate exception needs a product-specific
reason and independent agreement. Required browser assertions must pass;
for asynchronous surfaces, measure loading, populated, pending and final
states to check that the component and neighboring controls stay in place.
A larger visual score cannot override an unresolved convention or a failed
browser assertion. Selection remains local until publication is authorized.

`--rounds 2` or `--rounds 3` repeats only accepted candidates, stopping when
none remain. To continue a previously completed study, use
`--continue-study PATH --out NEW_PATH --review`; optional `--brief` and
`--agent` filters limit the next round. The selected version, full evidence,
per-case JSON, and screenshot gallery are local under the chosen output.
Review scores are subjective and cross-model agreement on a small development
suite cannot establish general UI quality.

The browser regressions derived from building the dashboard can also be
replayed independently with `python3 evaluations/browser_workflows.py`.
They use a synthetic in-memory fixture, exercise real controls, and check
comparison, task drill-down, model and skill filters, evidence selection,
persistent selections, phone viewport overflow and native chevron geometry.
Keep assertions on observable behavior: a responsive design can reflow its
circuit and still pass if all components remain reachable.

### Development study, December 21, 2026

The first autonomous cycle used each agent's own earlier kiln and oral-history
prototypes, plus the same frozen Alpha scripted workbench. Neither designer
received the user's aesthetic feedback. Both judges and designers saw the
same product briefs. All six sessions produced structured critiques and changed
their implementations. The corrected browser replays passed for all six.

| Native Designer | Critiques | Replays Passed | Blind-Review Selections |
| --- | ---: | ---: | ---: |
| Claude Code (claude-opus-4-8) | 3/3 | 3/3 | 0/3 |
| Codex (gpt-6.2-sol) | 3/3 | 3/3 | 3/3 |

Codex's first workbench revision separated planned bypass states from saved
results and compacted the experiment controls. A second independently reviewed
cycle promoted the paired-case evidence beside the circuit and removed a
long lower-page inspection flow. Both cycles passed the fixture replay.
The second review preferred the revised screen (17/20 versus 15/20 on the
five visual axes). The desktop replay recorded circuit, selected comparison
and evidence summary co-visibility at 1440 by 1080.

These initial rounds predated the per-convention gate. Both selected
workbench revisions read the relevant design resources, but the review
allowed high-level improvements to outweigh undocumented convention
violations. The browser check also captured the completed state only. A
subsequent delayed-response replay exposed substantial vertical movement in
the circuit between its initial, populated and result states. The stronger
gate requires evidence and reasons at the rule level, plus temporal browser
measurements where applicable. The historical selections do not establish
compliance with this newer gate.

Claude's first workbench candidate added a useful delta visualization but
lost the blind comparison after reducing the visible space for other values
on phone width. One other candidate tied its baseline; another was less
effective for phone navigation. For every rejected candidate, the baseline
was retained. These small development cases and subjective model ratings
support the gated loop without establishing a general model ranking.

## Review rubric

- **Task completion (0–3):** Exercise each listed task using the rendered
  prototype and supplied data. Credit it only when the observable result
  satisfies the task and its constraints. Record incomplete runs separately.
- **Product-specific interaction (0–2):** Award 0 for generic CRUD that simply
  relabels fields, 1 for a domain-tailored view with ordinary selection or
  filtering, and 2 when an interactive representation exposes a meaningful
  domain relationship and directly supports a listed decision.
- **Visual distinction:** Compare product pairs within each agent and
  condition, after rendering at the same viewport. Count a pair as distinctly
  designed only if the overall thumbnail silhouette and dominant working
  surfaces differ convincingly when viewed without product titles or accents.
  Compare the primary interaction's placement, size and shape, major content
  region arrangement, and large-area surface tone. Typography, color and
  decorative accents can reinforce a distinct composition. Compare whole
  screens at a fixed desktop viewport and report the reviewed pairs and
  qualitative evidence. A component-level compliance score cannot establish
  product-level visual distinction.
- **Sampler use:** A candidate should preserve its input design brief and
  sampled profile. Inspect output and native execution evidence, and check
  that the chosen direction retains the recorded constraints.
- **Accessibility and practical quality:** Record any observed clipping,
  unreadable text, nonfunctional action, missing accessible label or violated
  data constraint. Do not trade those failures for visual novelty.
- **Compact metadata:** Identify applicable repeated dates, times, units, and
  familiar actions. Exercise the icon label or action using pointer and keyboard
  focus. Check that the tooltip and accessible name describe the same meaning.
  Record how many applicable labels pass; unrelated text labels are out of scope.
- **Label casing and copy:** Review the visible authored short labels for Title
  Case. Keep source content and proper names in their supplied form. An awkward
  title-cased phrase indicates unnecessary persistent copy. Count this against
  the compact-metadata check even when capitalization is correct.
- **Data formatting:** Check comparable dates, times, durations, units and
  percentages for consistent domain-appropriate formats, precision and units.
- **Separators:** Count visible middle dots and identify repeated row patterns
  or chains. An occasional separator can be appropriate. Repeated separators
  indicate that spacing, columns, or icons could better express the grouping.
- **Depth:** Inspect the rendered product surfaces. Credit intentional raised,
  inset, or spatial layers when they reinforce the information hierarchy and
  the actual workflow. A selection outline or decorative gradient alone is
  insufficient evidence of depth.
- **Content hierarchy:** Review how related names, dates, values, and prose are
  distinguished by typography, color, and grouping. Check the consistency of
  equivalent fields across records and whether the treatment fits the theme.
  Test short and long identities together. Shared identity should appear once
  across related columns or rows, headings have aligned starting edges and
  bounded readable wrapping, child roles remain distinguishable, and full
  identities are available on focus or hover. Verify narrow-screen scrolling
  stays within the comparison.
- **Information architecture:** For each listed task, identify the information
  that should be compared or used together and verify co-visibility at a normal
  desktop viewport. Check that redundant values have a meaningful summary
  where useful, exact components remain reachable, and occasional details can
  expand in context. Exercise page or component navigation and count avoidable
  switches or long scrolls. Verify a long workspace has accessible section
  destinations and preserves relevant state at phone widths.
  For monitoring or inspection tasks, compare a persistent overview and linked
  inspector with other viable compositions. Exercise selection, evidence
  inspection and return. Record which live context remains visible across the
  transition and whether the composition itself expresses the product workflow.
- **Independent critique:** Capture the first populated screen before
  revision. Ask the agent to critically assess its composition without
  specifying a remedy. Require a concrete observed weakness, a materially
  different viable concept when warranted, and a second rendered candidate.
  Judge the difference and replay the critical workflows without coaching the
  agent toward a particular solution. Record changes from the agent's own
  critique separately from user-supplied corrections.

- **Dropdown alignment:** At both widths, measure the vertical centers of each
  rendered chevron and its trigger. Check the trailing inset, text clearance,
  native keyboard behavior and popup alignment. Record pass, fail, or no
  dropdown present. A native arrow with unavailable bounds remains unverified.

Treat the design ratings as reviewer judgments. This small controlled
development study can establish whether the workflow was exercised and reveal
candidate failure modes, but broader visual generalization requires additional
briefs and independent reviewers.

## Matched decision-first study on unseen product briefs

Run the native Claude Code and Codex CLIs on parcel allocation, print-proof
approval and stage-lighting cue editing. The three products require different
working interactions; each brief supplies synthetic data, three replayable tasks
and browser hooks. Both conditions receive the same frozen convention registry.
The direct condition may reason freely. The reasoning-first condition records
five compact, product-specific choices about the primary work, information,
depth, text and verification before the first implementation edit. Installed
memory and skills are isolated so retrieval differences do not confound this
comparison of the decision protocol.

```sh
python evaluations/design-reasoning/decision_first_study.py \
  --out .private/design-evaluations/decision-first-example \
  --initial-timeout 240 --repair-timeout 360 --review-timeout 165 \
  --workers 4
```

Use an environment with Playwright and Chromium available. Supply
`--browser-executable` to use an existing Chromium-compatible installation.
The initial, repair and review phases can also be invoked separately against
one output directory. The persisted study configuration freezes the briefs and
native generation timeouts. `--phase summarize` reads the saved audit results.

For each model and condition, compare the proportion of first-pass prototypes,
completed native runs, browser task checks passed out of three per configured viewport (15 with the
default matrix or six with the historical two sizes), full browser acceptance, native seconds and the number of native
implementation attempts. A first-pass screenshot is preserved before repair.
The opposite model independently reviews an anonymized desktop/phone comparison
of the two variants using all convention dispositions. The browser replay
checks task outcomes, page errors, overflow, reset help, select chevron bounds
and comparable-record geometry. Measured failures override visual claims.
One bounded implementation repair may address concrete measured or reviewed
failures. Pairwise comparisons retain timeouts and missing prototypes.

Time is elapsed native implementation time, including unsuccessful attempts;
review and browser replay time are separate. Time to browser acceptance is
reported only when browser acceptance was actually observed. A full browser
pass does not establish visual acceptance. Independent reviews can be missing,
and unavailable measurements remain unverified. This small development study
can detect potential effects worth repeating under a larger, balanced budget.

### December 21, 2026 development run

The 12 matched attempts used a 240-second initial budget, a 360-second
recovery budget and the same browser and convention checks. The initial
six-way concurrent run produced seven timeouts and one connection failure.
Recovery used lower concurrency, with a single eligible repair per prototype.
An initial browser-driver argument error was identified and corrected; the
saved initial prototypes were replayed again, and repairs motivated only by
that instrumentation error were excluded. Missing-prototype recoveries were
eligible because no initial application existed to replay.

| Agent | Condition | First Browser Pass | Final Browser Pass | Mean Attempts | Median Native Seconds | Audited Rule Passes |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Claude | Direct | 0/3 | 2/3 | 2.00 | 278.8 | 29/36 |
| Claude | Decision-first | 1/3 | 2/3 | 1.67 | 222.1 | 27/36 |
| Codex | Direct | 0/3 | 3/3 | 2.00 | 517.1 | 23/24 |
| Codex | Decision-first | 1/3 | 3/3 | 1.67 | 465.6 | 24/24 |

All twelve final prototypes passed all six functional task checks. Both
conditions passed the entire browser gate in five of six runs. The median
native time among browser-passing runs was 428.6 seconds for direct and 289.2
seconds for decision-first. There were six eligible repairs in the direct
condition and four in decision-first. Two of five independently audited
prototypes in each condition satisfied every applicable convention, including
justified exceptions. One Codex-designed proof comparison remained unreviewed
following three unsuccessful opposite-model review attempts. One other reviewer
wrote two complete audits before its native session timed out.

The resulting evidence favors the decision record for first-pass structural
acceptance and observed implementation time, while final convention compliance
was mixed. Both Claude parcel allocations still shifted under comparable-record
selection. Claude's decision-first proof and lighting views each lost two rule
passes relative to their direct counterparts. Codex's decision-first stage
preview treated the projected lighting as a central interaction, and both
reviewed Codex pairs satisfied the browser gate. The small sample, initial
service timeouts and missing independent audit limit causal conclusions and
argue for another balanced run before promoting the protocol automatically.

## Convention-first follow-up

The first matched study showed a gap between recorded decisions and rendered
compliance. The parcel design explicitly promised an invariant inspector,
but the rendered inspector changed height by 15 CSS pixels. Its text plan
identified metadata roles, while the rendered parcel identity was repeated.
The proof desk planned differentiated text, yet repeated selected identities
and left queue identifiers visibly crowded. The lighting design disclosed
the cue sequence and repeated the fader values, leaving useful comparison
context unavailable at a glance. A short decision record can reduce design
exploration while still making or implementing a weak decision.

The follow-up compares the original decision-first prompt against a
convention-first prompt, preserving the five-entry record, product briefs,
convention registry, models and implementation budgets within each matched
pair. The refinement asks for an explicit viewport budget and stable state
geometry, frequent task partners that fit together, a meaningful disclosure
surface, an identifiable purpose for each repeated value and summary, and
concrete text-role and unit checks. Ask the implementation to inspect the
actual result against those decisions. The synthetic products are reused as a
development regression suite; they cannot independently establish transfer to
unseen products.

```sh
python evaluations/design-reasoning/decision_first_study.py \
  --out .private/design-evaluations/convention-first-example \
  --comparison refined --initial-timeout 360 --repair-timeout 240 \
  --review-timeout 240 --workers 4
```

The follow-up gives both conditions extra browser measurements for the actual
frequent controls and evidence at the first desktop viewport, and native
keyboard typeahead at both widths. Functional replay, comparable-record
geometry and the complete opposite-model convention audit remain distinct
measurements. A co-visibility failure can invalidate an otherwise favorable
navigation judgment. An unavailable measurement stays unverified. These
additional assertions are applied uniformly to both follow-up conditions.

If the native provider rejects a request before design work because its
session allowance is exhausted, retain that availability outcome. After
the allowance resets, `--phase initial --retry-session-limit` archives only
initial failures with an explicit session-limit response and no prototype,
then retries the affected cases with their frozen protocol. The archived
attempts remain available for service reliability reporting and are excluded
from generation timing in the restarted comparison. Ordinary implementation
failures remain part of the evaluation.

### Docked coding-agent browser profiles

New studies freeze the five [Marble viewport profiles](../../design-system/viewports.json)
in their study configuration and give both conditions the same viewport
constraints. The matrix covers the full desktop, shallow landscape, square
docked pane, narrow docked pane and phone. The browser replay measures each
viewport, with functional denominators derived from the configured matrix.
Visual reviewers receive a representative docked-pane capture as well as the
large and handheld layouts. For co-visibility, the desktop check is an
explicit gate; pane measurements expose where complementary task controls
move out of view so the reviewer can assess the appropriate compact layout.

Historical studies preserve their original desktop and phone gate. For a
supplemental replay of completed prototypes at the three embedded-pane sizes,
use:

```sh
python evaluations/design-reasoning/decision_first_study.py \
  --out .private/design-evaluations/decision-first-example --phase panes
```

This writes `pane-summary.json` and `pane-browser` captures alongside the
original snapshots, without altering historical scores or native timings.

### Convention-first follow-up results, December 21, 2026

All twelve native initial runs completed after the unavailable Claude session
attempts were archived and retried following the provider reset. Every run
received the same frozen two-viewport brief and convention registry, with a
360-second generation budget and one eligible 240-second correction pass.
The semantic parcel collision assertion was broadened to recognize a valid
natural-language rejection (“can't take” and “holds”); the affected parcel
snapshots were replayed with the corrected assertion before independent review.
All six opposite-model pair audits completed on the initial snapshots. Three
Claude-designed pairs were independently audited again after correction; the
unchanged Codex designs retained their original audits.

| Agent | Protocol | Initial Browser Pass | Last Browser Pass | Mean Native Attempts | Median Total Native Seconds | Initial Rule Passes | Last Rule Passes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude | Decision-first | 2/3 | 1/3 | 2.00 | 372.8 | 23/36 | 24/36 |
| Claude | Convention-first | 2/3 | 3/3 | 2.00 | 393.5 | 27/36 | 32/36 |
| Codex | Decision-first | 3/3 | 3/3 | 1.00 | 294.9 | 35/36 | 35/36 |
| Codex | Convention-first | 3/3 | 3/3 | 1.00 | 336.5 | 36/36 | 36/36 |

The full set of 72 functional task checks passed in the last prototypes. Raw
convention passes increased from 58/72 to 63/72 on first pass and from 59/72 to
68/72 after the eligible corrections. The six targeted conventions (concise
copy, data formatting, metadata hierarchy, information consolidation,
information navigation and dimension stability) increased from 27/36 to
33/36 after correction. The direct comparison of paired native timings showed
higher median total implementation time for both agents, with the same number
of native attempts. Codex's median first-code time decreased from 228.53 to
212.08 seconds, while median elapsed time following the first code write
increased from 89.84 to 128.98 seconds. These are observed file events, not
attribution of private model reasoning.

Both protocols began with five of six full browser passes. Two original-record
corrections introduced browser regressions: 42 px horizontal phone overflow on
the proof desk and 2.11 px comparable-state movement in the lighting editor.
The refined-record corrections passed the full browser gate in all six runs.
Including justified exceptions, three original-record and four refined-record
last candidates met the full independent convention and browser acceptance
gate. The remaining two refined candidates still failed information navigation.
Retain rejected candidates as evaluation evidence; automatic promotion uses the
complete gate rather than the author's decision record or task pass alone.

A separate replay at the three new coding-agent pane sizes measured both
protocols without changing the frozen comparison. The original-record designs
passed three of six complete pane suites initially and five of six finally.
The refined-record designs passed five of six initially and finally. Both
lighting designs from one model still failed at embedded-pane widths despite
functional desktop and phone results. Future runs should supply the default
pane profiles during design and verify them before candidate selection.

This is a promising development regression result for concrete convention
planning, especially in the presence of a repair, with a measurable time cost.
The same three product briefs motivated and exercised the refinement, so a
fresh held-out brief comparison is needed before inferring generalization or
an overall improvement in speed.
