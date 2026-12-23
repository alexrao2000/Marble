- Align the outside edges of adjacent groups. Two cards above a wide panel
  should share its overall left and right edges. Check those relationships after
  docking, resizing, scrolling, and switching views. Keep the content grid
  steady when a tooltip, detail, or transient control appears. Reflow when
  the user deliberately changes the allocation of workspace, such as by
  docking, resizing, collapsing or expanding a sidebar.
## Information architecture

- Organize interfaces around the decisions and workflows a person actually
  performs. Identify which pieces of information must be read, compared, or
  manipulated together, and put them within the same working view. Use common
  filters and compatible scales where the comparison requires them.
- Treat screen space as a budget for attention. Consolidate duplicates and use
  meaningful derived values, such as a rate with its numerator and denominator,
  when they answer the same question. Keep the underlying values and scope
  available through contextual expansion or drill-down. Preserve state and
  reading position when returning from detail.
- Use page navigation or page-level tabs for independently useful workflows.
  Use component-level tabs for alternative views of one subject when simultaneous
  comparison is unnecessary. Keep comparison partners and frequently used controls
  visible together. Infrequently needed content can be hidden by default.
  Prefer popovers and modal dialogs for revealing hidden components. They
  preserve the surrounding geometry and reading position without reserving
  space for content that is rarely needed. Use an anchored popover for
  contextual detail or controls and a modal dialog for a focused interaction
  that requires exclusivity. Prefer native popover and dialog behavior where
  supported. Verify the component starts hidden, becomes visible on activation,
  fits entirely within each applicable viewport, closes with the appropriate
  dismissal controls, and returns focus logically. Account for the anchor's
  position as well as the available size when placing an overlay.
  Reserve an inspector for recurring detail that
  needs to remain visible alongside the work. Justify inline expansion by
  showing how inserting content into the reading or working sequence benefits
  the primary task enough to warrant moving neighboring content. Match the
  clickable surface to the scope of the action, show a concise summary when
  useful, and provide keyboard access. Keep persistent actions and their
  related values aligned together.
