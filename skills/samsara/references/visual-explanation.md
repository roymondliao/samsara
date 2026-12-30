# Show the relationship that matters

Start with the decision and its consequence. Draw when requested, when a dependency or failure branch would be easy to miss, or when a reader signals confusion. Change the view or example if the first one failed. Prefer a sentence for a single fact.

| Reader needs to see | Useful view |
|---|---|
| When an action becomes safe | Sequence with the deciding event, failure and missing reply |
| Where retries can lead | State transitions with triggers, loops and exits |
| What moved between versions | Before and after with stable names and aligned positions |
| Where data travels | Flow with data classes, recipients and trust boundaries |
| Which promise lacks proof | Table connecting a rule, control, observation and gap |
| What a plan depends on | A backward tree from the outcome to prerequisites, choices and evidence |

## Draw a backward plan

Read downward as “requires”. Separate **AND** obligations from **OR** alternatives. Label each leaf with a verified starting fact, a proposed action, a pending check or an explicit unknown. Keep a critical gap visible even when summarizing. Show the decisive branch first. On request, expand the full known plan, marking unexplored branches without inventing detail.

Illustrative plan, with no execution evidence:

```text
Goal: archived invoices remain available to their owners
  AND
  ├─ Preserve the document
  │    OR
  │    ├─ Keep it in place [proposed]
  │    └─ Move it to archival storage [proposed]
  └─ Enforce ownership on download [unchecked]
```

Either storage choice still requires an access check. Confirm an owner can download and another account cannot. The diagram alone establishes neither result.

## Check the view

Use the reader's medium. Use plain text or a table when diagrams cannot render. For a rendered diagram, explain the arrows and give a short text equivalent. Keep names, direction and inputs stable. Label predictions and unobserved effects. Check the normal path and a counterexample against the source. Split dense views around a shared reference point. Never rely on color alone.

Use [safe data](../principles/sensitive-data.md) in labels, alternative text and metadata. Do not upload data, install tools or create files just to explain something.
