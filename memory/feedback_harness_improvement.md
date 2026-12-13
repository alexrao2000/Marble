---
name: feedback-harness-improvement
description: Improve the harness during ordinary work by turning feedback and repeated friction into verified changes.
metadata:
  type: feedback
---

Look for improvements while doing the current task and during its final check.
Use explicit corrections, repeated friction, and measured failures to decide
what to carry forward. Fix small issues within scope when you find them.

1. Check the current guidance and the path that was supposed to apply it. If a
   rule already exists, fix the missing application, stale guidance, or missing
   check. Update a rule when the user's latest feedback clearly supersedes it.
2. Put the change where future tasks will use it. Keep broad preferences in
   indexed memory, reusable UI guidance in the design system, repeated workflows
   in skills or tools, and reproducible failures in the affected project's
   regression tests. Keep temporary decisions and private project details local.
3. Verify that the original problem is fixed and that the durable change is
   discoverable or catches the same failure. Follow the loader's commit and
   sync instructions for shared changes.
4. Apply the same loop to the harness itself. If feedback exposes a flaw in how
   the harness learns or verifies changes, improve that step. Consolidate
   superseded guidance so the next task starts with a clear rule.

Use [the change-history report](../README.md#self-improvement-history) to review
what changed and how often. For substantive harness fixes, record the trigger
and the observable success condition in [the evaluation history](../evaluations/README.md).
Record the replay result and any later recurrence under the same issue.
When you can only verify the guidance itself, leave the behavioral outcome
inconclusive until a representative task is checked.

Keep the loop inside the user's scope and time budget. Persist explicit
preferences promptly. Generalize from a single incident only when the user
asked for a general rule or the evidence supports one.
