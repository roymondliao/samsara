# Idempotency and recoverability

Use for product operations where retries, concurrent callers or interruption can change a lasting effect. Skip the protocol for a simple text edit. Interrupted agent work still follows [Resume](../playbooks/resume.md) and its stricter retry rules.

**Identify the effect.** State what the caller intends, when each effect becomes durable and who can confirm it. Repeating one intent must preserve the agreed business outcome. Replies and attempt logs may differ. Use the project's identity contract, such as a resource and desired state or a request key scoped to a caller and operation. Check how long that identity remains valid.

| Situation | Expected behavior |
|---|---|
| Same intent retried after success | Return or reconstruct the confirmed outcome without repeating the effect. |
| Same key with conflicting input | Detect the conflict. Preserve the original result and follow the contract for rejection or clarification. |
| Equal content under separate requests | Respect distinct intents unless a business rule makes them the same operation. |
| Two attempts overlap | Enforce ownership where both writers meet. A separate check followed by a write can let both through. Verify both replies and the final effect. |

**Recover from evidence.** Inspect authoritative state for each step. A timeout, missing local record or expired key alone cannot prove non-execution.

- If execution is confirmed absent and no attempt can still commit, retry only within authority and the identity contract.
- If partly complete, keep confirmed effects. Resume only safe remaining steps. Check the impact, authorization and retry safety of any compensation before applying it.
- If the outcome is uncertain, query the receiver with the original identity. Replay only under an explicit receiver guarantee that still covers this request. Otherwise stop dependent work, report the uncertain effect and name the next check or human decision. Never mint a new key to escape uncertainty.

**Test the boundaries.** In isolation, interrupt just before the effect and just after it but before the reply. Restart, reconcile and retry where allowed. Observe the receiver's actual effects as well as local state. Exercise overlapping attempts and a legitimate second request. A local transaction can protect local state while a remote effect remains unresolved. Reuse an existing constraint, conditional write or receiver guarantee wherever it covers the full risk.
