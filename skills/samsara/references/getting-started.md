# Help the user take the first step

Use only the conversation and relevant skill instructions to offer help. Leave project files, setup, memory, the RSI inbox and pending work untouched.

## When the user invokes Samsara without a task

Ask one short question about the outcome. If the conversation suggests a next step, offer that choice in the user's words and wait. A previous plan is not permission to continue.

With no context, offer a few starting points and accept free text. Adapt this example to the user's language.

> What would you like to do today?
>
> - Start a new project
> - Understand a project or pick up existing work
> - Discuss requirements or design
> - Build a feature or fix a bug
> - Review a change or check that it works
> - Improve how we work together
>
> A rough idea is enough.

If the reply only names a category, ask for the missing goal or target. Once the user gives a task, use the [main entry](../SKILL.md) within the requested scope. Skip the menu.

## When the user asks how to use Samsara

Answer the specific question and offer one prompt they can send. Preserve their constraints. Stop before carrying out the example.

For “How do I ask Samsara to check a fix?”, suggest naming the bug and the expected behavior. Offer a prompt like this one.

> Check the retry fix. Verify that a repeated request creates only one booking and a separate request can still succeed. Report any gaps. No edits.

“Please check the retry fix” already asks for work. Route it directly to verification.
