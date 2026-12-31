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

## Land dependent pull requests

Trace the actual base of each PR to the intended destination. Separate the branch used for review from the branch that must receive the final change. Check which prerequisite each child consumes. A passing child cannot supply a missing parent.

1. Evaluate each PR against its own base and [merge conditions](../playbooks/shipping.md). Identify the uninterrupted sequence of ready, authorized changes starting at the destination. A later PR may be ready relative to its parent while still waiting to land.
2. Land one change at a time. A queued parent still blocks its children. Confirm the merge commit reached the intended destination before advancing. If it landed elsewhere, report that result and stop dependent actions.
3. Refresh the child's actual base and head. After a squash or rebase, inspect the remaining diff for duplicated or lost changes and check the prerequisite on the integrated result. If the base is wrong, stop and identify the needed correction. Retargeting, rewriting history or pushing needs its own authority.
4. [Reassess prior evidence](evidence-validity.md), approvals and required checks on the new candidate. Recheck each affected descendant, preserving the original scope. Never extend the authorized set because another PR turned green.

For example, if the guard lands but the creation PR still targets the old guard branch, merging creation could leave the public API absent from trunk. Verify the destination and exercise competing requests against the integrated guard before declaring creation ready for trunk.

## When the order is impossible

If cancellation requires listing and listing requires cancellation, show both edges. Ask which operation actually consumes the other's result. A shared read contract may break the cycle once confirmed. Until then preserve the block. For a missing prerequisite, request its source and expected result. Continue an unrelated change only after checking its own dependencies and shared writes.
