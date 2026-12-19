---
name: codex-projectless-workspace-folders
description: Codex Desktop puts local chats outside projects in date folders under the configured chat root.
metadata:
  type: observation
  group: agent-tools
  index: Codex creates dated folders for chats outside projects
  subject: Codex Desktop 26.1120.50957 on macOS
  observed: 2026-11-29
  status: active
  recheck_after_days: 30
---

## Observed

A local chat started outside a project gets a working folder under the configured chat root. The app adds a date folder and a name based on the opening prompt. Some chat paths also create work and outputs subfolders. The installed build falls back to Documents/Codex in the user's home directory when no root is configured.

## Evidence

Compared dated folders on disk with the working directories and creation times in the local Codex chat database. Then ran the installed app bundle's path builder against an in-memory filesystem with the setting unset and with a home-directory override. Both cases produced a dated, prompt-named folder under the expected root. The split-directory flag controlled creation of work and outputs.

## Re-check

Check Settings → General → Folder for chats outside projects against the working directory of the next local chat started outside a project. To verify the fallback without changing settings or creating a chat, find projectlessWorkspaceRoot in the installed app.asar and test the workspace path builder with a mock filesystem.

## Apply

When date folders appear in the home directory, inspect the desktop projectlessWorkspaceRoot setting in the local Codex config. For an existing project, start the chat from that project's folder.

## History

- 2026-11-29, Codex Desktop. Recorded the saved setting and the installed path builder's behavior.
