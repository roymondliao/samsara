# Evidence bounds a claim

Before declaring success, identify what would disprove the claim and how another person could check the same artifact. Use native evidence directly when sufficient. Run a bundled checker when requested, required by the contract or useful for an unresolved structured comparison. Reformatting a result adds no independent evidence.

1. Fix the expected behavior from requirements or an independent contract. If a check changes with the implementation, explain the change and demonstrate that the known defect still fails and normal behavior passes. Require authority to relax a criterion.
2. Match the actual loaded version, local changes, inputs, environment and scope. Before reusing an observation, [check what still holds](../references/evidence-validity.md) for each claim. A shared HEAD is insufficient.
3. Use observable results. A skipped test, successful command, reviewer agreement, self-assessment or improvement alone cannot establish compliance. Require [independent verification](../references/independent-verification.md) when policy calls for it or a false pass could cause material harm.
4. Report valid counterexamples first. Keep missing evidence visible even when another condition fails. Never generalize local results to unseen tasks or treat passing as permission to act.

Trace each implementation verdict to the affected code and reproducible evidence. Choose a [verification strategy](../playbooks/verification.md) that can expose the relevant failure. Separate design guarantees from observed program behavior. Keep required checks distinct from unused options.

## Every verification mechanism must itself be verifiable

- **Law, authority and scope.** State the required behavior, the independent source that established it and the boundary of the claim. An ambiguous rule needs a design decision.
- **Reach.** Identify an observable event that confirms the target situation actually occurred. Inputs, labels and a successful exit alone cannot establish reach.
- **Detection.** Show that a legal case passes and a relevant violation trips the intended rule. Reuse credible controls for the same checker and conditions. A crash or unrelated failure does not count.
- **Gap.** If a check misses a defect, withdraw dependent passes and locate the first missing observation or wrong assumption. Preserve independent counterexamples.

Missing reach or discrimination evidence leaves the affected claim unknown. Keep the check proportional to the risk. A direct observation and a contrasting example can suffice.

## Check the check

Verify the actual output. Run the feature, inspect the diff or read back the resulting state. When a check fails, suspect the observation method before the system.

Judge each test against two imagined edits:

- **Break the behavior** with a wrong value or a skipped or doubled effect. The check must fail. Derive expected values independently.
- **Change the internals** and keep every observable result. The check should still pass. Prefer public outputs and effects over call order.

Pair “this never happens” with a case where it does happen. Keep the original threshold fixed when the target proves difficult. Report the blocker and counterexample.

## When a number drives a decision

State the decision threshold and expected noise before measuring. Rule out skipped or cached work, errors and paths that never ran. Keep the run count, the spread, and the limiter with the number. Treat differences within run-to-run noise as inconclusive.
