---
name: godot-spring-arm-turn-clearance
description: SpringArm3D get_hit_length retains the previous direction's obstruction distance until a physics update.
metadata:
  type: observation
  subject: Godot 4.5.1 headless on macOS
  observed: 2026-12-01
  status: active
  recheck_after_days: 90
---

## Observed

Rotating a SpringArm3D parent during a process frame can leave get_hit_length reporting the distance along the previous direction. Reading immediately after the turn returned the old distance, and the result changed after physics advanced.

## Evidence

An isolated Godot 4.5.1 scene placed a 0.4 m thick static wall at z = -1.5 m. The five-metre arm initially pointed along positive z. Its reported length was 5.0 m before the turn, 5.0 m after the parent turned 180 degrees in the same process frame, and 1.29 m after three physics frame signals. The wall had a different parent and stayed fixed. The class reference describes the length without specifying its update timing. [SpringArm3D class reference](https://docs.godotengine.org/en/4.5/classes/class_springarm3d.html).

## Re-check

Use a five-metre arm and a fixed wall 1.5 m behind the pivot. Wait until the arm is clear, turn its pivot to face the wall between physics ticks, and read the hit length immediately and again after advancing physics.

## Apply

If a custom camera changes its bearing during render updates and needs collision clearance for the same frame, cast a shape along the updated bearing before placing the camera. [Physics space shape queries](https://docs.godotengine.org/en/4.5/classes/class_physicsdirectspacestate3d.html).

## History

- 2026-12-01 — Codex reproduced the stale clearance with a fixed wall and an isolated SpringArm3D, after brief camera contacts appeared during quick turns in Coffin Princess.
