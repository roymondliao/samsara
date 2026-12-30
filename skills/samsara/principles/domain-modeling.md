# Model the rule where state changes

Use the project's vocabulary. Walk a legal action and the smallest violation through the same state. Identify what has identity, what may change, who owns the transition and which combinations must be impossible.

Choose a representation that makes the rule easy to check. A value type can carry a valid interval. Explicit states can replace flags that contradict one another. Use a small table of transitions when order matters. Keep a straightforward local condition when the model adds no protection.

A type can describe one valid request while two valid requests together break a system invariant. Locate the decision that must see both effects. Check retries, cancellation or competing writers where they can change that decision. Leave unresolved product policies open.
