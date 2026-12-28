# Make behavior visible in the code

When writing or reviewing code, read the changed path with explanatory comments hidden. Can a new reader tell what triggers it, which state changes first, and what the caller observes on success and failure?

## If the answer depends on a comment

- Use the project's domain terms, formatter and nearby conventions. Name values by what they measure. Distinguish a peak from a final value and bytes from megabytes.
- Put the condition next to the effect it controls. Make early exits, ownership and cleanup visible. Keep mutable state close to its writers. Remove indirection that only makes the reader chase a value.
- Preserve the contract. Walk one normal input and one boundary or failure through the changed path, then verify the observable results. Keep unrelated style changes out of the diff.

For a boundary condition, use a name that reveals the unit and a comparison that makes the equality case explicit. Test the boundary and the nearest value outside it.

## What comments can contribute

Keep a reason the code cannot reveal, such as a provider limit, compatibility decision or historical tradeoff. Preserve required notices, API documentation and tool directives. If a comment carries an enforceable invariant, prefer an in-scope type, guard or regression test. Deleting the explanation alone leaves the original problem.

In a read-only review, point to the ambiguous branch, give an input that exposes the ambiguity and explain the consequence. Distinguish a possible misreading from an observed defect. Leave edits to an authorized change.
