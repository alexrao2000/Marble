---
name: compact-metadata
description: Design and review concise UI copy, title-case labels, data formatting, compact metadata, and familiar icon actions. Use whenever building or reviewing a user interface, especially dashboards, tables, filters, and controls.
---

Apply Marble's [compact metadata and icon action pattern](../../design-system/web/components.md#compact-metadata-and-icon-actions). Use the public harness path in the Marble loader if following the relative link from an installed skill.

Review every authored visible label in Title Case. If a label sounds awkward in Title Case, first try removing it. If its explanation is useful, use a recognizable icon with an accessible name and a hover/focus tooltip. Keep the shortest necessary visible labels for unfamiliar actions, fields, and safety-critical states. Preserve authored content, proper names, data values, and actionable errors in their natural formats.

Keep values compact and consistently formatted for the product's locale and domain: dates and times, currencies, percentages, quantities, and durations. Keep necessary units and precision visible. Use spacing, alignment, or separate columns to group distinct metadata; avoid chains of middle-dot separators. Keep explanatory sentences in contextual help or tooltips when the meaning is clear without them.

For content that needs visible natural-language text, derive its treatment from its role and its relationship to nearby content. Give equivalent names, excerpts, dates, and other repeated fields a consistent typeface, size, weight, color, and placement within the product theme. Differentiate related roles through typography, tonal contrast, spacing, alignment, or a shared container. For example, a primary name can use the theme's medium-weight text while its date uses a compact locale-formatted secondary style with tabular numerals. Choose the treatment for the whole collection and preserve semantic state colors. Review actual adjacent values rather than styling each string independently.

When labels repeat, identify their shared entity before arranging text. Show the entity name once across its related columns or rows, encode the child roles with concise labels or recognizable icons, and place secondary values on a separate, quieter line. Give the primary name a deliberate readable width and a bounded line count with its full value available on hover, focus or selection. Let dense comparisons scroll within their container or reflow on smaller screens. Check real long names next to short ones: headings should share a stable starting edge, relationships should scan without reading repeated phrases, and the text should never break into narrow word stacks.

Reuse the icon, tooltip and focus primitives in `design-system/web/controls.css` or implement equivalent components in the project's UI framework. Check the actual rendered labels, formatted values, separators, tooltip on pointer hover and keyboard focus, accessible name, and readability at desktop and phone widths. Record applicable labels and pass/fail evidence.
