---
name: always-commit
description: Commit completed repository changes and prefer landing them before reporting completion
metadata: 
  node_type: memory
  type: feedback
  originSessionId: bcb356c1-692c-4d12-a6dc-34826e360f3b
  modified: 2026-12-12
---

Always commit work to git. Do not leave generated files, scripts, or other deliverables in the scratchpad or other non-committed locations.

For repositories with a remote, land authorized changes on the default branch when the repository permits it. If the changes need a pull request, open one and merge it when permitted. Verify the remote branch or pull request before reporting delivery. A local commit is an intermediate step. Follow any explicit instruction to keep work local or stop for review.

The only exceptions to committing are:
- Files containing sensitive secrets (API keys, credentials, passwords)
- Personal machine or cloud configuration and sensitive audit evidence; keep these local, per [the repository privacy rule](feedback_keep_personal_setup_out_of_repositories.md)
- Large datasets that are not yet gitignored

**Why:** Work that is not committed is invisible to the user and to other sessions. The user has lost work multiple times because changes lived only in ephemeral locations. Committing is the default; not committing requires a reason.

**How to apply:** Commit completed, coherent work after its relevant checks. Group related implementation and test edits into that unit, following the [development cadence preference](feedback_implementation_and_test_cadence.md). Use the scratchpad only for truly temporary intermediates that have no value after the current step completes.
