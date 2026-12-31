# Choose how to verify a claim

Start with the decision the evidence must support. Keep the scope of the parent task. For a test plan, describe checks and expected outcomes. In a read-only review, inspect available artifacts and run only authorized checks. Permission to add tests does not grant permission to repair production code.

## Find the evidence gap

1. Take the expected behavior from a requirement, invariant or independent acceptance example. For existing code, separate inferred behavior from confirmed requirements.
2. Name a plausible failure, the observable difference that would expose it and a normal case that must still work. Pin the version including local changes, conditions and acceptance threshold before running anything.
3. For prior observations, [check validity](../references/evidence-validity.md). For high stakes or an explicit requirement, establish [independence](../references/independent-verification.md). Honor mandatory checks. Choose the smallest check that distinguishes correct from broken behavior. A simple boundary case may be enough.

When coverage starts from a few examples, [expand the scenarios](../references/scenario-expansion.md) or reuse an existing set. Keep the original control. Test consequences of confirmed rules and flag unresolved product choices separately.

## Match the observation to the risk

For executable tests, choose where to observe the effect. A unit can expose a local rule, an integration test can expose a broken contract between components, and an end-to-end test can expose a failure in the complete user journey. Choose how to challenge the rule separately. These examples can be combined.

| What could go wrong? | How to check it |
|---|---|
| Unauthorized effect, excess collection or disclosure | Use [security verification](../references/security-verification.md). Observe the permitted and denied cases, state, recipients and downstream copies with synthetic data. |
| Invalid call or incompatible type | Check the public contract and run the project's type checker or static analysis. Exercise runtime behavior separately if the type cannot express it. |
| Off-by-one or unexpected input combination | Try values on both sides and at the boundary. For a large domain, generate inputs against an independent property. Keep the seed and smallest failing case. |
| Wrong route, missing side effect or partial commit | Send real requests across the affected boundary. Check the caller's reply and resulting state, including a rejected request. |
| Race, interruption or duplicate retry | [Check identity and recovery](../principles/idempotency.md). Force the relevant order with a barrier or interrupt an isolated fixture around the commit. Inspect both callers, durable state and downstream effects after restart. |
| Latency or capacity regression | Fix the workload, units, sampling and threshold. Capture the relevant distribution or peak. For a structured delta, [compare observations](../tools/compare-observations/TOOL.md) under matched conditions. |
| The test accepts a broken implementation | Replay a known failure or mutate one behavior in an authorized disposable copy. Verify the intended assertion catches it and a legal case passes. |
| A requirement calls for exhaustive exploration of a bounded model or proof under explicit assumptions | Use [formal verification](../tools/formal-verification/TOOL.md) for that property. Connect any implementation claim to native tests and report the two scopes separately. |

## Verify the check

Use a project-native check when it already answers the question. For a required or unresolved structured verdict, [check evidence](../tools/check-evidence/TOOL.md) against supported criteria. Neither bundled tool collects observations or establishes independence.

1. Identify what proves reach. Confirm it in the actual events or trace, including the relevant intermediate steps. If reach is a prerequisite, track it separately from the outcome.
2. Calibrate with a known legal case. Change one observation in a copy to violate the rule. Confirm the change took effect and that the intended assertion rejects it for the expected reason. Reuse existing controls when applicable.
3. For interacting actions, independent models, shrinking or a missed defect, follow [oracle testing](../references/oracle-testing.md). If calibration fails, stop relying on that check and reassess affected verdicts.

## Run and report

Use the project's native runner and conventions. Place tests beside the affected module or integration boundary. When adding a regression test, reproduce the defect first if possible. After an authorized fix, rerun the same trigger, normal case and affected suite. Preserve commands, evidence locations and any conditions needed for replay.

Apply the [evidence principle](../principles/evidence.md). Lead with material failures. For each required claim give the expected and observed effects, method, verifier or evidence source, snapshot and gaps. When reusing a result, explain why it still applies.

- A valid counterexample fails the affected claim. Keep remaining gaps visible.
- Missing required evidence leaves the claim unknown. Continue independent checks. Do not silently substitute another method for a required one.
- Pass only within the observed scope. Unselected optional methods have no bearing on the verdict. Aggregate required claims with **fail > unknown > pass**.
