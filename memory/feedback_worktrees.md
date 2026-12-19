---
name: feedback-worktrees
description: "Check for another session before any git work; if there is one, take a worktree before the first commit, and always stage explicit paths"
metadata:
  node_type: memory
  type: feedback
  modified: 2026-12-19
---

Before the first git operation, check whether another agent is working in the checkout. If one is,
create a worktree and work there, before your first commit. If none is, work in the checkout. A
worktree isolates parallel sessions. It is not a default for each task or PR.

**Why:** Alex, 2026-08-12: "a smart agent will only spin one up if there is work currently being
done." He dislikes piles of worktrees, but they are cheap and deletable, and a collision costs far
more. The check is the part that must not be skipped. On 2026-08-18 a concurrent session switched
the shared checkout's branch mid-task and left its own unstaged edit in the tree. Nothing announces
a branch switch, so waiting for a conflict is too late: a `git add -A` at that moment would have
committed the other session's work.

**How to apply:**
- Signs of another session: a branch you did not check out, uncommitted changes you did not make,
  commits with no matching turn in this session, or a `.git/worktrees` list that has grown. Say
  what you found, then run `git worktree add ../<project>-<slug> <branch>`.
- In any checkout, stage explicit paths (`git add <path>`), never `git add -A`. Re-read
  `git branch --show-current` before each commit, rebase or push.
- If you must move someone's unstaged work, put it back exactly where it was
  (`git stash push -- <path>`, then `git stash pop` on their branch) before moving on.
- Delete the worktree and its branch when the work merges, per
  [[feedback_delete_branches_after_merge]].
- `gh stack` does not find its `.git/gh-stack` state from inside a worktree. Finish an existing
  stack there with `git rebase` and `git push --force-with-lease`. The PR bases on GitHub are
  already correct, so this is not the hand-rolled stack [[feedback_stacked_prs_use_gh_stack]]
  warns about.

Worktrees isolate files, not remote branches. They do not fix a PR that merged into the wrong
parent; that is the stacked-PR rule's problem.
