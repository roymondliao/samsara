# Who can challenge the result?

Start with the consequence of accepting a wrong answer. Honor any required reviewer, separation of duties or verification method.

| If the claim is wrong | Sufficient challenge |
|---|---|
| A small reversible edit misses its target | Inspect the result against the request. A second reviewer adds little when the effect is directly visible. |
| An ordinary behavior breaks | Derive expectations from the contract. Exercise a normal case and a discriminating counterexample. The implementer can run these checks. |
| A critical invariant could break, a payment could duplicate, data could be lost or exposed, or access could be granted incorrectly | Require evidence beyond the implementer's control for the affected claim. |

## Establish independence

Identify who implemented the change, who controls the expected result and check, and who observed the outcome. Use roles or safe references. A separate process running an author-controlled assertion can repeat the same mistake.

Use an authorized reviewer who independently derives the expected outcome and examines the actual effect, or a separately controlled check with verifiable inputs and results. A required human approval still needs that human. A second agent counts only if it did not author the change and can independently challenge the evidence. Follow [delegation limits](../principles/delegation.md) before involving anyone.

Give the verifier the contract, candidate, constraints and replay path. Let them derive the verdict. Ask what would disprove it and inspect the observations. Preserve valid counterexamples over agreement. If required independence is unavailable, report the gap and keep the claim unknown unless a violation is already established. Continue unrelated checks.

For example, after a payment retry, two successful responses can hide two charges. A reviewer with an independent record of settled charges can check that one logical payment settled once and that a distinct payment still succeeds. Repeating the response assertion cannot establish either ledger effect.
