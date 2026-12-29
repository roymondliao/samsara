# Plan around the result a successor needs

Suppose creating a reservation has landed. Its identifier round trip and stored fields have been checked independently. The product owner has already confirmed who can cancel. The meaning of a conflict in a series is open.

| Consumer | What it needs to start | Evidence or next decision |
|---|---|---|
| Cancel a reservation | Stable ID | A created ID retrieves the same record on this version |
| List my reservations | Owner and time fields | A known record can be read with its owner and interval |
| Reserve ten weeks | Safe conflict handling and a policy for a partial conflict | Verify competing writes. Ask whether a conflict in week five rejects all ten or permits nine |

Cancellation and listing can proceed independently at the handler level. If both edit the same route table, give that edit one integrator or serialize those edits and check both routes afterward. Record unassigned work as unassigned. Don't assume that recurring reservations require cancellation.

## Example landing plan

| Proposed PR | Base and scope | Check and release condition |
|---|---|---|
| Guard writes | Current trunk, store and import path | Exercise competing writes and a legal adjacent interval. Preserve import errors. Check rollback compatibility before rollout. |
| Expose creation | Revision containing the guard, HTTP mapping and contract tests | Submit, read back and challenge a conflict. Apply the project's API review before exposure. |
| Add cancellation and listing in separate changes | Each starts from a revision providing its required contract. Keep handler writes separate. | Integrate the shared routes in order, then exercise both behaviors on the combined version. |

Use local plan names until real PRs exist. If reverting the guard leaves an unsafe endpoint, disable exposure before recovery. Recheck the dependent claims after integration.

## When the order is impossible

If cancellation requires listing and listing requires cancellation, show both edges. Ask which operation actually consumes the other's result. A shared read contract may break the cycle once confirmed. Until then preserve the block. For a missing prerequisite, request its source and expected result. Continue an unrelated change only after checking its own dependencies and shared writes.
