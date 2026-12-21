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
