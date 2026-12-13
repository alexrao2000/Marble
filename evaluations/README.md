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

Keep the log append-only. Add later evidence as a new check. Keep real
prompts, screenshots, private names, and provider logs in ignored local
storage. Use a synthetic reproduction or a non-identifying evidence summary
in the committed record.

Run `python3 -m unittest discover -s evaluations` to check the ledger and
report logic. Run the behavioral replay named in an individual record when
reviewing its outcome.
