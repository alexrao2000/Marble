---
name: blender-macos-sandbox-metal-init
description: Blender background startup can segfault in Metal detection under the Codex workspace sandbox on macOS
metadata:
  type: observation
  group: godot
  index: Blender background Metal initialization can crash in the workspace sandbox
  subject: Blender 4.5.12 LTS arm64 on macOS 27.0.1 with Codex workspace-write sandbox
  observed: 2026-12-01
  status: active
  recheck_after_days: 45
---

## Observed

Blender in background mode exited with SIGSEGV in Metal backend detection before running the Python mesh generator. The identical background command completed outside the workspace-write sandbox.

## Evidence

Blender 4.5.12 was invoked with `-b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 --python SCRIPT -- ARGS`. The sandboxed run exited with code 139 and reported `supports_barycentric_whitelist`, `MTLBackend::metal_is_supported` and `GPU_backend_type_selection_detect` in its backtrace. The same Blender executable, arguments, working directory and input files succeeded through the managed escalation path. Blender's CLI lists Metal as the only supported GPU backend on this installation. The comparison establishes the startup failure and workaround. It does not identify the individual blocked system permission.

## Re-check

Try `/Applications/Blender.app/Contents/MacOS/Blender -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 --python-expr 'print("Background startup OK")'` inside the sandbox, then compare with an authorized run outside it. Check whether the process reaches Python and whether a crash trace names the same Metal functions.

## Apply

Use background mode and keep the job scoped to the project input and output. If startup fails in Metal detection before the script runs, retry through the managed escalation path when authorized. A GUI launch is unnecessary.

## History

- 2026-12-01. Codex reproduced the sandbox failure and a successful authorized background run while fitting a character mesh.
