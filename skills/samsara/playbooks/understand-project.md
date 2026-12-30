# Establish the project baseline

Use for unclear intent, conflicting requirements or missing project context. Skip for a well-defined tool request. Build one [Base](../principles/project-alignment.md) from the request and authorized evidence.

**Clarify.** Identify the user, reason, goal, limits and acceptance examples. Resolve upstream questions first. If words are ambiguous, [reframe them](../references/reframe.md). If the expected outcome is disputed, [restate the goal](../references/in-your-own-words.md) and [contrast the predictions](../principles/presentation.md) on the same input. Check the original source. For explanation alone, stop with [knowledge transfer](knowledge-transfer.md).

For protected actions or [sensitive data](../principles/sensitive-data.md), distinguish the permitted actor, purpose, fields, audience and lifetime. Mark missing policy as an open decision. A working example cannot grant new access.

**Investigate.** Reuse the glossary, feature map, requirements, architecture and decisions. Inspect code, README, behavior and history. Missing docs alone do not imply a blank project. Mark origin as existing when evidence survives, none only when absence is confirmed, otherwise unknown. Record candidate assumptions with tests. Preserve conflicts and their effect on the decision.

When the user supplies a rule or an example, [expand scenarios](../references/scenario-expansion.md) if it leaves a material choice open or the user asks for missed cases. Show a distinguishing example and keep confirmed behavior separate from proposed policy.

| Context | Add only what is missing |
|---|---|
| Kickoff | Confirm whether this is a blank start, an extension or still unknown. Identify the audience, purpose, first observable outcome, initial responsibilities and decisions actually made |
| Feature | Behaviors added, changed or removed and affected contracts |
| Bug | Trigger, expected and observed results, impact and cause. Stay in investigation if unreproduced |
| Performance | Fixed conditions, bottleneck, measurement cost and before/after |
| Refactor | Structural burden, expected benefit, observable behavior to preserve |
| Migration | Start, end, compatibility, conversion, cutover and recovery |
| Integration | Interface versions, error behavior, permissions and compatibility |
| Small edit | Minimal diff, impact and verification |

Combine relevant rows. When the user is away continue reversible checks within scope. Leave changes to public promises or goals pending for their owner. Reopen Clarify when new evidence invalidates the goal. [Return](../principles/handoff.md) the shared Base, conflicts, next decision and evidence locations. Clarification alone stops here, even for an empty repository.
