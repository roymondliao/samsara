# Plan delivery from an observable outcome

Use the parent's goal, permissions, snapshot, [shared Base](../principles/project-alignment.md), confirmed scenarios and remaining exploration budget. Reuse the obligations from [backward planning](backward-planning.md). Read only the sections needed for this request.

## Choose the first demonstration

Carry relevant [threat model](threat-modeling.md) decisions into the first slice exposing the behavior. Include a permitted action, a prohibited effect and any data the recipient must never receive. A separate prerequisite must be effective before exposure.

1. Apply [vertical slicing](../principles/vertical-slicing.md) to features. Start with a consumer, starting state, action through the promised interface, visible result and required side effects. Point to the decision or contract for each expectation. Label examples as predictions until observed.
2. Include one legal control and a violation that could fool a shallow check. Ask about an unresolved policy only when it changes an outcome. Show the competing results for the same input. Keep independent work moving within scope.
3. Trace the demonstration back to the smallest work units. For each, identify the baseline, permitted edits, preserved behavior, proposed change, assumption, check and falsifier. Reuse existing coverage. A unit that already works may need only confirmation.
4. Choose [verification](verification.md) before editing. State how to observe the complete effect, including what must remain unchanged. Check interacting actions at the relevant boundary. See [worked examples](../references/vertical-slice-examples.md) when scope is ambiguous.

For a migration, infrastructure change or refactor, a reversible technical milestone may be the right unit. Name the invariant, verification point, consumer and recovery path. Skip feature decomposition for an obvious small edit.

## Order multiple slices or changes

Apply [incremental delivery](../principles/incremental-delivery.md) when sequencing work. For a single independent outcome, skip the graph.

1. For each dependency record the exact result needed, who provides it, what would establish it and which action waits. Separate product decisions from technical prerequisites. A list order alone creates no dependency.
2. Trace prerequisites to verified facts, decisions or available work. Show missing references and cycles with their affected paths. Do not silently drop an edge. Identify the smallest fact or decision that could resolve it.
3. Lead with ready work in product priority order, reducing significant uncertainty early. Separate parallel design from concurrent writes. Check shared files, migrations and state. Isolate outputs or sequence overlapping writes under one owner. Only [delegate](delegate.md) after authorization and preflight.
4. For a multi-PR plan, show bases, scope, landing order, review conditions, checks and recovery per change. Separate what can start from what can be accepted or released. Recheck shared effects on the integrated snapshot. See [dependency examples](../references/dependency-planning.md) for partial readiness and blocked plans.

## Hand back or execute

For a status request, a cross-session handoff or a requested tracker update, follow [project tracking](../references/project-tracking.md). Reuse the team's source of truth. Report an available next step separately from permission to take it.

Lead with what the user can try first, what would disprove success and the next decision. Planning stops with the requested plan. Do not create files, tickets or branches to illustrate it.

With implementation authority, return the selected units to the calling change workflow. Check one unit before relying on it. Exercise the whole slice through the agreed surface and report expected versus observed results, evidence locations and gaps. A passing set of local checks alone cannot establish the complete journey. If a premise changes, revisit only dependent decisions.
