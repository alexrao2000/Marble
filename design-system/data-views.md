# Data views and drill-down

## Dashboard layout and customization

- Group metrics that share a scope into a compact grid with aligned labels and
  values. Put the shared scope once below the grid. Give the primary chart
  space to read and place secondary detail beside it when there is room.
  Preserve reading order when the layout stacks on smaller screens. For
  sideways browsing, show the next item or an explicit navigation control.
- Use existing panel edges and corners as resize targets. Keep grips out of
  the resting layout and offer a keyboard equivalent. Move shared dividers so
  neighbors reflow together. Check the outer edges and the bottom of the
  viewport so users can still reach a resize edge.
- Reorder panels, metrics, or chart controls in place with a preview of the
  destination. Use headings, labels, or unused control surfaces as drag
  targets. Keep clicking, text selection, and keyboard operation available.
  Save display order independently of selected filters or values. Only
  commit the order on a valid drop. Canceling the drag or dropping into a
  different surface should leave the original order and selections intact.
- Compare the populated dashboard at desktop and phone widths. Check the
  overall hierarchy, alignment, and use of space before judging individual
  controls. Keep room for an interactive backdrop to be seen and used.

## Decide what each mark means

- Pick the chart and its default axes from the question people came to answer.
  For activity over time, keep dates on a continuous axis. Preserve the gaps
  between dates and say which timezone defines a day. Allow a second axis
  choice when it supports a different comparison.
- Use bars for comparing categories, lines for trends, and scatter when the
  position of individual observations matters. Decide what a point represents
  before plotting it. For example, a company can have one point per day in a
  time scatter and one bar for the whole period.
- Use pie charts for categories that contribute to a meaningful whole, such as
  revenue or transaction count. Averages belong in a comparison chart. With
  a single category already selected, default to a meaningful breakdown within
  it. If small slices are combined, label the combined slice and preserve its
  actual share. Offer a drill-down only when its destination can represent that
  scope.
- Use a table when scanning exact records is the task. When a chart already
  leads to those records, show exact values on focus or selection and make the
  underlying rows easy to open. Sort through the column headers and indicate
  the active direction. When users can choose page size, keep that choice
  independent of how many rows the app fetches at once. Internal scrolling
  should reveal additional rows. If spare table height is useful for
  alignment, keep any filler rows decorative and out of the row count.

## Scope and selection

- Keep chart type, metric, and data scope independently adjustable where they
  make sense together. Preserve date, geography, and valid filters when
  changing views. When a combination has no useful interpretation, explain
  the available choices and keep the alternative easy to reach.
- Keep the plot and neighboring panels in place when a point is selected or
  its details appear. Bind annotations to the mark and its data scope so they
  stay with the right series, metric, and dates. Make range zoom local to the
  chart and keep the report dates intact. Provide a reset action, keyboard
  zoom, and Escape to clear selection. Check those interactions at desktop
  and phone widths.
- For dense plots, provide a searchable way to find a named entity. Highlight
  its marks while leaving the rest available for comparison. When comparing
  marks, keep the selected value beside the hover or keyboard preview in the
  same details area. Keep the readout reachable when the pointer leaves the
  mark to inspect it. Keep actions tied to the selection and let users clear
  it with a visible control or Escape.
- Open annotation editors beside the mark, using an offset that keeps the
  mark and as much of the plot visible as possible. Track the mark during
  page scroll and flip the editor if it would leave the viewport. Give notes
  a distinct symbol so they read as annotations. Keep the editor lightweight
  and use the chart readout for context that is already visible there.
- On a map, mark locations that have relevant data and anchor their controls
  to the marks. Keep the selected location when it moves offscreen. Retain
  the full set of locations in the ordinary filters.
- Fit numeric ticks and units on one line. Give category labels enough room,
  expose their full names on focus or hover, and make horizontal scrolling
  apparent when a long comparison needs it. On narrow screens, stack details
  and drill-down actions if a single row would crowd them. Keep floating
  launchers clear of the actions. Format amounts with a familiar currency
  symbol and make the currency explicit when the symbol is shared or values
  are converted. Label the scope once when several figures share it.
- In dense comparisons, identify the shared entity and the roles of its
  values. Group related axes under a single readable entity heading, then
  distinguish child roles with concise labels or accessible icons and put
  dates or other qualifiers on a quieter line. Keep headings aligned even
  when names vary in length. Give a group enough real width for its primary
  identity, bound multiline labels deliberately, and expose the full name on
  hover or keyboard focus. Keep scroll inside the comparison when all groups
  cannot fit. Compare short and long names together before accepting it.
- Use the same filters for a mark and the records it opens. A company search
  can select the company across the chosen range. A click on one daily point
  should open that company’s records for the matching day. Keep display
  currency distinct from a filter on the records’ original currency.

## Result previews and return navigation

- Use ordinary links alongside the result they describe. Capture the resolved
  filter values in the destination so older links still open their own scope
  after later replies, reloads, or opening a new tab. With live data, the link
  restores the query against current records. Use a versioned snapshot when
  the original rows themselves need to be recoverable.
- When a few records help someone decide whether to drill in, offer a small
  preview beside the result. Make the preview reachable by keyboard and touch.
  Place one clear **View All** link at the end when opening the full result adds
  value. Include a match count when it helps convey scope.
- When a link targets a section of the current page, bring that section into
  view and make its heading reachable. Preserve the open chat, its draft, and
  the user’s ability to continue the conversation.
- When someone leaves a message or chart to inspect its evidence, make it
  possible to return to that exact source and reading position. Show a return
  action at the destination only if the source can be restored. Keep the
  source available while users try different filters. Define which actions
  end that detour and test what happens if the source is gone.
- Start a standalone request with its own filters. Use clearly contextual
  follow-ups to refine the last resolved result and change the named dimension
  when the user asks for an alternative. Ask for clarification before applying
  a contradictory scope. Show what the agent applied near the result.
