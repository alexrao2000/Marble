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
