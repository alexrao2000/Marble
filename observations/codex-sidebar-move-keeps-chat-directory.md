---
name: codex-sidebar-move-keeps-chat-directory
description: Moving a local Codex chat to another sidebar project can leave its existing worktree as the chat’s working directory.
metadata:
  type: observation
  group: agent-tools
  index: A sidebar project move can leave a chat bound to its old worktree
  subject: Codex desktop on macOS, local Git worktree and sidebar project move
  observed: 2026-12-14
  status: active
  recheck_after_days: 30
---

## Observed

Moving a local worktree chat to the main checkout’s project in the sidebar did not update the chat’s working directory. After the linked checkout was removed, the chat showed “Current working directory missing.” The main checkout was still present and clean.

## Evidence

The project-move tool confirmed the new local project. The linked checkout was then removed after both checkouts matched the remote branch. The old worktree attachment was unlinked. The next turn still listed the removed directory as the chat’s workspace root, and the app displayed the missing-directory warning. A separate filesystem check confirmed the old path was gone and the main checkout remained clean.

## Re-check

On an opt-in disposable worktree chat, move it to the main checkout’s sidebar project and compare the next turn’s working directory with the original worktree. Both paths can remain on disk for the comparison.

## Apply

Before removing a worktree that a chat must keep using, use the desktop app’s Hand off control to move it to Local and verify the new working directory. If the worktree is already gone and Hand off is unavailable, keep the transcript and resume from the main checkout using the project handoff notes. [Codex worktree documentation](https://learn.chatgpt.com/docs/environments/git-worktrees#option-2-handing-a-chat-off-to-local)

## History

- 2026-12-14, Codex desktop. Recorded the unchanged workspace root and confirmed that the main checkout was clean after removal of the linked worktree.
