# Plan and execute a scoped change

Start from the shared [Base](understand-project.md) (per [project alignment](../principles/project-alignment.md)), authorized scope and target behavior. For interacting conditions or alternatives, use [backward planning](backward-planning.md) with its [effective budget](../principles/exploration-budget.md).

## Gate authority first

- Narrow allowed actions before designing or editing. For design only, deliver options, impact and the affected design without editing product code.
- Mentioning a PR or release grants no commit, push, merge, or publish authority.
- Keep defects in [Repair](repair.md) and read-only audits in [Review](review.md); compose them when a change uncovers a bug or needs a separate check.

## Compose only the steps the gap requires

| Context | Required additions beyond shared Base and Plan |
|---|---|
| Confirmed blank project | Use [project kickoff](project-kickoff.md) to propose a minimal launch and verification path for the first outcome |
| Feature | Added, modified, and removed behaviors; update affected contracts and acceptance |
| Performance | Fixed measurement conditions, bottleneck evidence, cost, and before/after delta |
| Refactor | Structural burden, expected benefit, and pinned observable behaviors to preserve |
| Migration | Start/end states, compatibility window, data conversion, cutover, and recovery |
| Integration | Interface version, error semantics, permissions, and compatibility contract |
| Small edit | Minimal diff, impact, and verification; skip full PRD and ADR |
| No matching playbook | Define verifiable work units directly from goal, Base, and constraints; do not commit uninvited |

Combine applicable rows on one Base. For performance plus refactor, share the same input and verify both measured improvement and preserved behavior.

Before choosing an implementation, [expand acceptance scenarios](../references/scenario-expansion.md) when the requested behavior leaves important cases unspecified. Carry confirmed outcomes and their sources into the plan. Hold only branches that depend on an unresolved decision.

Choose the first outcome a consumer can demonstrate. If the origin is unclear, check for existing behavior before proposing a layout. If it stays unknown, state what cannot be established and keep dependent choices conditional.

When boundaries change, use [architecture design](architecture-design.md) to map that outcome to existing or proposed paths. For a feature, break the work down by observable behavior with [delivery planning](delivery-planning.md). Use its ordering guidance for other phased changes. A single clear edit needs only its impact and check.

## Design and unit rules

For changes to access, data flows, external inputs or executable dependencies, reuse or build a focused [threat model](threat-modeling.md). With implementation authority, trace each required control to an actual enforcement point, reuse or implement it in the project's stack, and add or run the relevant checks. If enforcement depends on a missing grant or deployment, keep the affected path unexposed and report the gap.

1. Question requirements, remove unnecessary work and simplify before automating. For repeated changes, establish a known-good state, change one unit and verify it before proceeding.
2. For shared or stateful resources, name who creates, holds, releases, and recovers each resource before editing. If retries or interruptions can repeat or lose an effect, [define identity and recovery](../principles/idempotency.md) at the point it takes effect.
3. When adding lasting complexity or simplifying a design, [compare the smallest sufficient options](../principles/right-sized-engineering.md). Explain what each necessary part protects and what would change the choice.
4. Stop splitting once a unit is verifiable in one step. Each work unit specifies baseline snapshot, allowed changes, behaviors to preserve, candidate approach, and counterexample.
5. Record a pre-action Hypothesis (assumption, verification method, falsifier) before executing. After acting, report expected vs. observed results and evidence locations; never backfill the hypothesis from the outcome. If evidence refutes it, withdraw only your own changes that depended on it, preserving concurrent work.
6. When implementing, [read the changed path without its comments](../principles/readable-code.md). Keep the boundary condition and the effect it guards easy to trace.
7. For changes with multiple risks, [choose checks](verification.md) for the affected behaviors before coding. Reuse existing coverage and verify the remaining gaps.
8. For work beyond available capabilities, identify the missing capability and keep its effects blocked.

For a design choice, [show where the outcomes diverge](../principles/presentation.md). Use the same input and vary only the deciding condition. Record actual outcomes only after the run.

Use [compare-observations](../tools/compare-observations/TOOL.md) for comparable measurements and [check-evidence](../tools/check-evidence/TOOL.md) under [evidence rules](../principles/evidence.md) for verdicts. [Hand off](../principles/handoff.md) the chosen branch, work units, Hypothesis records, open decisions, and evidence locations. If new evidence invalidates Origin, End, or constraints, return to [Base](understand-project.md) or [Plan](backward-planning.md) and recheck only dependent units.
