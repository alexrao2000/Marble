---
name: compact-metadata
description: Design and review compact interface metadata and familiar icon actions. Use for dates, timestamps, currency, repeated values, and familiar refresh, copy, clear or reset controls where an icon or symbol can carry the label.
---

Apply Marble's [compact metadata and icon action pattern](../../design-system/web/components.md#compact-metadata-and-icon-actions). Use the public harness path in the Marble loader if following the relative link from an installed skill.

Inspect repeated metadata and familiar controls in the actual view. When the meaning is recognizable, replace a redundant visible label with an icon or symbol, a visible value, and a concise hover/focus tooltip. Give the icon or action its own accessible name. Keep labels, units, scope and text on actions whose meaning would otherwise be ambiguous.

Reuse the icon, tooltip and focus primitives in `design-system/web/controls.css` or implement equivalent components in the project's UI framework. Check the tooltip on pointer hover and keyboard focus, its accessible name, and the alignment and readability of the value at normal and phone widths. Count applicable labels and pass/fail results in the UI verification evidence.
