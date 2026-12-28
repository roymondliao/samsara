# Isolate writes and reconcile effects

Prefer separate targets per writer. Different fields in the same file can still race. Where a shared invariant requires one target, use a single writer, an exclusive lock or a version-checked atomic update.

Read the current state, compare it to the goal, and apply only the difference. Plan for duplicate execution and a crash at every step. Keep attributable receipts and inspect partial artifacts before treating them as stale. Stage a file beside its destination and atomically replace it only after validation.

Check normalized targets and ancestor paths. Two edits to the same base range or insertions at the same position conflict. Preserve the first accepted change until the owner resolves the collision. Recheck the version after waiting for a lock.
