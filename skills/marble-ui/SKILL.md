---
name: marble-ui
description: Apply Marble's interface reasoning and personal UI conventions when building, editing, debugging, or reviewing an existing web or app UI. Use for focused visual or interaction fixes, including motion, as well as new screens and redesigns.
---

Use the existing interface, project memory, and actual user request to set the scope. Activate relevant specialist skills once the affected interface is identifiable, before detailed source or screenshot exploration. Use the native skill mechanism when available or read the installed skill entrypoint. Load `compact-metadata` when labels, values, copy, icon actions, or neighboring text hierarchy are relevant. Load `aligned-dropdowns` when the affected view includes a select, dropdown, or its indicator.

Read the [Marble design system](../../design-system/README.md) using the public harness path from the Marble loader if the skill is installed elsewhere. Read applicable UI feedback from the personal memory index when available and the relevant design-system sections for geometry, grouping, depth, layout, or responsive behavior.

For an existing UI, inspect the rendered view and its current behavior before changing it. Identify the affected workflow, what currently works, and the relevant conventions. Preserve the product's established identity and behavior unless the change calls for reconsidering them. Apply creative direction to new screens and substantial redesigns.

For a localized change, concentrate on the affected component, its neighboring controls, and the related states. For a larger review, establish a concise rendered-observation checkpoint and prioritize concrete findings before opening more implementation detail. Reuse supplied browser captures and measurements when they establish the relevant state. Inspect pixels, crop images, or gather additional evidence to resolve a specific uncertainty. Use source landmarks or relevant code excerpts to scope implementation, and verify the resulting behavior independently.

When geometry can change, identify whether the user is allocating workspace or interacting with content. Preserve the surrounding workspace for temporary disclosure and data changes. Start with the control's native behavior. For each existing or proposed non-native effect in the affected interaction, identify the concrete intended user action it serves. Remove effects without sufficient justification, including inherited ones, and preserve unrelated working state. Prefer native popovers and dialogs where suitable. Check actual visibility before opening, after opening, and after dismissal, including Escape and focus restoration. Verify that the open overlay fits within each applicable viewport, accounting for both its size and anchor position. For intentional resizing, docking, or collapsing a pane, verify that the new allocation matches the action and keeps the surrounding layout usable.

Replay the relevant workflow on the running UI with representative data and states at applicable viewport profiles. Check the actual effect of the loaded conventions, including inherited elements in the affected scope. Fix relevant discrepancies and record concrete checks or contextual exceptions.

For stateful views, inspect motion through the transition, including tab and view switches, overlay entry and dismissal, selections and deliberate layout changes. Favor brief, coherent transitions that communicate the state change. Verify normal and reduced-motion behavior in the running interface.
