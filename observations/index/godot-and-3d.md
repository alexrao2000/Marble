# Godot and 3D assets

Active observations about Godot engine, exports and headless tests; Blender; 3D asset packs.

- [Godot Web Compatibility may ignore a directional light’s mask](../godot-compatibility-directional-light-mask.md) — Godot 4.5.1 Web Compatibility on headless Chromium with ANGLE Metal · observed 2026-12-12 · compare two masked mesh layers with directional and omni fills
- [Godot built-in D-pad directions listen to controller 0](../godot-built-in-controller-bindings.md) — Godot 4.5.1 macOS InputMap · observed 2026-12-11 · compare default actions with device 0, device 2, and an any-device binding
- [Godot macOS ZIP exports can share the same staging bundle](../godot-macos-zip-staging.md) — Godot 4.5.1 macOS exporter · observed 2026-12-04 · compare simultaneous exports with a shared and separate TMPDIR
- [Godot logs when a lambda captures a freed node](../godot-freed-lambda-capture.md) — Godot 4.5.1 GDScript on macOS · observed 2026-12-04 · compare direct and weak captures after freeing a node
- [Godot headless ImageTexture readback can retain the initial pixels](../godot-headless-image-texture-update.md) — Godot 4.5.1 headless on macOS · observed 2026-12-03 · compare in-place updates with fresh textures
- [Godot embedded-window removal can emit an input error](../godot-embedded-dialog-input-removal.md) — Godot 4.5.1 embedded Window · observed 2026-12-02 · defer detaching a dialog during its pointer callback
- [Godot Web logs missing interface lookups](../godot-web-missing-interface-log.md) — Godot 4.5.1 JavaScriptBridge · observed 2026-12-02 · register the window object before lookup
- [Godot hover callbacks can see the previous button state](../godot-button-hover-signal-order.md) — Godot 4.5.1 Control and BaseButton · observed 2026-12-02 · use the signal direction for immediate hover previews
- [Blender background Metal initialization can crash in the workspace sandbox](../blender-macos-sandbox-metal-init.md) — Blender 4.5.12 LTS / macOS 27.0.1 · observed 2026-12-01 · retry through authorized background execution
- [Godot spring-arm clearance follows physics updates](../godot-spring-arm-turn-clearance.md) — Godot 4.5.1 headless on macOS · observed 2026-12-01 · query the updated viewing direction for same-frame camera clearance
- [Godot stopped animation may have an invalid cursor](../godot-stopped-animation-cursor.md) — Godot 4.5.1 on macOS · observed 2026-11-30 · an assigned clip can survive stop while its time cannot be queried
- [Godot embedded dialogs can retain an oversized form](../godot-embedded-dialog-initial-wrap.md) — Godot 4.5.1 embedded AcceptDialog · observed 2026-11-25 · check the bounds of both the window and form controls
- [Godot viewport listeners can see an old Control size](../godot-viewport-before-control-resize.md) — Godot 4.5.1 SubViewport and anchors · observed 2026-11-24 · update dependent geometry after the affected Control lays out its children
- [Godot JSON and literal numbers can compare unequal inside containers](../godot-json-container-numeric-equality.md) — Godot 4.5.1 GDScript · observed 2026-11-24 · compare imported tile positions as integers
- [Godot reference-counted IDs can be negative](../godot-refcounted-instance-id-sign.md) — Godot 4.5.1 GDScript · observed 2026-11-24 · compare live object identities without a positive-sign assumption
- [Godot Web splash can copy imported texture pixels](../godot-web-splash-imported-pixels.md) — Godot 4.5.1 Web exporter · observed 2026-11-23 · compare decoded export pixels when changing image formats
- [Godot tween steps can return true after owner deletion is queued](../godot-tween-queued-owner-custom-step.md) — Godot 4.5.1 Tween · observed 2026-11-21 · verify endpoint and actual cleanup separately from the step return
- [Godot stopped audio does not retain pause state](../godot-stopped-audio-pause-state.md) — Godot 4.5.1 AudioStreamPlayer · observed 2026-11-21 · distinguish silent stopped voices from paused playback
- [Godot paused library growth can crash a later stop](../godot-paused-library-growth-stop-crash.md) — Godot 4.5.1 AnimationPlayer · observed 2026-11-21 · stop before mutating the sampled animation library
- [Godot exported wrappers need editable declarations for nested attachments](../godot-export-instanced-attachments.md) — Godot 4.5.1 scene export · observed 2026-11-05 · project loading alone did not detect dropped sockets
- [Quaternius Standard base-character normal URIs are mismatched](../quaternius-standard-eye-normal-uri.md) — Universal Base Characters Standard · observed 2026-11-05 · use the verified adjacent Godot normal textures
- [Godot physics-frame input pulses can erase attack edges](../godot-physics-frame-input-pulses.md) — Godot 4.5.1 headless · observed 2026-11-04 · hold injected presses across full physics ticks
- [Godot background native capture can wait for redraw](../godot-macos-background-capture.md) — Godot 4.5.1 / macOS 27.0.1 · observed 2026-10-29 · timers continue while frame_post_draw waits; explicit force_draw completes the capture
- [Godot headless MultiMesh readback returns defaults](../godot-headless-multimesh-readback.md) — Godot 4.5.1 headless · observed 2026-10-29 · individual transform/color getters return defaults; bulk buffers retain submitted data
- [Godot initial timers can precede tween updates](../godot-initial-timer-before-tween.md) — Godot 4.5.1 headless · observed 2026-10-29 · short startup timers are not evidence that new tweens advanced; observe process frames
- [Godot headless audio needs a mixer drain before immediate test exit](../godot-headless-audio-shutdown.md) — Godot 4.5.1 headless · observed 2026-10-29 · imported WAV playback can survive one-frame shutdown; explicit stop plus 200 ms drain clears it
- [Godot sphere primitives include collapsed pole triangles](../godot-spheremesh-collapsed-poles.md) — Godot 4.5.1 SphereMesh · observed 2026-10-29 · filter zero-area pole triples before strict topology/normal checks
- [Godot preload call site can retain visual resources at shutdown](../godot-preload-shutdown-retention.md) — Godot 4.5.1 / Poem · observed 2026-10-30 · direct shared-backdrop preload leaks in this dependency graph; runtime load exits cleanly
- [Godot sandbox log rotation can crash before script startup](../godot-sandbox-log-rotation.md) — Godot 4.5.1 / macOS sandbox · observed 2026-11-29 · explicit writable --log-file avoids the measured default-user-log failure
- [Godot billboard label bounds expand into cubes](../godot-label-billboard-bounds.md) — Godot 4.5.1 headless · observed 2026-10-30 · culling AABBs overestimate lettering; generated triangles retain the text quad
- [Godot billboard sprite bounds expand into cubes](../godot-sprite-billboard-bounds.md) — Godot 4.5.1 Sprite3D · observed 2026-12-12 · use the item rectangle for fitted mesh geometry
- [Godot headless pointer injection uses physical window coordinates](../godot-headless-pointer-coordinates.md) — Godot 4.5.1 headless · observed 2026-10-30 · a 64×64 Window can back a 1440×900 logical viewport; explicit test Window sizing fixes dispatch
- [Godot headless gradient readback depends on early binding](../godot-headless-gradient-readback.md) — Godot 4.5.1 headless · observed 2026-10-30 · early RID/material binding can produce null readback; later gradient changes can retain stale pixels
- [Godot paused crossfades need clock advancement](../godot-paused-crossfade-seek.md) — Godot 4.5.1 AnimationPlayer · observed 2026-11-05 · seek-only paused sampling can retain the outgoing pose
