---
name: godot-stopped-animation-cursor
description: A stopped Godot AnimationPlayer can retain its assigned clip while its current time is invalid.
metadata:
  type: observation
  group: godot
  index: Godot stopped animation may have an invalid cursor
  subject: Godot 4.5.1 stable on macOS
  observed: 2026-11-30
  status: active
  recheck_after_days: 90
---

## Observed

An AnimationPlayer retained its assigned clip name after stop, but reading current_animation_position logged an engine error. Pause also cleared current_animation and is_playing, yet kept the last sampled position readable.

## Evidence

A SceneTree probe added one AnimationPlayer, an AnimationLibrary and a single one-second Idle clip. After assignment and stop, assigned_animation remained Idle while current_animation was empty and is_playing returned false. Playing reported Idle at 0 seconds. Seeking to 0.5 seconds then pausing again left current_animation empty and is_playing false, but reading current_animation_position returned 0.5. During actor construction the real engine emitted “AnimationPlayer has no current animation” when a skeleton modifier gated the cursor on assigned_animation alone. The clip, controller and node were live in both cases.

## Re-check

Repeat the probe with the same clip. Read the three public animation fields and the cursor after play, pause and stop. Compare whether assignment survives stop, whether the stopped cursor emits an error and whether the paused cursor retains the seek position.

## Apply

Query the cursor only while playing when the caller cannot distinguish pause from stop. Keep an explicit sample for intentional paused states, including seek-driven locomotion and a held contact.

## History

- 2026-11-30 — Recorded the single-clip play, pause and stop comparison after observing the error in a detached actor setup.
