---
name: godot-button-hover-signal-order
description: Godot 4.5.1 BaseButton.is_hovered() can return the prior hover state inside a synchronous mouse_entered or mouse_exited callback.
metadata:
  type: observation
  group: godot
  index: Godot hover callbacks can see the previous button state
  subject: Godot 4.5.1 Control mouse signals and BaseButton hover state
  observed: 2026-12-02
  status: active
  recheck_after_days: 90
---

## Observed

A Button returned false from is_hovered() in its mouse_entered callback and true in mouse_exited. Querying after input dispatch returned true and false respectively.

## Evidence

A 600 × 350 root Window with a Button at (100, 100) repeated two cycles of mouse motion inside and outside its 100 × 60 bounds on Godot 4.5.1 macOS headless. Each signal fired once per transition. The callback results were reversed relative to the values read immediately after Window.push_input returned. In the matching Godot Web export of Poem, using is_hovered() in the signal callback inverted the Raise lantern preview. Using the entering or leaving signal as the state restored the expected overlay with the same mouse coordinates. The [BaseButton method](https://docs.godotengine.org/en/4.5/classes/class_basebutton.html#class-basebutton-method-is-hovered) and [Control signals](https://docs.godotengine.org/en/4.5/classes/class_control.html#signals) do not specify when the BaseButton hover bit changes relative to signal dispatch.

## Re-check

In a headless SceneTree, set root.size to Vector2i(600, 350), add a Button at (100, 100) of size (100, 60), and connect each hover signal to a direct read of button.is_hovered(). After a frame, send InputEventMouseMotion positions (150, 120) and (290, 230) with root.push_input(event, true), one per frame. Read is_hovered() again after each push_input. Use an explicit writable --log-file in a sandbox.

## Apply

Use the entering and leaving signals directly to maintain hover-dependent presentation in their callbacks. Track focus separately when the same presentation should respond to keyboard navigation.

## History

- 2026-12-02 — Codex isolated the order after correcting Poem's lantern preview in commit 58bd0e6. Browser rendering and explicit headless input both confirmed the behavior.
