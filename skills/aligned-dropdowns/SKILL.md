---
name: aligned-dropdowns
description: Implement, edit and verify aligned dropdowns, native selects, searchable selects, and chevron indicators in application interfaces. Use when building or changing a view with dropdown filters or when a select trigger or arrow appears misaligned.
---

Apply Marble's [native select pattern](../../design-system/web/components.md#native-select) and searchable select when appropriate. Use the public harness path in the Marble loader if following the relative link from an installed skill.

Keep the control native where it meets the task. Reserve a fixed trailing icon column for the chevron and keep the label and icon vertically centered using layout or a centered wrapper. The fixed indicator box must remain inside the control when text grows, wraps or truncates. Keep the associated label, keyboard focus, selection and popup positioning intact.

At the applicable [desktop, docked-pane and phone viewports](../../design-system/viewports.json), measure the rendered trigger and chevron centers and the logical trailing inset using actual browser bounds. The vertical centers should differ by at most one CSS pixel. Exercise keyboard selection and a long option label; if the browser-owned arrow cannot be measured, record that the measurement is unavailable. Report the number of dropdowns checked and any failures.
