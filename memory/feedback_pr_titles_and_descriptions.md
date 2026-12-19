---
name: feedback-pr-titles-and-descriptions
description: "How to title and describe PRs and issues: title shapes, the Problem/Fix/Changes template, plain words for outside readers, and updating both when content changes"
metadata:
  node_type: memory
  type: feedback
  modified: 2026-12-19
---

Re-read this before sending a PR, issue, commit message or end-of-task report. Past failures came
from not re-reading the rule while drafting.

## Title

Name what the PR delivers. Never include the issue number or "closes".

- **Narrow change to one requirement or sprint task:** lead with its ID, then an imperative
  description. `API005 c10: withhold the caller field that redirects the provider`
- **Sprint- or scope-level PR, or work with no requirement ID:** the project tag plus a five to
  eight word noun phrase in Title Case. `[sample-project] Sprint 4: Text Embedding and New Question
  Tags as Heuristics`. Omit requirement IDs here.

Queue rows, statement numbers and observation numbers never belong in a title. Neither does a
status clause after a comma, such as "specified and unbuilt". Use the words a reader outside the
repository would use. "Harness" is Alex's word for the plan, gates and bookkeeping around a spec.

## Body

Every PR and issue body uses exactly these sections. Do not add others, such as "Detail", "What
this costs" or "Not done here". Put anything worth saying inside these three.

````
## Problem

One or two sentences on what is wrong and its real consequence. No lead-in.

## Fix

One short paragraph on what was done.

## Changes

**A full-sentence bolded lead-in saying what this change is and why it matters:**
```<lang>
the snippet, or the quoted spec text
```
A plain-sentence explanation. Repeat this block for every important change,
including tests and spec edits.

1430 tests passed, 0 failed, and ruff reported no issues.

Closes #365
````

- List every change a reader deciding whether to merge would want to see. Skip renamed variables
  and moved comments.
- Point out the line that fixes the problem, and say that the rest supports or proves it.
- Say which tests are new, what they cover and what they showed. Mention a failure before the fix
  only when it was measured. Test order follows [[feedback_implementation_and_test_cadence]].
- If there is no spec change, say so and why.
- Keep `Closes #N` at the bottom, because it closes the issue on merge. Use `Issue: #N` for an
  issue the PR does not close.

## Wording

This also applies to commit messages and chat reports.

- Write for a reader without your context. The first sentence says what happened.
- Use complete sentences with a subject and verb, including bullets and bolded lead-ins. "Three new
  tests:" leaves the reader guessing; "We added three new tests" does not.
- One idea per sentence. Split a sentence that needs a second clause to land.
- Expand each ID on first use: "ROUTE007 criterion 12", not `ROUTE007 c12`. Never cite a queue row.
- Avoid spec-tree words: unruled, gated, seam, band, destination, rented layer, a criterion
  "carrying" something. Say who has not decided what, and what happens meanwhile.
- Avoid "load-bearing", "which is what makes", "stated rather than discovered", "on its own
  reasoning", stacked em-dash clauses, and "X rather than Y" or "not just X" as a rhetorical frame.
  See [[feedback_no_contrastive_hedging]].
- When a decision is needed, list the options, the downside of each, and your pick with the reason.

## Keep both current

After any push that changes what a PR contains, update its title and body in the same pass. You have
standing permission, including for titles Alex wrote; keep his register. "Sprint 4 Spec and Harness"
became "Sprint 4 and 5 Spec and Harness". A comment about new commits does not replace the update,
and neither does telling him the title is stale.

**Why:** Alex corrected each of these, several more than once. He rewrote both Sprint 4 titles
because IDs and status clauses buried the subject. He asked for issue numbers to stay out of titles.
He set the body template after repeatedly rewriting PR bodies written in the spec tree's internal
style, and replied "IDK what point 2 means. Use english." to a chat report with the same problem. On
stale titles he said: "You have my blessing, in fact demand, to update titles and descriptions of
PRs when the content is updated."

Related: [[feedback_pr_shape_per_batch]] for one PR or many, and [[feedback_push_implies_pr]] for
checking a PR's state before pushing.
