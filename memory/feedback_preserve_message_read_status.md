---
name: feedback-preserve-message-read-status
description: Ask before accessing LinkedIn and preserve the unread state when reviewing messages.
metadata:
  type: feedback
---

Ask for explicit permission before accessing LinkedIn, including opening its
messaging interface. A request to update a tracker or gather context does not
by itself authorize LinkedIn access.

For any messaging service, establish whether opening a conversation changes
its read status or sends read receipts before doing so. Explain the effect and
obtain permission for a review that would change those states. If authorized,
record the original read status and conversation identifier before opening each
thread. Restore its original unread state when possible and verify the result.
If the original state cannot be established or restored, pause before opening
further threads and consult the user. Prefer existing collected data or a
non-mutating source when available.
