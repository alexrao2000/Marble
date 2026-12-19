---
name: chrome-fixed-viewport-scrollbar-gutter
description: A stable root scrollbar gutter can reduce the positioning width of a fixed element without reducing clientWidth in headless Chrome.
metadata:
  type: observation
  group: browsers
  index: A stable scrollbar gutter can offset fixed positioning in Chrome
  subject: Chrome 158.0.8127.109 on macOS
  observed: 2026-12-12
  status: active
  recheck_after_days: 90
---

## Observed

A fixed-position element inset 16 px from the right was 15 px farther left with a stable root scrollbar gutter. The reported document client width stayed the same.

## Evidence

In headless Chrome at a 1320 px viewport, a short, standards-mode page contained one fixed element with `right: 16px`. With `html { scrollbar-gutter: auto }`, its bounding rectangle's right edge was 1304 px. With `stable`, it was 1289 px. Both `innerWidth` and `document.documentElement.clientWidth` were 1320 px in both cases. The same offset reproduced in Sphere's drag and resize browser checks.

## Re-check

Set the root gutter to `auto` and then `stable` in a short page with a right-inset fixed element. Compare its bounding rectangle, computed right inset, and document client width.

## Apply

For precise drag or resize coordinates on a body-level fixed panel with a resolved right inset, measure the panel's fixed containing width as the bounding rectangle's right edge plus the computed inset. The measurement uses the same coordinate system as the pointer.

## History

- 2026-12-12 · Codex · Recorded the Sphere regression and verified it on a minimal page.
