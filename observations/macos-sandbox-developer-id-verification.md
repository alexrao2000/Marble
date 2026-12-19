---
name: macos-sandbox-developer-id-verification
description: The managed workspace sandbox rejected the same pinned Developer ID app signature that macOS verified outside the sandbox.
metadata:
  type: observation
  group: systems
  index: Managed sandbox can reject a valid Developer ID signature
  subject: macOS codesign with Codex workspace sandbox and Godot 4.5.1
  observed: 2026-12-12
  status: active
  recheck_after_days: 14
---

## Observed

For the Godot 4.5.1 bundle used by Poem, strict signature verification inside the managed workspace sandbox reported an invalid arm64 signature. The same bundle verified outside the sandbox.

## Evidence

Compared all 80 regular files and symlinks in the installed bundle to the local release ZIP. The content matched. `codesign --verify --strict` in the workspace sandbox reported `invalid signature (code or signature have been modified)`. The sandboxed display reported `Authority=(unavailable)`. Running `/usr/bin/codesign --verify --strict --verbose=2` outside the sandbox reported `valid on disk` and `satisfies its Designated Requirement`. The same executable printed `4.5.1.stable.official.f62fdbde1` with `--headless --version`. No bundle files changed between the checks.

## Re-check

Run `codesign --verify --strict --verbose=2` on the same known bundle inside and outside the workspace sandbox. Record both return codes and whether the file content matches its original archive.

## Apply

When verifying a third-party Developer ID bundle after a sandboxed failure, compare a trusted local copy and rerun the signature check outside the sandbox through the authorized execution path. This keeps the original signature intact and distinguishes the verification environment from a corrupted archive.

## History

- 2026-12-12 · Codex · Compared both verification modes on the pinned Godot bundle after matching every archived entry.
