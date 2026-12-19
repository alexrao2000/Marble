---
name: chrome-extension-toolbar-popup-viewport-width
description: A Chrome toolbar popup using a viewport-relative body width opened far narrower than its intended width.
metadata:
  type: observation
  group: browsers
  index: Chrome toolbar popups can shrink with a viewport-relative body width
  subject: Chrome 158.0.8127.109 on macOS
  observed: 2026-12-11
  status: active
  recheck_after_days: 90
---

## Observed

A Chrome toolbar action popup with `body { width: min(360px, 100vw); }` opened at 132 CSS px for the tested content. The title wrapped and extended past the viewport. The same popup opened at 360 CSS px with `body { width: 360px; max-width: 100%; }`.

## Evidence

Loaded an unpacked Manifest V3 extension in a disposable macOS Chrome profile. Opened its toolbar popup through [`chrome.action.openPopup()`](https://developer.chrome.com/docs/extensions/reference/api/action#method-openPopup) and measured `innerWidth`, document scroll width, and the title bounds in the popup target. Both variants used the same content, including a title, status paragraph, and buttons. With the viewport-relative declaration, `innerWidth` was 132, the scroll width was 133, and the title ended at about 132.94 CSS px. With the fixed width and percentage cap, the viewport and scroll widths were both 360 CSS px. The updated document also fit a 280 CSS px viewport when opened in a regular tab.

## Re-check

Load a toolbar popup with a short title and buttons in a disposable profile. Open the toolbar action and measure its viewport width. Change only the body sizing from `width: min(360px, 100vw)` to `width: 360px; max-width: 100%`, reload the extension, and repeat the measurement. Record the two widths and the Chrome version.

## Apply

Give the body a concrete preferred width and use a percentage cap for narrow views. Verify the dimensions in the toolbar popup so its browser-selected width is part of the test.

## History

- 2026-12-11 — Codex measured both width declarations in the same toolbar popup on macOS Chrome.
