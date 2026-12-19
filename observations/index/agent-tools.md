# Agent tools and model runtimes

Active observations about Codex desktop, its browser and connectors, computer use, the GitHub connector, Claude Code, Curie, Langfuse, Granola, connected presentations.

- [Local Codex browser transcripts retain tool results and screenshots](../codex-browser-transcript-artifacts.md) — Codex desktop local sessions · observed 2026-12-17 · pair browser call IDs with transcript outputs and decode a captured image
- [A sidebar project move can leave a chat bound to its old worktree](../codex-sidebar-move-keeps-chat-directory.md) — Codex desktop on macOS · observed 2026-12-14 · compare the next turn’s working directory after a project move
- [Langfuse image runtime recovered after a low-disk pull](../langfuse-image-runtime-after-low-disk-pull.md) — Langfuse 4.97.0, Docker Desktop Engine 29.9.2 · observed 2026-12-11 · compare Node and the sign-in route before and after re-pulling the pinned image
- [Claude Code PATH can select an older JavaScript CLI](../claude-code-path-selects-old-js-cli.md) — npm 2.0.1 and native 2.1.197 on macOS · observed 2026-12-11 · compare both executables with --version
- [Curie runner retries an unreachable model, then stays failed](../curie-runner-model-outage-retry.md) — Curie 0.17.8 skill-tier runner · observed 2026-12-09 · return 502 from the model endpoint and read /status afterwards
- [Curie with local Qwen3 could still emit reasoning with thinking disabled](../curie-ollama-disabled-thinking.md) — Curie 0.17.8 / Claude Agent SDK / Ollama 0.24.0 · observed 2026-12-08 · compare SDK settings and assistant blocks in a synthetic tool turn
- [An open Codex browser tab requested a PNG at a fresh favicon URL](../codex-browser-favicon-refresh.md) — Codex desktop in-app browser · observed 2026-12-03 · compare tab reload requests after a missing icon
- [Codex creates dated folders for chats outside projects](../codex-projectless-workspace-folders.md) — Codex Desktop 26.1120.50957 on macOS · observed 2026-11-29 · check the desktop chat folder setting when dates appear in the home directory
- [Codex commands can lose a background web server on exit](../codex-exec-background-server-lifetime.md) — Codex desktop command tool on macOS · observed 2026-11-24 · verify the listener after the launcher returns
- [Connected presentation snapshots can omit image bytes](../connected-presentation-snapshot-image-bytes.md) — Artifact Session presentations, runtime 26.1119.11507 · observed 2026-11-23 · validate exported media and rehydrate authorized originals when needed
- [Granola background actions can leave stale immediate snapshots](../granola-background-action-stale-state.md) — Granola macOS through Codex Computer Use · observed 2026-11-05 · check fresh state and the connector before repeating a mutation
- [CUA viewport overrides may affect a different bound tab](../cua-viewport-selected-tab.md) — Codex desktop in-app browser · observed 2026-11-03 · measure the intended tab after setting its viewport
- [GitHub issue search can return ordinary issues for an is:pr query](../github-issue-search-pr-qualifier.md) — Codex GitHub connector · observed 2026-11-01 · direct PR listing confirmed no open PRs
- [CUA live tab access can recover after a REPL reset](../cua-browser-user-repl-reset.md) — Codex desktop · observed 2026-10-30 · browser.user unavailable cleared after resetting JavaScript handles and rebinding the same tab
