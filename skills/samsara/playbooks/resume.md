# Resume after interruption

Recover the original [dispatch](delegate.md), operation ID, targets, before snapshot, expected changes and receipts. Reconfirm the current purpose and [authority](../principles/delegation.md). Follow [conflict rules](../principles/write-conflicts.md) before any retry.

1. Inspect each target. If its content already includes the intended result, reuse that state without writing again. A missing receipt still leaves attribution open. Record any late reply, including a silently changed model or effort, and recheck the claims affected.
2. If the effect is partial, unobservable or possibly still in flight, stop dependent actions. Identify the missing receipt, observation or completion signal. An unchanged file alone cannot prove a job never ran.
3. Retry only after independently confirming non-execution, rechecking scope and budget, and passing preflight with the same operation ID. Do not create a new ID to bypass active work.
4. If current and proposed changes diverge, compare both to the same base. Preserve unrelated edits. If disjoint, rebase the proposed change on the new snapshot, check authorization and verify the merge. If overlapping, report the path, base range and competing changes to the owner. Never reset the whole tree.

[Hand off](../principles/handoff.md) completed effects, missing [evidence](../principles/evidence.md), unresolved operations and the next check. Do not repeat settled work.
