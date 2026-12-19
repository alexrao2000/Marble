---
name: godot-compatibility-directional-light-mask
description: Godot 4.5.1 Web Compatibility can light masked scenery with a directional light while an omni light isolates the model.
metadata:
  type: observation
  group: godot
  index: Godot Web Compatibility may ignore a directional light’s mask
  subject: Godot 4.5.1 Web Compatibility on headless Chromium with ANGLE Metal
  observed: 2026-12-12
  status: active
  recheck_after_days: 30
---

## Observed

In Poem’s Web Compatibility build, a directional light set to a character-only layer still brightened the model viewer’s scenery. An omni light kept the sampled roof at its base brightness and lifted the values on the character’s armor and shield.

## Evidence

Captured Captain Strake in the same 720 × 680 Lowwater close-up in three local builds. Mean 8-bit luma from the same rectangular roof region was 149.56 with no fill, 171.67 with a directional fill, and 149.59 with an omni fill. Armor luma was 19.48, 25.51, and 24.79 respectively. The model and scenery reused their positions, meshes and chapter lighting. Each test light used the same character layer and the world stayed on its ordinary layer. [The upstream report describes the directional-light issue](https://github.com/godotengine/godot/issues/103595).

## Re-check

In a Web Compatibility build, place two matte meshes on different layers under a fixed key light. Take a screenshot with no fill, then enable a directional fill with only one mesh’s layer in its cull mask. Repeat with an omni fill whose radius includes both meshes. Compare the same patch of each mesh.

## Apply

Use a masked positional light when a model-only fill must leave its backdrop at the chapter’s lighting in the Compatibility renderer. Verify the rendered scene as well as the serialized layer settings.

## History

- 2026-12-12 · Codex · Compared no fill, directional fill and omni fill in one authored model preview.
