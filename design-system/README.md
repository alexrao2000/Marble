# Marble design system

Use this as a starting point for interface work. Load it before choosing layout,
controls, or interaction patterns. Product design and accessibility requirements
take precedence. A project can map the rules to its own components and visual
tokens.

## Existing interfaces

Use the `marble-ui` skill for visual and interaction changes to existing apps,
including focused fixes. Inspect the current interface and read the relevant
guidance before editing. Keep the established visual identity and working
behavior. Review the changed component and its neighboring surfaces as one
composition, then replay the affected workflow with representative states.
Apply the same conventions to inherited elements in that scope and fix
discrepancies relevant to the requested change.

## Creative direction

Before designing a new interface or substantially redesigning a product, develop
a product-specific visual concept. Do this before settling the layout, palette,
typography, and component styles.

- Use the [design reasoning workflow](creative-direction.md) to derive interaction
  concepts from the product's data and tasks, then sample aesthetic alternatives.
  Compare the rendered direction with other interfaces you have designed.
- Explore at least two coherent directions and choose one based on the work the
  user does, the information the interface exposes, and the audience. Make a
  deliberate choice rather than inheriting the last project's palette or a
  generic dashboard theme. Reuse the interaction primitives, not a house style.
- Give the product a memorable visual motif and, when useful, a signature
  interaction arising from its actual data or workflow. For example, a
  geographic product can use an interactive map; a workflow evaluator can use a
  circuit with selectable bypasses and measured outcomes. Propose the idea
  proactively instead of waiting for the user to supply it.
- Carry the chosen direction through the palette, type, layout, and interaction.
  Separate brand or selection colors from semantic success, warning, and error
  colors. The visual motif should help people understand or operate the product;
  leave decorative effects optional and avoid invented data or inert controls.
- Keep an established visual identity for small changes unless the user asks
  for a redesign. For a new product, prototype the concept with representative
  data, then inspect the actual running workflow at the applicable
  [responsive viewports](#responsive-viewports). Verify
  readability, accessibility, and the signature interaction, including keyboard
  access and reduced motion.

## Foundations

- Start with a shared spacing scale of 4, 8, 12, 16, 24, and 32 px. Use matching
  insets for related rows and panels and keep label baselines aligned.
- Align the outside edges of adjacent groups. Two cards above a wide panel
  should share its overall left and right edges. Check those relationships after
  docking, resizing, scrolling, and switching views. Keep the content grid
  steady when a tooltip, detail, or transient control appears. Reflow when
  the user deliberately changes the allocation of workspace, such as by
  docking, resizing, collapsing or expanding a sidebar.
- Keep compact values such as currency and unit labels on one line. Use
  responsive widths, type sizes, or compact notation with access to the full
  value. Test with realistic long amounts and names.
- Prefer a recognizable icon or symbol with a tooltip over a text label for
  compact metadata. Show a currency symbol with the amount or a calendar icon
  beside the date when that conveys the meaning. Make the meaning available to
  assistive technology and to people using keyboard or touch. Keep an explicit
  label or currency code when the scope or unit would otherwise be ambiguous.
  Apply the [compact metadata pattern](web/components.md#compact-metadata-and-icon-actions)
  and use the `compact-metadata` skill when building or reviewing such UI.
- Keep one primary action per panel. Put frequent choices in the main workflow
  and setup controls in settings.
- Use copy for information, navigation, actions, and status. Remove promotional
  subtitles and indicators that add no information. See [Interface copy](../memory/feedback_interface_copy.md).
- Use Title Case for every authored interface label, including headings,
  buttons, filters, options, and statuses. If a phrase sounds awkward in Title
  Case, remove it or use a recognizable icon with an accessible name and a
  tooltip for the useful explanation. Keep necessary instructions, errors,
  user content and data in their natural formats. Use X-Axis and Y-Axis as
  display labels.
- Format dates, times, currencies, percentages, quantities, and durations
  consistently for the user's locale and domain. Preserve units and meaningful
  precision. Use layout, spacing, or icon/value pairs to separate metadata;
  avoid chains of middle-dot separators.
- Give visible names, excerpts, notes, and data their own semantic type and
  surface treatment within the chosen theme. Use consistent typography, color,
  and layout for equivalent fields throughout a collection. Decide how adjacent
  roles complement one another: a record name can carry the visual emphasis,
  a formatted date can use quieter tabular numerals, and a longer note can sit
  in a related inset container. Preserve proper names, content, and data as
  supplied. Use semantic colors consistently.
- Group repeated labels by their shared entity. Give the identity a single
  heading and distinguish its related roles using a short label, an icon with
  an accessible tooltip, or a quiet metadata line. Size columns for realistic
  content and keep readable alignment at narrow widths. Use bounded wrapping
  and expose full text on focus or hover, with internal scrolling when a
  comparison needs more space. Avoid narrow stacks of words and repeated names.
- Establish meaningful visual depth with a background plane, raised task
  surfaces, inset controls or data regions, and clear focus/selection layers.
  Use restrained lighting, tonal contrast, shadows, or perspective when they
  communicate hierarchy, interactivity, or an actual spatial relationship.
  Preserve legibility and a coherent product-specific visual direction.

  Define the relationships of the large working regions first. Choose a
  consistent direction of light and identify the supporting plane, primary
  working surface, secondary controls, recessed evidence, and active or
  selected elements where they apply. Give each role an intentional material,
  edge treatment, light-facing and shadow-facing contrast. Small bevels on
  icons or buttons alone cannot establish a spatial hierarchy. Check the full
  rendered screen at its normal size and at a reduced overview scale: the
  primary surface, supporting regions and recesses should still be distinct.
  Deliberately explain any large region whose flat treatment serves the task.
- Keep titles, labels, help, and status distinct. Use a short label when space
  is tight. Let titles wrap where there is room. Keep compact labels and values
  on one line and clip cleanly.
  Expose the full text to assistive technology. For a clipped title in a list,
  show the full text beside its row after a short hover delay or on keyboard
  focus, leaving neighboring titles readable.
- Disable text selection on titles, button labels, and other interface text
  people have no reason to copy. Keep messages, user-entered text, and copyable
  values selectable. Give chat messages Copy and Read aloud actions.
- With a themed backdrop, leave containers and unused space transparent. Use
  translucent or opaque surfaces where text, controls, or interaction states
  need contrast. Keep those surfaces close to the content they support. When
  a glass panel animates in, render its blur and tint from the first visible
  frame. Check readability against the lightest and darkest parts of the scene.
- Keep a floating control visually separate from the backdrop. Leave its
  wrapper and gutters clear, and fade the tint or blur to transparency at
  the perimeter. Apply the fade to the background layer so text, icons,
  and focus rings stay crisp.
- Give interactive backdrops enough exposed area to use. Anchor object controls
  to the object and keep their visibility in sync with it. Make decorative
  effects optional while keeping core controls available.
- Animate meaningful state changes with brief, coherent motion. This includes
  switching tabs and views, revealing and dismissing panels, selecting related
  content, and intentionally resizing or collapsing subsystems of the layout.
  Let motion communicate where content came from, what changed, and what
  remains selected. Preserve the surrounding geometry during content
  transitions and smoothly scroll to a destination when a control takes the
  user elsewhere. Make interactions available promptly and respect reduced
  motion. Replay the change in the running interface to inspect motion during
  the transition as well as its start and settled state.
- For a manipulable 3D backdrop, let the object itself respond to the gesture
  and allow the full intended range of movement. Pause ambient motion during
  manipulation and resume it after the object settles. Keep contextual markers
  attached to their positions and hide them when those positions are out of
  view. Dismiss a first-use hint once the gesture succeeds.

## Responsive viewports

Design the interface for the available working area and its aspect ratio.
Coding-agent browsers and other docked panes can have desktop keyboard and
pointer input with a nearly square or narrow viewport. Provide deliberate
intermediate layouts as well as full desktop and handheld layouts.

Use the [default viewport profiles](viewports.json) in CSS pixels for browser
verification of new interfaces and substantial layout changes. They cover
1280×900 desktop, 1024×640 shallow, 856×828 approximately square docked pane,
600×760 narrow docked pane, and 390×844 phone. The actual application viewport
takes precedence when known; resize through the intervening widths as needed.
Choose relevant representative states rather than assuming a width breakpoint
fully determines the interaction pattern.

Budget both width and height for the primary work and its complementary
information. Look for oversized fixed-height visualization, redundant header
rows, unnecessary long scrolling, and controls that disappear when an inspector
opens. Prefer locally contained scrolling or a compact co-visible summary when
related details cannot fit side by side. Preserve mouse, keyboard and touch
interaction as applicable. Replay populated, empty, and selection states in the
relevant profiles, measure overflow and geometry, and inspect the screenshots.

## Shared workspace composition

- Prefer common top and bottom edges for related columns in a bounded working
  view. Allocate each region according to the primary task. Independent reading
  flows and responsive stacked layouts can end at their natural content heights.
- Before adding or reorganizing panels, measure the actual desktop and shallow
  pane. Record viewport height, workspace top, bottom inset, short-data column
  footprints, and large *unassigned* internal gaps. A stable response region or
  scrollable detail with a clear purpose is useful allocated space.
- Calculate available height as viewport height minus workspace top and bottom
  inset. Use the [workspace budget calculator](workspace_budget.py)
  for a measured starting height. One measured case uses these inputs.

  ```sh
  python3 design-system/workspace_budget.py --available-height 526 --column 444 12 --column 460 163
  ```

  Each column supplies its measured height and largest unassigned internal gap
  in CSS pixels. The reference discounts excessive gaps relative to ordinary
  spacing, then suggests a content-fit height and a little headroom within the
  available ceiling. Choose a useful target for both viewport sizes and explain
  any larger allocation in terms of the task.
- Before implementing, make a concise allocation plan. Estimate the fixed
  content heights, useful variable regions, chosen shared height and residual
  space inside each column. Keep comparison partners and actions with their
  related data. Reconsider column widths, spanning summaries, redundant elements,
  component tabs for alternate views, contained scrolling, and overlays for
  secondary detail. Leave surplus viewport height on the supporting backdrop
  when the workspace has reached a comfortable useful size.
- Implement a bounded outer workspace and shrinkable internal tracks for variable
  content. An auto-sized grid row follows its tallest child. Grid stretch and
  `min-height: 0` require an independently bounded size to contain long content.
  Reserve a consistent region for
  short and long records and views. Verify the same outer boundaries, access to
  full detail, useful internal space, and adjacent actions on the running UI
  through data selection and temporary disclosure. Correct discrepancies and
  check the responsive stacked layout as well.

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
  Consider what the user intends to change. A sidebar collapse control gives
  the user more working space and its resulting reflow is part of the action.
  Opening settings or inspecting a value is a request to see or manipulate
  content, so the surrounding workspace should normally retain its geometry.
  Choose and verify the affordance for that intended action.
- When a page needs several sections, provide persistent, labeled section
  navigation with direct, reachable destinations. Keep the current scope visible.
  Group related content before adding more sections, and preserve the user's
  position and selections during refreshes and transitions. At narrow widths,
  keep comparison summaries together and offer reachable detail without
  page-width overflow.

See [data views](data-views.md#information-grouping-and-disclosure) for the
workflow review and comparison checks.

## Controls

- Use semantic buttons, fields, radios, and checkboxes. Apply full-width field
  styles to text-entry controls. Give selection indicators their own fixed size
  and spacing so labels can never squeeze, stretch, or move them.
- Use one trailing indicator column for single-choice rows. Let the label use the
  remaining space. Leave room between the indicator and the scrollbar, including
  when the scrollbar overlays the list. For compact choice groups, align the
  controls and keep target heights consistent when the group wraps.
- Use one clear keyboard focus ring. When a row shows the ring for its native
  control, keep the visual ring on the row. Keep keyboard progression and the
  selected state clear, including in high-contrast mode.
- Use one button layout for text and its icon. Center both on the same axis,
  use a fixed icon box, and leave consistent space between them.
- Prefer icons for familiar actions such as clearing, resetting, sorting, and
  closing. Put the control beside what it changes. Give it an accessible name
  and a tooltip on hover or focus. Use text when an icon would leave the action
  unclear or the user needs to review a consequence. Use static status
  styling for labels with no action. Choose an icon based on the intended
  action and its spatial meaning. A settings or sliders icon identifies a
  configuration action; a chevron identifies inline disclosure when its
  orientation corresponds to the revealed area; a directional arrow indicates
  movement or navigation. The clickable area and icon should communicate the
  same operation.
- Place tooltips where they can be read without covering the value, axis
  labels, or adjacent controls they explain. Keep a tooltip for truncated
  text conditional on clipping. Let the pointer move from a trigger to its
  disclosure and cancel a delayed close on re-entry. Provide keyboard and
  touch access to the same information.
- Align dropdowns to their trigger, and keep the label and chevron centered
  vertically. Offer search and keyboard navigation when the options are long.
  Use the [select pattern](web/components.md#native-select) and the
  `aligned-dropdowns` skill for new dropdowns or dropdown alignment fixes.
  Verify the actual icon and trigger bounds at normal and narrow widths.
- Keep visual encoding, data scope, and period independently adjustable.
  Preserve a filter while browsing away from it. When a changed parent scope
  invalidates a dependent choice, clear it. Let users click an optional active
  filter again to turn it off.
- When space is tight, reflow, use well-labeled compact controls, or show that
  more content can scroll into view. Keep labels and actions clear of cut edges.
- Tie conditional fields to actual selection state with a visible, hidden, and
  required state. Keep hidden fields out of keyboard and assistive navigation.
- When a recurring action needs confirmation, describe what will happen and how
  to stop it. Keep the pause or stop action easy to reach and immediate.

## Data views

Design charts around the question, the record each mark represents, and the
scope carried into the underlying records. See [Data views and drill-down](data-views.md)
for dashboard layout, chart choices, scope, and links that restore an earlier result.

## Convention review

Use the [machine-readable conventions](conventions.json) before finalizing a
substantial interface or accepting an autonomous revision. For each convention,
record its applicability, the actual component or interaction examined, and
whether it is satisfied. A deliberate exception requires a specific competing
product need, evidence for that decision, and a review of the alternative.
An unchecked or unexplained departure is unresolved. Inventory the reachable
views, populated and empty states, and related workflows in the assessment
scope. Assess each working surface, including inherited controls that remain
visible. An interface-wide compliance claim needs evidence from those views;
otherwise report the narrower scope actually inspected.

Visual preferences guide the implementation without forcing identical layouts.
Evaluate each applicable convention individually before using a relative
quality comparison to select a candidate. A designer records the rationale;
an independent reviewer checks the rendered result. Use browser measurements
for dropdown geometry and dimension stability where applicable.

## Loading states

- For a dashboard that opens onto a themed backdrop, show the backdrop first.
  Reveal the globe after its first complete draw and reveal each panel when its
  content is rendered. Keep unfinished surfaces out of view and keyboard
  navigation. Use brief entrance motion and honor reduced motion.
- When the design calls for a skeleton, match the loaded layout, spacing, and
  breakpoints so headings, controls, and neighboring content keep their
  position. Reuse shared placeholder styles for repeated cards, rows, and charts.
  Derive reserved geometry from the same responsive dimensions and layout rules
  as the loaded elements. Recheck both states whenever a component changes size
  or reflows at a breakpoint.
- Keep existing results visible while refreshing the same view. Give progress,
  empty results, and errors distinct states. Remove the skeleton when the
  request settles, and expose loading through the region’s busy state and a
  short status message. Keep the skeleton decorative and use static shapes
  when reduced motion is requested.
- Reserve space for asynchronous content, including labels, visual results,
  legends, state indicators, and repeated result slots within an existing
  component. Loading, empty and populated states, and comparable record
  selections should share a stable footprint at a given viewport. Measure the
  component's bounds and neighboring controls before data arrives, once source
  data appears, while an operation runs, and when results appear. Measure
  temporary overlays and ordinary parameter changes before, during, and after
  activation, including scroll position. An intentional workspace allocation
  change can reflow the layout. A materially different dataset or viewport
  resize can also justify reflow. For a temporary disclosure, explain which
  primary task benefits from the extra in-flow space and verify that the
  important surrounding information remains usable.
- Verify a full reload at the preview URL the user will open. Delay data and
  visual assets independently to catch premature reveals. If several local
  previews are running, identify the build and dataset behind each URL.

## Tab selection

- Restore the last valid tab on reload or return. Store a stable tab ID in
  local preferences for the relevant tab group. Resolve an explicit URL to its
  target before reading the preference, and respect browser history for linked
  tabs. When a preference is unavailable or invalid, use the default.
- Restore the selected tab and its panel together. Keep keyboard focus
  independent of automatic restoration and reveal the selected tab when the
  navigation can scroll.
- Selecting a tab changes its working view in place. Preserve the user's
  document position and keep the tab control accessible. Arrange the view and
  its tab strip close enough for selection changes to be apparent. Reserve
  deliberate page scrolling for an explicit navigation to a section or anchor.
  When implementing a state transition, start with the control's native
  behavior. Add programmatic scrolling, focus movement, resizing, or another
  side effect only when it serves the intended action. Verify the user's
  outcome and the surrounding state rather than making a particular scroll
  position a success criterion for ordinary tab selection.
- Draw active indicators without shifting labels or reserving a blank icon slot.
  Animate tab changes by default, including the incoming content and selected
  indicator. Choose a brief directional transition for ordered adjacent views
  or a subtle fade or reveal for independent views. Keep the tab strip and
  unrelated controls steady. Skip motion with reduced motion enabled. When
  tabs reveal from the top, slide them out and back along the same edge. Keep
  the brand and essential controls available. Make the
  tabs accessible by keyboard and touch, and test the hidden state during
  drag and scroll. A hidden strip should stay hidden during elastic
  overscroll and should reveal on focus or deliberate activation. An active
  icon can sit beside the label without shifting its baseline or reserving
  blank space in every inactive tab.

## Chat

- Open a new chat with one compact composer, a round send button, and an
  optional short greeting centered above the composer. Put useful suggestions
  in a short vertical list below it. Use plain text for suggestions and pin the
  most important action first. Keep the active conversation easy to read with
  aligned edges, comfortable type, and a consistent reading width.
- Derive chat titles from the first substantive request, using enough detail
  to recognize the conversation in history. Let clipped titles scroll on
  hover or keyboard focus. Fade each edge only while text is hidden beyond
  it, including while the title moves. Keep the full title available in a
  tooltip and honor reduced motion. Keep long labels readable during movement
  and avoid adding an ellipsis to a title that can reveal its full text inline.
- Keep the caret at the text start. Overlay a subdued placeholder so it takes
  up zero space in the editable line. Give the composer room to grow downward
  while keeping the first line steady. Let a floating pane expand until it
  reaches the viewport edge, then use the available space above and cap the
  composer with internal scrolling. Store manual pane sizes separately from
  content-driven growth.
- Convert long plain-text pastes into removable attachments immediately.
  Preserve the pasted text and keep short pastes inline.
- On the first send, show the user’s message immediately and move the same
  composer to the bottom of the chat surface. Let the transcript scroll above
  it and keep failed messages available for retry.
- Place conversation history directly beside the app's tab rail on wide screens.
  Keep a compact history control on narrow screens. Make it easy to start fresh,
  pick up an existing conversation, and keep drafts with each conversation.
  Keep the history heading and actions outside the scrolling list. For a
  clipped list or transcript, fade only the edges with content beyond them.
  Keep keyboard focus and scroll controls visible. Where scrollbars can
  stay quiet at rest, show them during use without shifting the content.
- For chat alongside ongoing work, use a nonmodal popover. If it can float,
  dock, or expand, preserve the draft and scroll position across modes. Dock
  within the existing layout so nearby cards reflow. Let the open panel replace
  its launcher, then retract toward the launcher's current position on
  close. Give a docked panel a drag path back to floating. Animate toward
  the control that remains. When a whole selection is dismissed, skip any
  intermediate control that will also disappear. Keep the surrounding
  dashboard usable during these transitions.
- Keep attachments and dropped components inline at the surrounding text size
  and baseline. Use a small label and remove action. The composer should grow
  only when its content needs another line. Give draggable controls a clear
  affordance while keeping ordinary message text selectable. Copy the text
  within the selection, preserving intentional line breaks. Limit any cleanup
  of layout whitespace to the affected selection so copying across several
  messages still works.
- Show a pending state while preparing the reply. Bring the first content of
  the reply into view when streaming starts. Let a short reply settle within the
  available scroll range. When a reply grows taller than the transcript,
  keep its beginning in reach and let the reader advance at their own pace.
  Yield automatic scrolling as soon as the reader scrolls away. Honor reduced
  motion and keep the composer steady during the chat's entrance.
- Lead with the answer in complete sentences. Use a table for dense exact
  comparisons and a chart when the shape of the data matters. Use connected
  steps for a process and branch only when an outcome can change the path.
  Render Markdown consistently during streaming, after completion, and when
  reopening a saved reply. Handle incomplete Markdown while it streams.
  The message-level copy action should include the full reply, including
  tables and links.
- Show progress, consequential assumptions, and a short summary of what the
  system checked or calculated when that helps explain the result. Keep any
  reply timing near that summary. Name operations in user-facing terms.
  Offer a disclosure only when there is secondary detail to reveal. Keep
  internal diagnostics private.
- Render forms and other tool output in the conversation when requested.
  A dedicated UI action can open the same form locally. Show how the agent
  interpreted consequential input, confirm ambiguous actions, and explain
  visible side effects where they occur. Put a link to the result in the reply
  that produced it. Keep a nonmodal chat open while the user inspects the
  result. When the assistant changes another surface, name the change there
  and bring it into view if helpful.
  Where a draft accepts both manual input and conversation, update the same
  draft through either route. Keep an explicit form shortcut and manual
  submission usable when the assistant is unavailable.
  For proposed edits, show the exact target and what will change before
  approval. See [Result previews and return navigation](data-views.md#result-previews-and-return-navigation)
  for evidence links.

### Action cards and receipts

- Use Title Case for card headings, including confirmation and receipt cards.
  Status and error messages use sentence case.
- Align related cards to both edges of the same conversation column. Use the
  same width for a save confirmation and its following change receipt.
- Use the metadata icon and tooltip pattern from [Foundations](#foundations).
  Separate metadata groups with spacing and let them wrap as needed.
- Use icon buttons for familiar secondary actions such as undo. Provide an
  accessible name and a tooltip. Use a clear text label when confirming a
  consequential action.
- Put action feedback beside the control it explains. Restore current status
  when reopening saved cards, including changes made in another tab. Show a
  completed undo as complete and retire its action. Explain when a newer
  change blocks undo. If the outcome is unknown, check it before suggesting
  another attempt. Keep diagnostics and internal identifiers private.

## Guided tours

Point to the real control involved in each step. Move the highlight and callout
as the tour advances, bring offscreen targets into view, and let users dismiss
or replay the tour.

## Web starter and checks

The [web component guide](web/components.md) covers the chat popover, inline composer chips,
searchable selects, starfield, and globe.

Use the [web controls stylesheet](web/controls.css) as a baseline. Keep a
project-local copy or implement the same primitives in the project's component
system so builds are portable. Use `ds-field` for text entry, `ds-choice` for
native radios and checkboxes, `ds-choice-row` or `ds-choice-chip` for their
wrappers, and `ds-focus` for a standalone trigger.

Check the running interface at normal and narrow widths, including long labels,
keyboard focus, the selected and unselected states, and conditional fields.
Check repeatable constraints in the browser using computed bounds. Alignment
and sizing regressions deserve a test against the shared primitive or the
component that exercises it.
