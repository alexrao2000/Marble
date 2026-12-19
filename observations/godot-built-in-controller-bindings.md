---
name: godot-built-in-controller-bindings
description: Godot 4.5.1's built-in UI D-pad actions bind device 0, and default Accept and Cancel list no controller buttons.
metadata:
  type: observation
  group: godot
  index: Godot built-in D-pad directions listen to controller 0
  subject: Godot 4.5.1 stable macOS headless InputMap
  observed: 2026-12-11
  status: active
  recheck_after_days: 180
---

## Observed

The default `ui_up`, `ui_down`, `ui_left`, and `ui_right` joystick buttons use `device=0`. `ui_accept` and `ui_cancel` start with only keyboard events. An ordinary `InputEventJoypadButton` from device 2 initially fails the `ui_down` action check even though the same button from device 0 succeeds.

## Evidence

Loaded an unmodified input map in 4.5.1 stable (`f62fdbde1`) with a headless `SceneTree` on macOS. `InputMap.action_get_events(&"ui_down")` returned one `InputEventJoypadButton` on device 0. Calling `is_action_pressed(&"ui_down")` on a pressed Down event returned true at device 0 and false after changing only its device to 2. Appending a D-pad Down binding on device `-1` kept both bindings visible and made the same device 2 event return true. A GUI regression using device 2 also passed after the change.

## Re-check

Run a headless `SceneTree` script in a project without an `[input]` override. Enumerate `InputMap.action_get_events()` for `ui_*` actions. Send a pressed `JOY_BUTTON_DPAD_DOWN` with device 0, then with 2, and compare `is_action_pressed(&"ui_down")` before and after adding an event with `device=-1`.

## Apply

If more than one device may be assigned, explicitly register the supported controller buttons on any device (`-1`). Preserve the existing keyboard bindings. Verify against Godot's focused GUI with a simulated nonzero device.

## History

- 2026-12-11 · Codex · Measured default and appended mappings while adding Poem's controller controls.
