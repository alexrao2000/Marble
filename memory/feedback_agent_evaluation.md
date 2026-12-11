---
name: feedback-agent-evaluation
description: Turn user feedback and traces into reusable agent regressions. Measure observable behavior before optimizing.
metadata:
  type: feedback
---

Add a named regression when feedback exposes a behavior the agent should handle.
Keep enough of the phrasing, turn order, and initial state to reproduce the failure.
Use synthetic records and anonymized examples. Keep real prompts, attachments,
customer data, and provider diagnostics out of tracked fixtures and shared exports.

## What to check

- Cover ordinary conversation as well as core workflows. Check greetings, help,
  clear and ambiguous requests, combined requests, empty results, and unsupported
  actions. A greeting can be local and should leave application state untouched.
- For compound requests, assert each requested answer or artifact against known
  data. For follow-ups, assert the earlier scope is preserved where applicable.
  For corrections, check that a later turn or session actually uses the saved
  preference.
- Check the interpretation, reply, tool action, and resulting state. A new-record
  request should produce a reviewable draft, preserve literal names, leave
  unknown fields blank, and save only on confirmation. Test cancellation and
  the state update seen by any second view.
- Exercise UI behavior in a browser when the outcome depends on it. Check such
  things as whether a filter was announced, whether its destination became
  visible, and whether copying selected text preserves the intended content.
- Prefer assertions on meaning, values, and state. Check exact wording when the
  wording itself is part of the interface contract.

## Evidence and cadence

Use stable case names and concrete expectations. Keep the regression suite in
version control and use a repeatable local command for it. Run the affected cases
during iteration and the broader suite in batches or at handoff. Preserve cases
derived from feedback as development regressions. For claims about model quality
or efficiency, use fresh holdout workflows and keep related paraphrases grouped.

Keep deterministic fixture results separate from bounded live-model checks.
Use measured latency, model identity, call counts, and reported usage when
available. Missing usage stays unknown. An optional telemetry adapter can record
case IDs, verdicts, route, timing, and tool outcomes. Keep raw inputs and secrets
out of shared telemetry. For user-facing traces, show timings, interpreted inputs,
calculations, and effects that can be verified.
