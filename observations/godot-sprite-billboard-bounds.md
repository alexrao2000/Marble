---
name: godot-sprite-billboard-bounds
description: Sprite3D billboarding returns a camera-independent culling cube. Use the item rectangle and pixel scale when matching the drawn sprite.
metadata:
  type: observation
  group: godot
  index: Godot billboard sprite bounds expand into cubes
  subject: Godot 4.5.1 Sprite3D on macOS and Web Compatibility
  observed: 2026-12-12
  status: active
  recheck_after_days: 90
---

## Observed

A billboarded Sprite3D reports a symmetric culling box around its origin. Its rendered plane can have a different size and center. Deriving a matching mesh from the box made the replacement grow and jump down at the paper runner's defeat.

## Evidence

On Godot 4.5.1.stable.official.f62fdbde1, Poem's 122 × 124 runner frame had offset (-61, -16), pixel size 1/48 and x/y scale 49/122 and 50/124. The local AABB was a 4.5-unit cube centered at zero. Multiplying that box by sprite scale produced a 1.815-unit-high fragment. The projected replacement visibly grew in Chromium. Applying the same scale to the sprite's item rectangle yields a height of 50/48 units and preserves the frame's offset. The [Godot source](https://github.com/godotengine/godot/blob/4.5.1-stable/scene/3d/sprite_3d.cpp#L208-L252) shows how rendering expands the box for camera-independent culling.

## Re-check

Configure a Sprite3D with the measured dimensions and scale, then print `get_aabb()` and `get_item_rect()` after a process frame. Compare billboarding enabled and disabled. An exact replacement should have the same projected outline when switched into view in a running scene.

## Apply

Read `get_item_rect()` and multiply its size and center by `pixel_size` and the sprite's x/y scale when making a replacement part. Calculate the world center using the camera-facing basis. This uses one rectangle calculation and needs no copy of the sprite texture. The [Label3D observation](godot-label-billboard-bounds.md) covers the analogous choice for lettering.

## History

- 2026-12-12 — Codex measured the culling box and its effect on Poem's torn-paper animation.
