---
name: godot-embedded-dialog-input-removal
description: Detaching an embedded Godot 4.5.1 Window in its own Button.pressed callback can emit a viewport error during the same pointer event.
metadata:
  type: observation
  group: godot
  index: Godot embedded-window removal can emit an input error
  subject: Godot 4.5.1 embedded Window pointer input
  observed: 2026-12-02
  status: active
  recheck_after_days: 90
---

## Observed

A pointer release invoked the button's callback, detached its embedded Window, and emitted a viewport error after the callback. Deferring the detach completed the same lifecycle without that error.

## Evidence

A 600 × 350 root with gui_embed_subwindows enabled contained one 220 × 130 Window at (190, 100), with a Button at (21, 24) inside it. In Godot 4.5.1 on macOS headless, a synthetic pointer press and release at the button's center invoked pressed in both cases. The immediate root.remove_child(dialog) and queue_free() path printed the condition !is_inside_tree() from _push_unhandled_input_internal at scene/main/viewport.cpp:3510. Calling the same removal with call_deferred omitted the error. The root had no children after both runs. Poem's Web export emitted the same error on replacing its draft library from a template-button click. The [Node lifecycle documentation](https://docs.godotengine.org/en/4.5/classes/class_node.html#class-node-method-queue-free) describes freeing and detaching nodes without specifying this input-dispatch behavior.

## Re-check

Create that embedded Window and Button. Connect pressed to a closure that detaches and queues the Window for deletion. Call root.push_input(event, true) once for press and once for release, with a frame between them. Use root-space positions at the button center. Repeat with call_deferred on the closure and compare the engine log and final child count. Use a unique explicit --log-file in a sandbox.

## Apply

Defer rebuilding or detaching the embedded dialog until the input callback returns. Keep any result validation in the normal action handler so invalid input still leaves the dialog open.

## History

- 2026-12-02 — Codex isolated the warning during Poem's draft-library pointer review. Immediate and deferred controls both removed the dialog.
