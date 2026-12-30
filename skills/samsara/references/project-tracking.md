# Hand off the next decision

Use this when asked about delivery status, resuming a plan or updating a project record. Lead with what can start, what is blocked and the next check or decision, naming the owner if known. For a status request, stop after reporting. No work, assignment or publication follows from readiness.

If asked why a decision changed or how it affects a user, [explain the change](../playbooks/knowledge-transfer.md) from the same record and evidence. A status label alone cannot establish the reason.

## Reconstruct the current state

1. Identify the project, current grants, requested outcome and team-designated record. Read the relevant issue, board or plan and follow its links to the actual changes and observations. Use the current snapshot including local edits. If access is missing, distinguish last known status from current unknowns.
2. Compare the record with the prior handoff. A newer assignment supersedes an old summary. A new assignee does not invalidate a test. A changed interface may invalidate its consumers' evidence. Flag conflicts and recompute only the affected prerequisites.
3. Keep recorded progress separate from the [evidence verdict](../principles/evidence.md). For each required outcome record its source, expected effect, observed effect, version and replay location. A counterexample fails the affected claim. Missing reach, detection or required observations leave it unknown. Aggregate required claims in order of fail, unknown, pass. Keep gaps visible.
4. Check what each successor actually consumes. A passing contract may unblock one action without establishing the entire feature. Reconcile uncertain effects through [resume](../playbooks/resume.md) before retrying. [Hand back](../principles/handoff.md) decisions still needed and the next safe action.

## Maintain one record within authority

Follow the project's existing terms and workflow. Link from a milestone, if used, to features and their slices. Expand only the active slice into work units. Preserve stable identifiers, names, owners, dependencies, progress, evidence and next actions. A milestone is complete only when its agreed outcomes and review conditions hold. Scope changes belong to the decision owner.

- **Existing issue or board.** Keep its owner and progress fields authoritative. Link to evidence where the team already records acceptance. If the issue says Done while verification is missing, report both. Do not create a parallel tracker.
- **No tracker.** Keep the plan in conversation unless persistence was requested. With a designated Markdown file, update just the relevant entry. A short plan may use ready, active, blocked, awaiting acceptance and complete. Each block names its release condition.
- **Authorized update.** Re-read the target and revision before writing. Preserve concurrent edits. If the same field changed, present the conflict and proposed difference. Apply only authorized changes and verify by reading back. If the result is uncertain, reconcile before another write. Never put project progress in a personal profile or the improvement inbox.

## Example handoff

Suppose the team merged creation and assigned the remaining check to Sam. A matching contract test reads back the same ID. The first writer finished before the second entered.

> Cancellation design can use the confirmed ID contract. Creation is merged, but concurrent safety is unknown. Sam needs a trace showing competing writes, both replies and the durable result. No tracker changes made.

On a board, link the ID test and trace from the existing issue. In a Markdown-only project, the same facts can fit in one row. Replace the illustrative labels with the real revision and evidence links.

| Slice and owner | Progress | Acceptance and evidence | Next action |
|---|---|---|---|
| Create reservation · Sam | Merged | ID round trip passed on the merged revision. Sequential trace leaves contention unknown. | Sam captures competing writes. Cancellation design can start. |

If overlapping writers both succeed and leave duplicate records, report a failure. If exactly one succeeds and the calibrated check confirms one durable record, that interleaving passes. Neither observation alone changes the independently verified ID contract or grants release permission.
