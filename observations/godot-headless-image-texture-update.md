---
name: godot-headless-image-texture-update
description: Godot 4.5.1 headless ImageTexture readback can retain the initial pixels after update or set_image.
metadata:
  type: observation
  group: godot
  index: Godot headless ImageTexture readback can retain the initial pixels
  subject: Godot 4.5.1 stable official headless renderer on macOS
  observed: 2026-12-03
  status: active
  recheck_after_days: 30
---

## Observed

In a headless script, `ImageTexture.get_image()` returned the source pixels from initial construction after a call to `update()` or `set_image()`. A new texture initialized directly from the replacement image returned the replacement pixels. This measurement covers CPU readback in headless Godot.

## Evidence

Godot 4.5.1.stable.official.f62fdbde1 on macOS. For both `Image.FORMAT_L8` and `Image.FORMAT_RGBA8`, create a black 4 × 4 image with no mipmaps and create an `ImageTexture` from it. Prepare a second white image of the same size and format. After `update(white)` or `set_image(white)`, `get_image().get_pixel(1, 1)` returned `(0, 0, 0, 1)`. `ImageTexture.create_from_image(white).get_image().get_pixel(1, 1)` returned `(1, 1, 1, 1)` in the same run. Neither call logged an image or texture error. The [Godot 4.5 `ImageTexture` reference](https://docs.godotengine.org/en/4.5/classes/class_imagetexture.html) describes both updates without specifying this headless readback behavior.

## Re-check

Run the same 4 × 4 black-to-white comparison for both methods with `--headless`, including the fresh texture control. If the methods return the updated pixels under headless Godot, rerun in both formats before retiring this entry.

## Apply

For headless checks of a dynamic texture, read the source image used for the upload, or create a fresh texture when replacement is inexpensive. Use the actual renderer to test how an in-place upload appears in the game.

## History

- 2026-12-03 — Measured stale headless readback from both update methods in both formats. Creating a fresh texture from each white image returned the expected pixels.
