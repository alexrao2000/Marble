---
name: webkit-offline-file-navigation
description: Playwright WebKit's offline context blocks direct file navigation, including a minimal static HTML file
metadata:
  type: observation
  group: browsers
  index: WebKit offline emulation can block local HTML files
  subject: Playwright 1.62.1, bundled WebKit 26.5 revision 2336, macOS 27.0.1
  observed: 2026-12-01
  status: active
  recheck_after_days: 30
---

## Observed

In headless Playwright WebKit, navigating to a local HTML file with an offline context returned
`WebKit encountered an internal error`. The same file loaded in a normal context.

## Evidence

Opened a minimal HTML fixture and a standalone HTML application through `file://` in two contexts
from the same WebKit process. Both files loaded with `offline: false`, and the application's WebGL
view started. Both navigations failed with `offline: true`. A Chromium context with offline
emulation loaded the standalone file and ran its workflow without making any HTTP requests.
The Playwright API types describe offline emulation as a network setting.

## Re-check

Create a disposable HTML file containing a title. Open its `file://` URL with a normal Playwright
WebKit context and one created with `offline: true`. Compare the navigation result and title.

## Apply

For a WebKit standalone file check, open the file in a normal context and intercept HTTP and HTTPS
requests. Assert that the application works and that it makes no network requests.

## History

- 2026-12-01 — Reproduced the navigation error with two local files and a context toggle, then confirmed the standalone file opened in WebKit with offline emulation disabled.
