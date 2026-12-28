# Bound the search, preserve obligations

Use [defaults](../references/defaults.json) when planning. Select the named reasoning_tree profile, general by default. Merge fields in order from built-in to global, project and explicit task values. Inherit missing fields. Report an unknown key or profile, invalid shape or non-positive non-integer limit with its source. Do not silently replace it. Booleans are invalid.

Apply stricter host limits. Report requested and effective values with each field's source. Track time and tool calls separately. Count the goal as node one at depth zero. Check depth, total nodes, time and tool availability before expansion. Limit alternatives per choice only. Record all required conditions even if their expansion must wait. Put unexpanded obligations in the parent's gaps with the blocking limit and impact. Never count them as verified leaves.
