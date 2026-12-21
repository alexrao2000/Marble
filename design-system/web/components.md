# Web components

The components use native JavaScript modules and CSS. Copy the files you use into your project and load [controls.css](controls.css) and [components.css](components.css). The chat also uses [resize-edges.js](resize-edges.js) and [resize-edges.css](resize-edges.css). Call each initializer after its host is mounted and call `destroy()` when the host is removed. Use the design system's CSS variables to match the surrounding interface.

[Demo markup](demo/index.html) · [Demo JavaScript](demo/demo.js)

To run the demo, serve the repository root with `python3 -m http.server 4320 --bind 127.0.0.1` and open [the component gallery](http://127.0.0.1:4320/design-system/web/demo/).

## Compact metadata and icon actions

Every authored visible UI label uses Title Case. A phrase that sounds awkward
in Title Case is a prompt to simplify it, remove it, or put the explanation in
the tooltip of a recognizable accessible icon. Keep essential labels, error
messages, source content and exact data values legible in their natural forms.
Group compact metadata by layout and alignment, avoiding repeated middle-dot
separators. Use a consistent locale and domain-specific format for dates,
times, percentages, currencies, counts, and durations.

Treat related content as a group. A primary name, adjacent timestamp, note,
and state can use distinct typography and surface treatments drawn from the
same product theme. For example, a record list can pair medium-weight names
with muted, tabular date values and use a consistent inset surface for longer
notes. Reuse that hierarchy for every record. Choose a readable date format for
the available space and precision, and retain the exact underlying timestamp.

Use a recognizable symbol beside the value for repeated compact metadata. For
familiar actions, use a button with an accessible action name and a tooltip
inside the control. Keep visible text labels where an icon would be ambiguous
or the action has a consequential result. Meaningful units, scopes and safety
states remain visible.

```html
<span class="ds-icon-label" role="img" aria-label="Pickup deadline" tabindex="0">
  <svg class="ds-icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
    <rect x="2.5" y="4" width="11" height="10" rx="1.5" fill="none" stroke="currentColor"/>
    <path d="M5 2v4m6-4v4M3 7h10" stroke="currentColor" fill="none" stroke-linecap="round"/>
  </svg>
  <span class="ds-tooltip" aria-hidden="true">Pickup deadline</span>
</span>
<time datetime="2026-05-12">May 12</time>
```

The accessible name supplies the label to assistive technology. The duplicate
visual tooltip becomes visible on focus or hover. For an action use the same
icon and tooltip inside `button.ds-icon-button.ds-focus` with the actual action
name. Verify recognizable meaning with the tooltip hidden, focus and hover
behavior, and label visibility on a narrow screen. Use a noninteractive icon
for read-only metadata.

## Native select

Keep the native control for ordinary single-choice fields. Put it in a relative
wrapper and render a 16-pixel chevron centered vertically at the logical end.
The extra end padding reserves space for the chevron even with long options.
The native select keeps its options, label, focus and keyboard behavior.

```html
<label for="period">Period</label>
<div class="ds-select">
  <select class="ds-field" id="period">
    <option>Last 30 days</option>
    <option>All time</option>
  </select>
  <svg class="ds-chevron" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
    <path d="m4 6 4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.5"
          stroke-linecap="round" stroke-linejoin="round"/>
  </svg>
</div>
```

At desktop and phone widths, compare the select and chevron's actual bounding
rectangles. Their vertical centers should differ by at most one CSS pixel, the
icon should stay inside the control with a consistent logical end inset, and
the option label should have enough reserved space to avoid overlap. The
searchable select uses the same fixed-size chevron in a flex row.

## Chat popover

`createChatPopover(panel, { launcher, minWidth = 300, minHeight = 280, margin = 16 })` takes a labeled panel and a launcher button. Give the panel a heading referenced by `aria-labelledby`. Mark the move surface with `data-chat-drag` and a close button with `data-chat-close`. Use a body-level panel so an ancestor's overflow or transform does not clip the fixed position. The panel works with scrolling content and stays interactive alongside the surrounding page.

Drag any side or corner to resize while keeping the opposite edge fixed. The keyboard resize button uses the arrow keys to move the top-left corner and Enter to reset the size. Escape closes the panel and restores focus. Override `--ds-chat-width`, `--ds-chat-height`, or the surface tokens to suit the host. The controller exposes `open(trigger?)` and `close()`, which can be used by shortcuts and alternative launch buttons.

[Chat popover module](chat-popover.js)

## Inline composer chips

`createChipComposer(editor, { onChange, readDrop })` takes a labeled multiline textbox host. Supply a `data-placeholder` and set the editor's font and line height in the host theme. Drafts are arrays of strings and objects with a `label` and any additional application data. `parts()` reads the current draft, `setParts(parts)` replaces it, and `insert(parts)` inserts at the current or last editor caret. The optional `readDrop(dataTransfer)` returns parts for a recognized drop type. Returning `undefined` uses the plain-text drop handler.

Pasted text stays plain text. Chips remain within the text line and can be removed with a named button. The host handles sending, keyboard shortcuts, file uploads, and persistence.

[Composer chip module](composer-chips.js)

## Patterns to reuse

- **Scroll cues.** Derive the start and end cues from the scroll range.
  Recalculate on scrolling and when the container or content changes size.
  Keep fixed headings and controls outside the faded region.
- **Streaming transcript.** Keep the reader's scroll intent across streamed
  updates. Calculate a target in the transcript's own scroll container and
  clamp it to the available range after layout. Distinguish a user scroll
  from animation events so a manual scroll can stop automatic movement.
- **Return to source.** Carry a stable source ID and the resolved destination
  filters independently. On return, load the source view, wait for the source
  item to mount, then restore its position. Keep each product's retention
  policy in the host.
- **Action receipt.** Give saved receipts a stable change ID and refresh
  their status from the source of truth. Reuse the card layout and status
  presentation across the approval, receipt, and undo surfaces. Keep the
  write policy in the application.

## Searchable select

`createSearchableSelect(select, { label, placeholder })` enhances a labeled single-choice HTML select. Its value remains available to forms and changes emit native `input` and `change` events. Options can change dynamically. Call `sync()` after setting the select's value directly without an event. Disabled choices stay visible but cannot be selected. The menu anchors to its trigger and flips above when needed. Each chart control can independently enhance its own select.

[Searchable select module](searchable-select.js)

## Starfield

`createStarfield(host, { count = 110, seed = 481, twinkle = true })` places a pointer-transparent decorative layer in a positioned host. Use `--ds-star-color` to customize the stars and use `element.hidden` or `destroy()` to turn the effect off. Place it behind interactive content and any foreground globe. Reduced motion disables twinkle. To use one inline flare in your own navigation, position an element with the `ds-star ds-star-flare` classes inside its control and mark it `aria-hidden`.

[Starfield module](starfield.js)

## Globe

`createGlobe(host, { yaw = 0, pitch = 15, spin = 3, markers, texture, onSelect, label })` places an orthographic globe inside a sized host. Pitch and yaw are in degrees and spin is in degrees per second. Set `spin: 0` to turn off idle rotation. Drag on either axis or use the arrow keys. Rotation coasts and settles after a drag, then resumes idle spin. Reduced motion disables coasting and idle spin.

Markers use `{ label, shortLabel?, latitude, longitude }` and call `onSelect(marker)`. Only visible markers are interactive. Use `setMarkers(markers)`, `setOrientation(yaw, pitch)`, and `getOrientation()` to connect the globe to a dashboard. The built-in surface is a latitude and longitude grid. Supply a same-origin or CORS-enabled equirectangular texture URL or a readable, loaded image for map artwork.

[Globe module](globe.js)
