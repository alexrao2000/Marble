---
name: claude-code-path-selects-old-js-cli
description: An older npm wrapper earlier on PATH failed on Node 26 while the native Claude Code executable handled a structured reply
metadata:
  type: observation
  group: agent-tools
  index: Claude Code PATH can select an older JavaScript CLI
  subject: Claude Code npm 2.0.1 on Node.js 26.7.0 and native Claude Code 2.1.197 on macOS arm64
  observed: 2026-12-11
  status: active
  recheck_after_days: 14
---

## Observed

The npm 2.0.1 JavaScript entry point failed during `--version` startup on Node.js 26.7.0 with a TypeError reading `prototype`. A separately installed native 2.1.197 executable printed its version directly, reported a signed-in session, and returned the requested JSON from a one-turn structured-output probe.

## Evidence

Compared two `claude` entries on the same host. The older entry resolved to a JavaScript file and the newer one resolved to an arm64 Mach-O executable. The same synthetic structured probe passed when invoked as the native executable. The startup result alone does not isolate the old wrapper's dependency incompatibility.

## Re-check

Use `whence -a claude` or `which -a claude` to list candidates. Run each candidate directly with `--version` and look at `file -L <candidate>` if the results differ. A successful version probe requires no model call.

## Apply

For a provider smoke test, put the verified native CLI directory first on PATH for that command. Invoke the application's Node executable by absolute path when it needs a different Node installation. This avoids changing the user's global PATH or installing software.

## History

- 2026-12-11 — Measured both entry points and checked one synthetic structured reply with the native CLI.
