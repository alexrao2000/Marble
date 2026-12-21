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

## Sample aesthetic choices

User preferences, existing brand constraints, accessibility, interaction
semantics, data encodings, and the product's chosen interaction concept are
fixed requirements. Within them, consider several visual treatments of each
concept. Deliberately vary the palette, typography, surface treatment, shape,
and density. These choices should provide coherent alternatives and can be
sampled reproducibly.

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

Compare the rendered candidates at desktop and phone widths. Look at layout,
silhouette, typography, palette, and surfaces together. If the result looks like
another recent project, decide which aesthetic dimensions can change and draw
again. Confirm the concept supports its intended workflow using representative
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
