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
  designed when several dimensions differ (composition, typography, palette,
  shape or surface treatment), including an obvious layout or treatment
  difference. Report the reviewed pairs and qualitative evidence.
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
- **Dropdown alignment:** At both widths, measure the vertical centers of each
  rendered chevron and its trigger. Check the trailing inset, text clearance,
  native keyboard behavior and popup alignment. Record pass, fail, or no
  dropdown present. A native arrow with unavailable bounds remains unverified.

Treat the design ratings as reviewer judgments. This small controlled
development study can establish whether the workflow was exercised and reveal
candidate failure modes, but broader visual generalization requires additional
briefs and independent reviewers.
