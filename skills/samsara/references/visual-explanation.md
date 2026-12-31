# Show the relationship that matters

Start with the decision and its consequence. Respect the requested medium. Pick the smallest view that lets the reader see what changes the answer.

| Level | Use when | Deliver |
|---|---|---|
| L1 · Direct | One fact, lookup or small comparison settles it | A sentence, table or text sketch |
| L2 · Diagram | Order, a dependency or a failure path matters | An inline diagram such as a Mermaid sequence or a labeled text tree |
| L3 · Interactive | Readers need to vary inputs, trace linked views or explore branches that hide each other on one diagram | Prefer [offline interactive HTML](interactive-html.md) when file creation is authorized |

Choose directly. If the reader is still confused, change the example or view around the missed distinction. A complex system can still have a one-line answer.

An explicit HTML file request or an agreed deliverable that allows files covers the requested artifact. A request for an explanation or diagram alone, a writable workspace or an unrelated edit grant does not. Without file authority, show the decisive branch inline and offer the interactive version if useful. Preserve read-only scope.

## Choose a diagram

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

Use [safe data](../principles/sensitive-data.md) in labels, alternative text and metadata. Do not upload data or install tools just to explain something.
