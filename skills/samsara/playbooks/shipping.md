# Decide whether a pull request can land

“Can we merge?” asks for a read-only assessment. Merging requires a request covering the target PR and destination. Use the [GitHub guide](../references/github.md) on GitHub.

## Establish readiness

1. If already merged, report the observed merge. Stop on a closed or draft PR. For an open PR, pin the head and target base revisions. Check conflicts, required approvals, unresolved blocking threads, required checks and applicable merge rules. Distinguish optional checks from required ones. A clean merge alone says nothing about behavior.
2. Evaluate [evidence](../principles/evidence.md) for the combined change against its acceptance criteria. Establish [independence](../references/independent-verification.md) where required. Check [earlier results](../references/evidence-validity.md) against the current candidate. Use [verification](verification.md) for remaining gaps and [delegate](delegate.md) only when authorized.
3. Report **blocked** for a known blocker, **unknown** for missing required evidence or inaccessible rules, or **ready** when all applicable conditions hold. Name the decisive check, verifier, revision and remaining gaps. Stop here for an assessment. Only a ready candidate can proceed to an authorized merge.

## Merge within authority

Refresh the target, revisions and eligibility immediately before acting. Recheck affected evidence after drift. Use the permitted merge method and guard against a changed head. Respect protection and queue rules. Never bypass checks or silently enable a later merge.

For [stacked PRs](../references/dependency-planning.md#land-dependent-pull-requests), start at the root and report the first dependency that prevents progress. A request for one PR cannot authorize landing its prerequisites.

Read back the result. Distinguish queued, pending and merged. Report the merge commit and destination when confirmed. If the result is uncertain, [reconcile](resume.md) before another write. Branch deletion and releases need their own authorization.
