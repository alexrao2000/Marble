# Data views and drill-down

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
  revenue or transaction count. Averages belong in a comparison chart. If
  small slices are combined, label the combined slice and preserve its actual
  share. Offer a drill-down only when its destination can represent that scope.
- Use a table when scanning exact records is the task. When a chart already
  leads to those records, show exact values on focus or selection and make the
  underlying rows easy to open.

## Scope and selection

- Keep chart type, metric, and data scope independently adjustable where they
  make sense together. Preserve date, geography, and valid filters when
  changing views. When a combination has no useful interpretation, explain
  the available choices and keep the alternative easy to reach.
- Keep the plot and neighboring panels in place when a point is selected or
  its details appear. Make range zoom local to the chart and keep the report
  dates intact. Provide a reset action and a keyboard way to zoom. Check point
  selection and zoom at desktop and phone widths.
- For dense plots, provide a searchable way to find a named entity. Highlight
  its marks while leaving the rest available for comparison. Distinguish a
  hover or keyboard preview from an applied selection. Make actions reflect
  the applied scope and keep it easy to clear.
- Fit numeric ticks and units on one line. Give category labels enough room,
  expose their full names on focus or hover, and make horizontal scrolling
  apparent when a long comparison needs it. On narrow screens, stack details
  and drill-down actions if a single row would crowd them. Keep floating
  launchers clear of the actions.
- Use the same filters for a mark and the records it opens. A company search
  can select the company across the chosen range. A click on one daily point
  should open that company’s records for the matching day. Keep display
  currency distinct from a filter on the records’ original currency.

## Links and conversational refinements

- Use ordinary links alongside the result they describe. Capture the resolved
  filter values in the destination so older links still open their own scope
  after later replies, reloads, or opening a new tab. With live data, the link
  restores the query against current records. Use a versioned snapshot when
  the original rows themselves need to be recoverable.
- Start a standalone request with its own filters. Use clearly contextual
  follow-ups to refine the last resolved result and change the named dimension
  when the user asks for an alternative. Ask for clarification before applying
  a contradictory scope. Show what the agent applied near the result.
- When a link targets a section of the current page, bring that section into
  view and make its heading reachable. Preserve the open chat, its draft, and
  the user’s ability to continue the conversation.
