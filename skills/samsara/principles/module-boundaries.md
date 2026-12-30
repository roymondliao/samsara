# Give each responsibility an owner

Trace a real caller to the observable effect and back. At each crossing name the public operation, inputs, result, failure semantics, allowed dependency and owner. Parse untrusted input at the edge. Keep transport details out of domain decisions.

Distinguish the module accountable for a rule from the mechanism enforcing it. Find every path that can change the same state, including imports, jobs and older clients. A guard on the HTTP path cannot cover a direct writer. Place enforcement where every relevant path must obey it or make the remaining gap explicit.

Keep code that changes for one reason easy to find together. Introduce a boundary when it hides a decision, separates conflicting ownership or protects a contract. Check the proposal by tracing one future change. If callers still have to duplicate the same rule, revisit the boundary.
