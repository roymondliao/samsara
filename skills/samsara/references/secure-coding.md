# Adapt a protection to the project

Read the nearest working example, project conventions, tests and deployed configuration. Find the component that can actually prevent the outcome. Reuse its interface when it covers every affected caller. If it does not, explain which path forces a different choice.

| Decision | What to enforce and check |
|---|---|
| Who acts on whose resource? | Bind identity to trusted session or service context. Enforce the action, resource and tenant relationship before data access or mutation. Recheck at delayed execution or delivery if policy requires current access. |
| Where does external data acquire meaning? | Parse at the boundary, constrain accepted fields, validate domain rules and use the receiver's safe binding or encoding APIs. Include imports, rendered output and exported files. |
| Which fields may leave? | Select permitted fields before serialization. Keep diagnostic value through safe event categories and request references. Check exception paths, telemetry, notifications, caches and temporary outputs. |
| What happens on rejection or interruption? | Decide which effects must be atomic. Prevent unauthorized writes and queued work, preserve required audit events and exercise cleanup, retries and recovery. |
| Which environment enforces the rule? | Use the project's approved secret store, platform permissions and established security libraries. Confirm effective identities and configuration in the environment covered by the claim. |

## Same outcome, different enforcement

A customer may export only their own records and only two approved fields.

- **Service policy.** Trace the request, background producer and download operation. Reuse the existing policy if each protected operation invokes it with the intended identity. Verify both interactive and deferred paths.
- **Database policy.** Verify the actual connection roles used by the request and worker, including whether they are subject to the rule. Check the exported file's recipients and fields separately. A row policy alone cannot control a file after it leaves the database.

If either project already provides a safe abstraction, use it. If only the client hides an action, identify what must enforce the rule at the protected resource. Add the project's native regression check alongside the affected module or integration boundary. Keep private samples out of fixtures.
