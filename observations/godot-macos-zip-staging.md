---
name: godot-macos-zip-staging
description: Concurrent macOS ZIP exports with the same basename can share the staging bundle despite distinct output directories
metadata:
  type: observation
  group: godot
  index: Godot macOS ZIP exports can share the same staging bundle
  subject: Godot 4.5.1 macOS exporter
  observed: 2026-12-04
  status: active
  recheck_after_days: 60
---

**Observed.** Two concurrent headless macOS exports to different output directories with the same ZIP basename used the same temporary application bundle. One logged a failed rename and reported the executable missing during Mach-O inspection.

**Evidence.** Both export commands had distinct absolute ZIP destinations and inherited the same macOS temp directory. The missing executable in the log was under that shared temp directory. A subsequent export with a fresh per-command `TMPDIR` staged its app bundle, entitlements and Lipo work inside that directory. The completed bundle passed strict code signing verification and a ZIP integrity check.

**Re-check.** Use a small disposable Godot project with a macOS export preset. Start two headless exports with the same basename into two scratch output directories. Inspect both logs and the temporary bundle paths. Repeat with separate per-command `TMPDIR` values and check each resulting bundle and archive.

**Apply.** Serialize exports with the same ZIP basename, or set a fresh writable `TMPDIR` for each concurrent exporter. A different ZIP output directory alone does not provide isolation. Check the archive and code signature before delivery.

**History.**
- 2026-12-04 Codex measured the shared bundle path and checked an isolated export.
