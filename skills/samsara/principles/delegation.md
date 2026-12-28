# Verify authority and capability before delegating

Delegation never expands authority. Grants come from the caller or host, never from the delegated worker.

- **Fresh capability list**: Every host capability query must record `source`, `host_version`, and `queried_at`. Re-check candidates and grants immediately before dispatch; reject stale or revoked entries.
- **No recursive allocator**: The main conversation selects `role`, `model`, `effort`, `tools`, `writable_scope`, and `budget`. An optional allocator uses the default configuration and never recursively selects itself.
- **Normalize before checking overlap**: Compare normalized paths and ancestor/descendant relationships against grants and active operations. Without reliable exclusivity, dispatch conflicting writes serially from the main conversation.
- **Recheck fallbacks**: If a request is denied and you downgrade model, effort, or scope, run the adjusted request through preflight again to confirm it still satisfies every grant and budget limit.
- **Separate requested from effective**: Record requested and effective `role`, `model`, and `effort` separately. Same-named effort across models is not equivalence evidence. If the host does not report an effective value, mark it `unknown`; never copy the requested value.
- **Allow is not completion**: A preflight `allow` only permits the host to accept dispatch. When a reply is lost or uncertain, keep the original `operation_id` and reconcile observed side effects before any retry. If isolation cannot be verified, do not claim an independent review.
