# Expand an example into acceptance scenarios

Use when a product or feature example leaves important behavior open, or when asked to find missed cases. Start with the user's intent, a rule or a single example. Keep the parent task's permissions. Planning ends with proposed scenarios and checks. A direct tool request needs no expansion.

## Establish what the example settles

Preserve the original example as a control. Identify the actor, starting state, preconditions, ordered actions, expected replies, state changes and side effects. If given only a rule, propose a minimal legal example and a violation. Mark any invented inputs as illustrative.

Check the [project contract](../principles/project-alignment.md) before asking the user. Classify each expectation by its basis.

- **Confirmed** — stated by the user or an applicable decision. Cite the source and its scope.
- **Derived** — follows from a confirmed rule. Show which rule and why it applies. Keep all allowed outcomes when several are valid.
- **Open** — plausible policies give different answers, sources conflict or a premise is missing. Current behavior is an observation. It cannot settle the policy on its own.

Try to find a second rule that fits the same example. If it predicts a different result elsewhere, the example alone cannot establish the broader rule.

## Explore the highest-impact gaps

Start with a likely or costly failure. Change one condition while holding the rest fixed. Combine changes only where their interaction matters.

| If behavior depends on | Try |
|---|---|
| Inputs or state | An empty or populated state, the exact boundary and its nearest neighbors |
| Order or repetition | Reverse adjacent actions, repeat a request or undo and reapply it |
| Time or failure | Interrupt before and after the visible effect, delay a reply or retry after timeout |
| Actors or permissions | Change the actor, overlap operations or revoke permission between steps |
| Other features | Let another supported operation change the same state between actions |

Keep a variation if it separates policies, reaches a distinct risk or tests an obligation. Merge equivalent cases. Use the existing [exploration budget](../principles/exploration-budget.md) across the task. Stop when a case settles the decision or further exploration adds no material distinction. Preserve uncovered requirements and their impact when a limit intervenes.

### Example of bounded exploration

A storage quota must hold under concurrent writes while normal writes still succeed. Suppose this task allows two alternatives per choice. Of four approaches explore at most two, keeping all three obligations. If only the goal fits, all three remain unknown. Use the actual task limits elsewhere.

## Give the human the smallest decision

Lead with one concrete starting state and action, the competing observable outcomes and their consequences. Ask only about unresolved choices that affect the requested work. Continue independent branches. Never turn an open choice into a required assertion, implementation default or formal invariant.

For example, a successful change from one item to two leaves the zero case open. If a contract already defines zero, apply it. Otherwise show a concrete choice.

| Same starting state and action | Possible outcome | Observable difference |
|---|---|---|
| One item, set quantity to zero | Accept and remove | The line disappears and the total changes |
| One item, set quantity to zero | Reject and preserve | An error appears and the cart stays unchanged |

Other policies may also fit. Once the owner decides, keep the decision source, update affected cases and retire superseded assumptions. For a rejection policy, check both the error and unchanged state. An error alone would miss a partial update.

## Connect each settled rule to evidence

For each distinct risk keep the source, setup and action, allowed outcome, observable violation and proposed check together. Reuse the project's formats. Separate predictions from observations. Show the decisive case first and keep the remaining cases available for replay.

- Use [verification](../playbooks/verification.md) to choose the smallest sufficient check. For stateful histories, use [oracle testing](oracle-testing.md) to compare intermediate effects and shrink a disagreement.
- When the question concerns all reachable states or progress in a bounded model, map actors, states and actions to TLA+ and name the invariant or progress property. For a universal calculation, state the types, hypotheses and conclusion in Lean. Use the [formal verifier](../tools/formal-verification/TOOL.md) only within scope. A proof conditional on a proposed policy cannot confirm that policy.
- For an implementation claim, replay relevant traces and check each premise at its enforcement point. Report design results separately from native test observations. A missing verifier leaves that obligation open.
- With write authority, preserve confirmed decisions in project tests and link their source. Investigate an escaped defect against the original rule and the check that missed it. Route only reusable method gaps through [session evidence](session-end.md).
