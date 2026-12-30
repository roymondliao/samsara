# Resume from observable state

Reconfirm the goal, authority, version and remaining work. Inspect what actually happened. Reuse completed effects and valid checks. Keep attribution unknown when the source of a change cannot be confirmed.

| Interrupted work | Safe next step |
|---|---|
| Your own read-only check | When the process has stopped, the check has no side effects and scope and inputs still match, rerun it directly. An interrupted run proves no pass. |
| Local writes | Compare the current files and intended changes to the same baseline. Preserve unrelated edits. Apply only the missing, authorized difference after checking [write conflicts](../principles/write-conflicts.md). Report overlapping edits to the owner. |
| External or shared effects | Check the receiver's state and [retry contract](../principles/idempotency.md). A timeout or unchanged local file cannot prove non-execution. Resume only confirmed safe steps. |
| Delegated work | Use the harness's native status, results and any original handle. Confirm the worker has stopped before reassigning its scope. Inspect its effects using the rows above. Recheck [delegation boundaries](../principles/delegation.md) before any new handoff. |
| Claimed RSI work | Follow [inbox recovery](../references/rsi.md#reconcile-and-release). Keep the claim until the host confirms the stop and reconciles the result. |

When effects remain uncertain or work may still be running, stop dependent actions. [Hand off](../principles/handoff.md) what is known, what remains in doubt and the next check. Never invent a receipt, bypass a live job or reset the whole tree.
