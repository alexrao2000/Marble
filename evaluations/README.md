# Evaluate Marble changes

Use [the history](history.jsonl) to connect a harness change to the problem
that prompted it. Run `python3 scripts/change-history.py --evaluations` to
see each issue, its fixes, evidence, and reported recurrences. Add `--json`
for analysis. This reviews all recorded evaluation events. The regular
activity report still covers all Git commits, including those without
recorded intent or results.

## Record a change

Append a JSON line with `type: "change"`, a unique `id`, a reusable `issue`
slug, a `date` in YYYY-MM-DD format, `origin`, `why`, and `criterion`.
Include the full Git `commit` if the implementation has already landed. A new
record can be committed alongside its change.

Use `user-feedback` when the user supplied the correction, `self-detected`
when a check or the agent exposed it first, and `mixed` when both materially
contributed. Use `maintenance` for planned routine work and `unknown` when
evidence cannot establish the origin. Reuse the issue slug for another fix
to the same observed behavior.

## Check whether it helped

State the observable result before editing. Preserve a failing case or
measure the baseline when feasible. Replay it against the integrated change
from the same starting state, then try a new case that could expose the
same failure. For a guidance change, check a new task that must apply it.
A Markdown or link check verifies the guidance file. A task replay checks
whether the guidance changes behavior.

Append a JSON line with `type: "check"`, unique `id`, `date`, the original
`change` ID, `result`, and concise `evidence`.

- `helped` or `did-not-help` requires comparable `before` and `after`
  observations. Include counts or actual outputs when available.
- `inconclusive` records partial evidence or a check that could not establish
  an effect. A change without any check is `pending` in the report.
- `recurred` records a distinct later occurrence of the same issue. Link it
  to the earlier change that was supposed to address it. Reuse the issue slug
  if there is a subsequent fix. Multiple edits alone do not establish recurrence.

Use the optional check **activity** field to identify the purpose of the work:
`ordinary` for real tasks on other projects, `development` for actual Marble
development, `replay` for a controlled comparison, and `unknown` when the
source does not establish the purpose. Historical records without the field
are unknown. Read-only examination of a hypothesis is exposure; a verified
outcome from applying a hypothesis on Marble itself is development evidence.
Workspace telemetry is a heuristic and may not identify cross-project intent.
An evidence-only note written after ordinary work must not turn that task
into a maintenance session. Mixed work can contribute separate evidence
checks according to the purpose of each observed outcome.

For ordinary handoff notes, use the validated local operation:

```sh
python3 scripts/marble.py record-check --change CHANGE_ID --activity ordinary \
  --result inconclusive --evidence "Verified outcome and any rework"
```

It appends to an existing personal change and rejects unsupported activity or
result values and missing before/after evidence. A successful implementation
is not a comparison of the agent with and without the hypothesis; mark the
latter effect inconclusive until comparable evidence exists. Reuse previously
recorded replay results without creating duplicate independent observations.

## Review provisional hypotheses during normal work

An active personal memory has `metadata.lifecycle: hypothesis` and an
`evidence_change` pointing to its recorded change and criterion. Its file
SHA-256 identifies the revision under review. Prefer an instrumented
`read-entry` for the trial when the exact revision matters.

At normal handoff, record the criterion actually exercised, evidence from the
task's own verification or explicit feedback, and its observed outcome. The
coding agent can do this using the context it already has. For example:

```sh
python3 scripts/marble.py record-check --change TRIAL_ID --activity ordinary \
  --result inconclusive --outcome met --verification objective \
  --revision ENTRY_SHA256 --evidence "The requested behavior passed its existing test"
```

Codex automatically supplies the native chat identity, hashed locally. Claude
can use its native session context; when unavailable, provide an opaque stable
`--unit` representing an independent workflow. Multiple notes from the same
chat are conservatively grouped. A revision can also be inferred from a
unique earlier exact retrieval in the same chat. Older or unversioned checks
remain in history and are excluded from current-revision decisions.
Use `user-feedback` for an explicit user outcome, `objective` for an actual
state or test check, and `reviewed-rubric` for an evaluated criterion with
a written rubric. Mark any unsupported observation `unverified`.

For a matched comparison, additionally supply `--baseline-score` and
`--candidate-score` (normalized 0–1, higher is better), the frozen
`--revision`, a predeclared `--metric` if it differs from criterion-quality, a stable independently grouped `--unit`, `--guardrails`
(`preserved`, `regressed`, or `unknown`) and the ordinary before/after
evidence. Repeated trials of the same evaluation unit are grouped rather
than treated as independent samples. Choose the metric before running the
comparison. A matched natural-work observation can supply this evidence,
alongside independently graded replay results. Application success alone
remains inconclusive about the hypothesis's causal effect.

`marble.py review-hypotheses` recomputes the queue. Normal synchronization
and recording an outcome also schedule an incremental local recovery and
review worker. The worker uses no model calls. Its private report and
decision-transition log are under `.private/hypothesis-review.json`
and `.private/hypothesis-review-history.jsonl`. A targeted-replay decision
identifies a need for specific testing; it does not launch an unregistered
paid evaluation. The existing Alpha replay workflow can supply structured
paired results when the comparison is justified. Promotion-ready is a
decision to prepare a reviewed proposal; upstream publication remains
separate.

Each trial can override review defaults in `config/hypothesis-review.json`,
under `trials` keyed by evidence change ID. A `defaults` object can set the
personal defaults. The built-in low-friction proposal policy requires two
independent meaningful positive comparisons and two verified real-work units
in the applicable scope, without observed mandatory regressions or
unresolved adverse evidence. Three independent nonbeneficial comparisons can
warrant removal. A verified matched required-behavior regression also warrants
removal. Unknown guardrail outcomes, conflicts, and recurrent criterion misses
warrant targeted testing. Missing observations do not establish success or
failure. The default meaningful normalized effect is 0.05. These are transparent
review thresholds rather than statistical proof of general efficacy; document
stronger thresholds for consequential or less stable changes.

Supported overrides are `scope` (ordinary or development), `metric` (the normalized comparison objective),
`min_context_units`, `min_comparison_units`, `min_positive_units`,
`min_retirement_units`, `meaningful_effect`, `missed_for_replay`,
`exposure_gap`, and `auto_archive`. Development-only outcomes count for
development-scope trials. On the user's authorization via policy, removal
can archive a saved unchanged trial under memory/retired, regenerate indexes,
and save the selected archive and retirement rationale privately. The original
bytes and evaluation history remain recoverable. If the file is pending or
has changed, the reviewer queues removal and leaves the file for review.
Automatic public merges still require the separate Alpha holdout gate and
explicit approval.

Keep the log append-only. Add later evidence as a new check. Keep real
prompts, screenshots, private names, and provider logs in ignored local
storage. Use a synthetic reproduction or a non-identifying evidence summary
in the committed record.

Run `python3 -m unittest discover -s evaluations` to check the ledger and
report logic. Run the behavioral replay named in an individual record when
reviewing its outcome.

## Replay a proposal before publishing

The coding agent can prepare and try a change locally. Alpha runs the same
independent driver against two frozen commits, with a fresh checkout for
each invocation. Marble records the reason, source of feedback, criterion,
versions, results and invocation times. The comparison goes in an ignored
local directory with a Markdown summary ready for review.

```sh
python3 scripts/replay-change.py propose \
  --change descriptive-slug --origin user-feedback \
  --why "Describe the observed failure" --criterion "State what should happen" \
  --baseline main --candidate HEAD --cases cases.json --driver driver.py
```

Author discovery and holdout cases independently. The driver receives only
each case's input. Alpha scores its result against the expected output.
Related cases stay together. Refer to Alpha's project evaluation guide for
the replay driver contract.

Use `python3 scripts/replay-change.py use CHANGE --operation applied --revision HEAD`
when the agent actually applies a tracked improvement. Use `loaded` only for
a confirmed load and `reviewed` for human or agent review. The local
`report` command shows counts and timestamps. Loading instructions does not
prove that they changed behavior.

Publish with the explicit `publish` command when the proposed Marble branch
and evidence are ready for review. It checks the tested commit and current
upstream baseline, then creates a draft pull request with the aggregate
results and the public summary you supply. The draft leaves the merge
decision with the reviewer. Treat a small or inconclusive replay as
evidence for review even if its visible cases improved.

An explicit `approve-merge --run RUN --pr NUMBER` authorizes a single merge
after the proposal meets Alpha's holdout gate, improves a held-out case,
shows no regression, and matches the check-passing PR head and base.
The coding agent can propose and publish a draft. Neither candidate code
nor Alpha's assessment controls the approval.
