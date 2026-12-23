  Solve the layout as a finite allocation problem before editing. For the shallow
  side-by-side viewport, calculate the available block height from the viewport,
  workspace top and bottom inset, and select a feasible shared bottom coordinate.
  Reserve the minimum readable height for the primary controls and content first;
  allocate the remaining height and width to useful comparison or detail regions.
  A common row sized by its tallest child still changes with the data. Grid stretch
  and flex min-height:0 enable alignment and shrinking, but containment also needs
  an independently bounded outer size and shrinkable inner tracks. Use a shared
  viewport-relative or otherwise definite workspace budget; make variable content
  scroll inside that budget, or use a tab or overlay when the content is secondary.
  Keep related actions near their inputs and data. Resolve large unused internal
  gaps by reconsidering column proportions, grouping or useful reserved content;
  avoid using a flex spacer solely to manufacture alignment. If necessary, choose
  a responsive reflow or a reasoned exception to the common edge. Before editing,
  write a concise layout-plan.md with the numeric shallow-pane budget and target
  boundary, what must stay co-visible, which regions consume the remaining space,
  and how long and short states fit that same layout. Then implement the plan.
