# Choose where a change belongs

Use when a responsibility, state owner, interface or dependency may change. Start from the shared goal and one representative use. For an existing system inspect its conventions, relevant decisions, callers and tests. For a new system use the proposed starting path. Distinguish observed, proposed and inaccessible paths.

1. Trace the public operation through the code to its result, side effects and failure response. Find alternate writers and affected readers. Follow [domain modeling](../principles/domain-modeling.md) for state transitions and [module boundaries](../principles/module-boundaries.md) for ownership.
2. For each affected responsibility, show the path to reuse, modify or add, its allowed dependencies, contract and verification point. Preserve existing layering and module tests unless a concrete violation justifies moving them. A folder tree alone cannot establish ownership.
3. Before adding a layer, service or source of truth, [test whether the existing design suffices](../principles/right-sized-engineering.md). Compare viable shapes on the same success and failure paths. Explain what the extra boundary buys and what would reverse the choice. Propose an ADR only for a consequential decision actually settled.
4. Hand back the chosen path, shared resources, compatibility obligations, unresolved assumptions and checks. If an entry point can bypass a safeguard, include it in the scope or report the uncovered risk. Do not declare a design verified by inspection alone.

When trust or data access changes, reuse the [threat model](threat-modeling.md) or trace the affected boundary. Name the enforcement owner and any alternate reader, writer or downstream copy outside its control.

See [project structure examples](../references/project-structure.md) for a blank start and a layered codebase. Stop with the design when that is the requested outcome.
