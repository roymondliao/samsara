# Follow a pull request

Confirm the repository, PR, current head and base. Use the [GitHub guide](../references/github.md) on GitHub. A closed or merged PR ends monitoring. Report its observed state.

| User's goal | Scope |
|---|---|
| Check status | Read once. Report state, checks, reviews, unknowns and the next blocker. |
| Handle review comments | [Triage the requested threads](../references/review-triage.md). Analysis alone ends with findings. |
| Monitor | Watch only until the requested condition or time limit. If the goal is merge readiness, use [shipping](shipping.md) for a read-only assessment. |

Watching grants no changes. Fixes, pushes, reruns, replies and thread resolution must each fit the user's authorization. No mode grants merge, rebase, retargeting or force-push.

## Work through blockers

1. Check conflicts and stale bases first. Identify the affected branches and stop dependent work. Keep independent findings visible.
2. Separate required approvals from unresolved discussions. Apply [review triage](../references/review-triage.md) to disputed claims. Leave owner decisions to the owner.
3. Match failing jobs to the current SHA. Compare the failure with the base or a known control. Separate regressions, existing failures and infrastructure issues. For authorized [repairs](repair.md), verify the fix and apply [sharing checks](security-review.md) before an authorized push. Keep the original failure visible if a rerun passes.

After a head or base change, refresh affected checks, approvals and threads. Stop at the requested result, a human decision, an unavailable capability or the monitoring limit. Report the last observation and next check. Only claim continued monitoring when a live host operation exists.
