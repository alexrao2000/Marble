---
name: chromium-headless-preview-http-cache
description: A fresh headless Chromium profile can retain a full local Godot Web export in its HTTP cache after the browser exits, even when its loopback server supplied no cache header.
metadata:
  type: observation
  group: browsers
  index: Headless Chromium previews can retain the whole HTTP response on disk
  subject: Google Chrome for Testing 156.0.8078.4 headless on macOS
  observed: 2026-12-11
  status: active
  recheck_after_days: 60
---

## Observed

Booting a large game from a disposable loopback server left about 238 MiB in the new Chromium profile's HTTP cache. Serving the same build with `Cache-Control: no-store` left about 132 KiB and the title rendered in both cases. The launcher stopped the browsers after each run. Old profile folders still held their cache, and some retained a lock symlink whose PID was gone.

## Evidence

Two separate Playwright Chromium 1248 profiles loaded the same Godot Web build, both through a new local loopback port with hardware ANGLE. The same DevTools script waited for the title canvas, captured the title, then waited two seconds before closing each preview. At teardown, summing `Default/Cache/Cache_Data` gave 249,106,452 bytes with the default HTTP response and 135,188 bytes with `no-store`. A separate inventory measured 115.34 GiB of HTTP cache across 811 older `/private/tmp/poem-preview-*` profiles. Clearing only the regenerable HTTP cache at 228 known stopped profiles older than a day freed 28.14 GiB. The profile roots, origin storage, and captured review artifacts were kept.

## Re-check

Serve the same large local asset on loopback twice, starting a new temporary headless profile each time. On the second response add `Cache-Control: no-store`. Wait for both loads to finish, stop the previews, and compare only the bytes in each profile's `Default/Cache/Cache_Data`.

## Apply

Serve disposable preview assets with `Cache-Control: no-store` when repeat navigation and offline behavior are outside the test. Leave persistent player browsers and application caching policies alone. To reclaim space from old preview profiles, verify their ownership, exact temporary path, and inactive browser PID before clearing the regenerable HTTP cache. Preserve the other profile directories and review artifacts.

## History

- 2026-12-11 — Codex compared two Poem previews, measured the stale caches and verified that the preview server could avoid recording the full package.
