# Design reasoning

Use this workflow for new interfaces and substantial visual redesigns. Keep
the chosen direction stable for routine changes. Both human and coding-agent
designers can use the same workflow.

## Reason from the product

1. Describe the primary task, audience, environment, and available data. Identify
   the relationships in that data that are hard to understand with the current
   interface.
2. Sketch at least two plausible interaction concepts in words. Ask what the
   user can see and manipulate, what each mark represents, and which question
   becomes easier to answer. Compare the ideas against the existing workflow.
3. Consider visual forms suggested by the data itself. Geographic coordinates
   can support a manipulable globe; ordered agent steps and causal comparisons
   can support a circuit with bypasses; repeated file reads by task can support
   an access matrix. Use the form only when its underlying relationships and
   interactions exist. Preserve exact data and an accessible way to navigate it.
4. Select a concept on its usefulness, feasibility, accessibility, and cost.
   A conventional list or table is a valid choice when that best serves the task.

Before styling, sketch the whole screen at thumbnail scale. Name the one
dominant working surface, its placement and approximate screen area, the
secondary controls, and the principal interaction. Derive the composition
from the work and the available [viewport profiles](viewports.json): a spatial
task can have a full-screen network with attached inspection controls; editing
can use a focused reading canvas with contextual tools; physical allocation can use a manipulable rack. Compare at least two
different arrangements, including the default panel layout if appropriate.
Choose the one that makes the product's work most immediately recognizable.
The title and logo alone cannot supply the product identity.

Map the information each primary decision needs simultaneously. Group
comparison partners before choosing page or component tabs. Allocate space to
frequently used values and controls, collapse occasional detail behind a
meaningful summary, and provide direct section navigation for longer views.
Check that the navigation scheme supports the critical work at normal desktop
width rather than relying on the user to remember values from another view.

Before settling on the navigation layout, decide which information stays
visible during the user's work, which surface changes with the current
selection, and where the underlying evidence appears. Sketch these states as
a connected workflow. Consider an overview whose live summaries can promote
an associated working surface to focus, or a selection-driven inspector beside
a comparison. These are possible compositions when the product's data supports
them. Evaluate the screen as a whole: the selection should change a meaningful
part of the interface while retaining useful context, and the visual hierarchy
should make that relationship recognizable at a glance.


## Critique and reconsider

Treat the first implemented composition as a candidate. Before presenting a
substantial UI, inspect its populated whole-screen view as a demanding product
reviewer. Ask what feels generic, cumbersome, visually weak, or hard to
interpret, even when individual accessibility and layout checks pass. Identify
the most consequential shortcoming using visible evidence and the intended
workflow. Vague dissatisfaction is enough reason to investigate; the user
does not need to supply the solution.

For a consequential composition problem, invent a second viable concept
which changes the arrangement or interaction, then implement and inspect the
stronger revision. Compare real screens and critical tasks against the initial
candidate. Retain the version that improves the work and has a more coherent
visual character. Verify applicable interaction constraints again. Do this
within the normal task budget, escalating to a more expensive replay only
when the evidence warrants it.

Check whether the same accent represents different simultaneous states,
especially an intended future operation and inspection of a completed result.
A distinctive accent can lose its effect when used as the fill of every
primary region. Allocate contrast and surface depth to the actual working
hierarchy, and distinguish selected evidence from configuration. A useful
comparison should remain visible beside its source while the user changes
selection. Verify this at a realistic viewport, even if the original passed
its local control checks.

Before the first implementation pass, record a short decision summary that
links each consequential observation to a proposed treatment and a way to
check it. Include the primary task and its adjacent context, what information
can be combined or disclosed, the large-area depth and lighting relationships,
and the semantic roles of the text (identity, measurement, action, metadata,
instruction or source content). For a geometry-sensitive view, specify the
working region's viewport budget, which frequent controls and evidence must be
visible together, and how comparable states reserve the same footprint. Before
choosing a disclosure, ask what the user is trying to accomplish and whether
moving the surrounding page benefits that task. Occasional use can justify
hiding a surface. Prefer a popover or modal dialog to reveal hidden components
without occupying permanent space or moving the existing layout. Reserve a
region when detail needs to stay alongside the primary work. Distinguish
actions that intentionally allocate working space (resizing, docking or
collapsing a pane) from actions that reveal or change its contents. Reflow is
part of the former action. Require a concrete workflow benefit to justify
moving surrounding content during the latter.
Choose the control icon from its semantic action and the direction of any
actual movement. Identify which landmarks must stay fixed, and measure them
when the control opens, changes, and closes. Agree on a readable arrangement
before assigning colors.

Decide how each text role should look across the whole screen. Remove redundant
words or move useful secondary explanations to contextual help. Inspect the
relationships between adjacent values, include domain-appropriate units, and
question repeated values before adding a summary. Compare competing
compositions using a quick sketch or structural description when sufficient.
Implement the chosen composition coherently in one pass, then replay the
actual states and critique the rendered result against the decision summary.
Retain evidence-based decisions and failed hypotheses as concise records for
the next iteration.

When a relevant earlier decision record already exists, check its premises
against the current product and reuse the applicable decisions. Read only
the guidance needed to resolve remaining uncertainties, then move into the
implementation. Revisit a decision when its evidence or the task changes.

## Sample aesthetic choices

User preferences, existing brand constraints, accessibility, interaction
semantics, data encodings, and the product's chosen interaction concept are
fixed requirements. Within them, consider several visual treatments of each
concept. Deliberately vary the palette, typography, surface treatment, shape,
and density. These choices should provide coherent alternatives and can be
sampled reproducibly.

Screen large-area visual families against the actual constraints before you
sample colors and texture. The native `sample_families` function can make a
repeatable draw across product identities from light-chromatic, dark-chromatic,
split-contrast, dark-neutral, and light-neutral families. A family describes
the dominant fields and surfaces across the screen, not the accent color.
For a single new product, pass its identity in a one-element list. For a cohort
of unrelated products, make one draw for the cohort so families do not repeat
until needed. Exclude unsuitable families for actual brand, readability, or
environment constraints. The draw is a starting treatment to interpret through
the product's own material, typography and interaction. Record why a family
was rejected if it conflicts with evidence or the user's constraints.
Choose the composition through product reasoning; sample the compatible visual
treatment. Routine changes retain the existing visual identity.

For a reproducible draw, run `python3 design-system/direction.py --seed PROJECT-IDENTITY --product PROJECT-IDENTITY`. Repeat `--product` for a cohort and `--family` to supply the screened family choices.

Prepare a JSON brief with an intent, constraints, and at least two directions.
The direction's reason and interaction describe the reasoning above. Its
choices are aesthetic options screened against the constraints and against the
other choices in that direction. A single-item choice is useful for a
product-specific requirement. Use a separate direction when options require
different combinations.

```json
{
  "intent": "Review daily events and find recurring sources",
  "constraints": ["Semantics use text and color", "Keep existing filters"],
  "directions": [
    {
      "name": "Archive",
      "reason": "People read related records and compare exact values",
      "interaction": "A selectable chronology linked to a record table",
      "choices": {
        "palette": ["ivory and ink", "cool paper and navy"],
        "typography": ["serif headings and sans body", "humanist sans"],
        "surfaces": ["ruled sections", "flat inset surfaces"],
        "shape": ["square corners", "small corner radius"]
      }
    },
    {
      "name": "Instrument",
      "reason": "People monitor changes across tightly coupled events",
      "interaction": "A linked time series and detail table",
      "choices": {
        "palette": ["graphite and copper", "midnight blue and cyan"],
        "typography": ["sans body and mono values", "condensed titles and mono values"],
        "surfaces": ["inset panels", "bordered sections"],
        "density": ["compact", "comfortable"]
      }
    }
  ]
}
```

Run `python3 design-system/direction.py brief.json --seed PROJECT-IDENTITY`.
Use the sampled profiles as candidates, including the rationale and interaction
concept attached to each. The sampler makes a repeatable draw for each aesthetic
axis. The agent evaluates the sampled candidates against the stated constraints
and chooses a coherent direction. Use a new seed to explore alternatives and
keep the final decision in the project's own design notes or style tokens.
Never put the sampler in the rendered application's update or reload path.

## Check the result

Compare the rendered candidates at relevant desktop, docked-pane and phone
aspect ratios. Review a contact
sheet of whole-screen desktop views with names and brand marks covered. At
thumbnail scale look for a recognizable focal artifact, different arrangements
of working regions, and distinctly treated large-area surfaces. A recolored
header, changed accent, swapped font, or a different chart inside the same
panel arrangement supplies little evidence of a different design. If unrelated
products converge on a similar silhouette and dominant surface family,
reconsider the composition and sampled visual treatment before handing them off.
Confirm the concept supports its intended workflow using representative
data, keyboard access, and readable states. Use the [foundations](README.md#foundations)
and [controls](README.md#controls) for the shared interaction requirements.
Review visible labels, compact metadata, formatted values, and familiar actions
with the `compact-metadata` skill. Check for awkward phrases, separator chains,
and missed icon/tooltip opportunities. Check whether meaningful elevation,
layered surfaces, or spatial depth reinforce the chosen interaction and visual
hierarchy.
Review the type, color, and grouping of adjacent content roles. Repeated names,
dates, and values should share a coherent treatment across a collection and
have enough contrast from one another to make their relationships clear.
For every dropdown, use `aligned-dropdowns` and check the chevron and trigger
bounds at both widths. Record any applicable check that fails alongside the
design evaluation instead of substituting a screenshot impression.
Record the selected concept, sample seed, and reason with the implementation.
