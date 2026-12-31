# Explain what changes the reader's decision

Use for explanation, teaching or catching up. Answer one clear fact directly. Stay in the conversation unless the scope includes a separate deliverable. Permission to produce a diagram grants no implementation, tracking or memory updates.

## Start with the question

Identify the reader's next decision and the relevant version. Use only the parts below that resolve the question.

- **What changed?** Compare a confirmed starting point with the current artifact, including local differences. If the starting point is missing, describe the present and leave the delta open. For backlog or readiness alone use [project tracking](../references/project-tracking.md).
- **How does it work?** Follow one input through the actual entry, state transitions and effects. Label a prediction from code separately from observed execution. If the reader wants new findings or a test, switch to [review](review.md) or [verification](verification.md) within scope.
- **Why?** Look for an original requirement, decision record or attributable explanation. Distinguish the historical reason from a plausible benefit today. If no source establishes the motive, say so.

Lead with who is affected and what they can safely do. Point to the decisive evidence and the next check only when useful. A rule and a conflicting observation can both be reported.

## Choose the missing piece

- For unfamiliar or overloaded language, [reframe the terms](../references/reframe.md).
- To check the intended outcome, [restate it in your own words](../references/in-your-own-words.md).
- When order, dependencies or alternatives could hide a decisive difference, [choose a visual explanation](../references/visual-explanation.md) before the reader has to ask. Preserve an existing plan's decisions and gaps. For a new plan, use [backward planning](backward-planning.md) first.

## When predictions differ

Use the same input and compare the predicted outcomes against the source. Correct only what depends on the difference.

| Finding | Next step |
|---|---|
| The explanation or diagram misstates a known fact | Fix the label, relationship and affected conclusion. Retain valid observations. |
| The original intent was misunderstood | Correct the [baseline](understand-project.md) and revisit affected decisions and acceptance cases. |
| The owner wants a different rule going forward | Preserve the old scope. Identify compatibility and [change](change.md) implications for the new rule. |
| Observed behavior violates a confirmed rule | Report the smallest reproducible discrepancy. Enter [repair](repair.md) only with permission. |
| No reply, or only an acknowledgement | End the explanation. Leave unmade decisions open. |

If the difference matters and the source cannot settle it, ask the owner only for that decision. No routine quiz or sign-off. [Hand off](../principles/handoff.md) the same facts, disagreement and next check. Agreement on one example establishes only that prediction. Keep policy approval, implementation evidence and authority to act separate.
