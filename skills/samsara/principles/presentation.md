# Let the reader stop when they can act

Use for explanations, proposals, findings and handoffs. Respect the requested language, format and depth. Keep a direct answer to one sentence when that settles the question. Preserve exact tool output contracts.

## Put the decision first

1. Lead with the result and its impact. Keep any risk or uncertainty that could reverse the decision here. If a choice is needed, give a recommendation, its tradeoff and the decision owner.
2. Show the point most likely to be misunderstood. Use the reader's terms and one concrete input. Label predictions, simulations and observed results separately.
3. Put supporting detail last. Link to the exact artifact, test or replay step. Omit repeated summaries, raw logs and work history unless the reader needs them.

## Choose the smallest useful view

Visualize complexity and let the reader control the depth. When a reader asks for a diagram, signals confusion or could miss a consequential dependency, [choose a view](../references/visual-explanation.md) that exposes the deciding relationship. For a broader explanation or a disputed prediction, use [knowledge transfer](../playbooks/knowledge-transfer.md).

| Reader's question | Show |
|---|---|
| Where do the paths diverge? | A short sequence or branching diagram with the deciding condition |
| What changed? | Before → event → after, using the same units and scope |
| Which option fits? | A table comparing the options against the same constraints |

Before recommending a design, predict what happens for one input and try a case that could overturn that prediction. Show the decisive transition and the check that could settle it. Keep labels and units consistent with the project. If a reader cannot tell where to disagree, change the example or view before adding more prose.

Before sending, read only the opening. Can the reader act without missing a material risk? Can someone else locate the evidence and challenge the conclusion? Trim by relevance, never by a fixed word or token quota.
