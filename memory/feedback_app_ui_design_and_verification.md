---
name: feedback-app-ui-design-and-verification
description: Design and check actual app workflows with representative data. Put frequent controls where people use them.
metadata:
  type: feedback
  modified: 2026-12-16
---

Start with the [Marble design system](../design-system/README.md). For a new UI
or a substantial redesign, apply [Creative direction](../design-system/README.md#creative-direction)
before choosing visual tokens or laying out the interface. Propose a distinctive,
useful product motif without waiting for the user to suggest one.

Build a consistent type hierarchy, spacing, and alignment around the work people
do most often. Use a few strong visual accents. Keep frequent choices next to the
work they affect and put setup-only options in settings. Use familiar interaction
patterns in the product's own visual language.

Before changing an existing surface, open the relevant design-system section
and inspect the current browser behavior. Check the same control in its related
surfaces, such as full, floating, and docked layouts. Preserve working behavior
there when applying a local fix.

Review the running app with representative data. Check first launch, a populated
main view, and switching between related views. Look for truncated names, overlapping
labels, awkward empty states, and lost reading positions or drafts. Fix problems
found in the actual flow, then recheck the affected screen. Use screenshots from
the running app as evidence when visuals are part of the deliverable.

Turn interaction feedback into focused browser checks on the integrated build.
Replay the steps that exposed the issue with realistic data and prior state.
After merging parallel changes, rerun the checks on the version being handed off.
Check desktop and phone widths and use reduced motion for applicable flows.
Measure intermediate positions for movement and settled bounds for layout.
A screenshot can document the result. Check the behavior in the browser too.
Reload the exact preview URL after changing a served asset or component. For
new reply content or saved UI state, open an older record and exercise a tab
that was already open. Check that existing controls still work if the new
content is unavailable.

- Measure shared edges before and after docking, switching views, and
  resizing. Check that hidden controls stay hidden during a drag and that
  navigation works with reduced motion.
- Focus an empty composer, type past the first line, and clear it. Measure
  which edge moves, test a pane against the viewport edge, and confirm that
  manual resizing still works. Insert an inline chip and check that a single
  line keeps its height. Drag an actionable component into the composer and
  confirm the drag attaches context without firing its click action or saving
  a reorder preview. Read the clipboard after selecting a message.
- Check chart axis labels and the exact scope behind a selected mark. Try
  long names, overlapping points, one-day ranges, empty results, and a
  narrow viewport. Verify that hover, keyboard focus, and selection lead to
  the intended values and actions. Move the pointer from a mark onto its
  readout, scroll with its editor open, then dismiss the whole selection.
  Check where the popup lands and which controls remain afterward.
- For streamed replies, sample scroll position at the start, during growth, and
  after completion. Use a short and a long reply, then repeat while scrolling
  away. For overflow cues, check fitting content and both ends of a full list.
- Follow a link from an older reply after applying a different filter. Check the
  destination filters and rows in the current tab and a new tab. Edit or clear
  the filters, return to the exact source message, and check its draft. Repeat
  with the source missing or removed.
- When changing chat cards, use the [Action cards and receipts](../design-system/README.md#action-cards-and-receipts)
  checklist. Check the approved state, a completed action reopened from
  history, and a failed or interrupted response at desktop and phone widths.
  For assisted forms, force the assistant request to fail and complete the
  manual path from opening the form through receiving a save confirmation.
