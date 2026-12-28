# Challenge a behavioral check

Use when the required result depends on prior actions, an independent expectation is hard to compute, or a defect escaped. Stay within the current test, review or repair permissions. Use the project's runner and existing libraries.

## One history, independent expectations

1. Write a law in project terms. Record its authority, scope and exclusions. Identify an allowed outcome and a precise violation. For nondeterministic behavior compare allowed outcomes.
2. Choose a short sequence of actions that reaches the boundary. Add generated histories when combinations matter. Preserve the initial state, inputs, seed and schedule.
3. If direct measurement suffices, check the law directly. Otherwise implement a simple independent model. Prefer recomputation to sharing the production algorithm or helpers.
4. Drive the real interface with the same history. After each observable step compare replies, durable effects and intermediate state. Confirm the intended situation was reached from observations.
5. On disagreement, replay from a clean state. Remove actions and simplify values while preserving reach and the same discrepancy. Keep the smallest reproduction found and the first divergence. Resolve disagreements against the law. Either implementation may be wrong.

## Investigate a missed violation

| Question | Next check |
|---|---|
| Did the history exercise the risk? | Construct the missing boundary and confirm it was reached. |
| Did the driver observe the consequence? | Check event order and omissions before reducing to a summary. |
| Did both sides share a faulty assumption? | Derive a small expected result directly from the authority. |
| Could the checker distinguish the violation? | Corrupt one observation in a passing history. Require the intended rule to reject it. |
| Did a production mutation survive? | In an authorized disposable copy, confirm the mutation ran. Demonstrate equivalence under the law or retain the gap. |

A changed requirement needs a decision from its owner. A project defect needs a project regression case. For a reusable method defect, follow [session evidence](session-end.md) without expanding authority.
