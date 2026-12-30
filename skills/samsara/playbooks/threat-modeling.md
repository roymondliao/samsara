# Model a change before exposing it

Use for an explicit threat model or a material change in identity, permissions, untrusted input, private data, privileged execution, dependencies or external effects. For a local change with no relevant boundary shift, keep the existing checks. Reuse the shared Base and [security by design](../principles/security-by-design.md). A design request ends with a proposal.

## Follow one real use

1. Start with a confirmed user outcome. Name the protected resource, permitted actor, purpose, expected effects and forbidden outcome. Distinguish project policy from observed behavior. If the owner has not decided who can receive a field, show the smallest example that separates the options.
2. Trace source → [trust boundary](../principles/trust-boundaries.md) → decision → effect → recipient. Include alternate callers, jobs, retries and failure paths where relevant. Identify which identity each step actually uses and apply [least privilege](../principles/least-privilege.md).
3. For [sensitive data](../principles/sensitive-data.md), follow the field beyond the immediate response. Check who needs it, whether it can be omitted, where copies persist and what happens on expiration, deletion or revocation under the agreed policy. A permitted read can still disclose unnecessary information.
4. Vary a single condition such as the actor, tenant, time of revocation, entry point or recipient. State the plausible harm, who is affected, what currently stops it and which observation would expose a failure. Prioritize serious consequences and reachable paths. Keep unexamined required paths visible.

## Return a control decision

For each material risk, link the rule and source, path, existing or missing control, owner, check and residual uncertainty. Use [project-native controls](../references/secure-coding.md) for implementation choices and [dependency checks](../references/dependency-security.md) for new or changed executable inputs. Do not prescribe a stack merely because it appears in an example.

Return to the caller with the smallest safe scope. For authorized implementation, include each necessary control in the same delivery slice and use [security verification](../references/security-verification.md) to test its effect. For design only, describe the checks as predictions. A missing policy blocks only decisions that depend on it.
