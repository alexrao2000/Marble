---
name: chromium-headless-preview-visibility
description: A hidden target in headless Chrome can report focus while suspending animation frames, and activating that target restores rendering.
metadata:
  type: observation
  group: browsers
  index: A hidden headless Chrome preview can report focus while frames pause
  subject: Chrome for Testing 156.0.8078.4 on macOS, headless new with DevTools Protocol
  observed: 2026-12-13
  status: active
  recheck_after_days: 45
---

## Observed

After another target took the active tab in an isolated headless instance, the original page reported `document.visibilityState === "hidden"` while `document.hasFocus()` still returned `true`. Its animation callbacks stopped. The original page resumed animation after `Page.bringToFront` on its own DevTools session.

## Evidence

A 720 × 680 Godot Web scene used the same browser build, saved state and Apple M4 ANGLE Metal renderer throughout. With the original target hidden by `Target.createTarget` for `about:blank`, the page recorded zero animation callbacks over 9.50 seconds. Eight observed intervals from a 30 ms JS timer were about 999–1,001 ms. Activating the original target made its visibility state `visible` and yielded 519 animation intervals in 9.51 seconds with a 16.7 ms median. A separate run that activated the target automatically before the first rendering wait produced 499 intervals in 9.52 seconds and returned to the game's tactical view. Both the hidden and active target checks reported focus. No background throttling flags were used. [Chrome's background timer documentation](https://developer.chrome.com/blog/timer-throttling-in-chrome-88).

## Re-check

Open a local page with a `requestAnimationFrame` counter and a short interval in an isolated headless Chrome browser. Connect to its DevTools page target. Create an active `about:blank` target with `Target.createTarget`, then read visibility, focus and callback counts from the original session. Call `Page.bringToFront` on that session and measure the same values again.

## Apply

Before timing playback or taking an input-driven capture in an owned headless preview, read `document.visibilityState`. Activate the preview target with `Page.bringToFront` if hidden and verify that it reports `visible`. Allow a short bounded wait for the visibility check before treating the first hidden response as a failure. This changes the active tab inside the isolated headless instance.

## History

- 2026-12-12. Codex compared the hidden, manually activated and automatically activated targets with the same browser build and battle.
- 2026-12-13. One packaged Godot review returned `hidden` on the immediate check after `Page.bringToFront` and exited. The review harness now checks for up to 1.5 seconds after activation. A new isolated packaged review completed. In twelve deliberately hidden `about:blank` target trials, all were visible on the first query 1–13 ms after activation. The intermittent game case did not recur in those trials.
