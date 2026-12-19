---
name: codex-browser-favicon-refresh
description: An open Codex in-app browser tab requested a newly declared PNG favicon after showing a globe with a previously missing icon
metadata:
  type: observation
  group: agent-tools
  index: An open Codex browser tab requested a PNG at a fresh favicon URL
  subject: Codex desktop in-app browser
  observed: 2026-12-03
  status: active
  recheck_after_days: 30
---

## Observed

A Codex in-app browser tab showed the globe placeholder. Reloading with a
newly declared PNG favicon produced a request to its asset URL.

## Evidence

The earlier ICO route had returned 404 while a previous server process was
running. After a restart, a manual request returned the ICO, and the tab's
document declared it. The next tab reload produced no ICO request in the
server log. After the page declared a PNG at a fresh URL, the same tab requested
that URL immediately after the document request. The earlier 404, the URL
change, and the format change are all possible contributors. The visible tab
strip was outside the available inspection surface.

## Re-check

In a disposable local page, log requests while a tab reloads after an icon
route changes from missing to served. Then change the icon URL and reload.
Compare ICO and PNG at fresh URLs if the format distinction matters.

## Apply

Check the open tab's icon declaration and the server's request log when a
site icon remains a globe. A fresh URL for a small PNG is a low-cost recovery
when an icon was previously missing.

## History

- 2026-12-03 — Measured the favicon requests before and after the update.
