# Make each step safe to depend on

For each step state what becomes usable, who needs it next, how to check it and what stays unavailable. Work from a known baseline. Make the smallest meaningful change, verify its actual effect and record any limits before relying on it.

Keep three decisions separate.

- **Start work** when the specific contracts and decisions it consumes are available. A verified interface can unblock design while a different guarantee is still under test.
- **Accept behavior** when the required observations cover the promised surface and invariants. An internal step, merged PR or green build cannot stand in for that evidence.
- **Release** only under the project's joint guarantees, reviews and explicit authority. Keep incomplete behavior inaccessible if exposing it would violate a promise.

Prefer a sequence that reduces an important uncertainty early. Keep intermediate states compatible or explicitly isolate them with a recovery path. If a check fails, identify what can no longer be relied on. Preserve unrelated work and valid evidence.
