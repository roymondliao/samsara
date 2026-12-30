# Give a worker enough context to act

Write the brief so a fresh reader can finish without the parent conversation. Use the project's vocabulary. Include only what changes the work.

- State the outcome and point to the relevant version, files or inputs.
- Specify what may change, what must stay true and where to stop. Identify shared resources and who owns them.
- Describe the observable result, a failure to guard against and what evidence to return. Ask for unresolved gaps.

Example for a read-only review:

> Review the cancellation change in the supplied diff against the booking contract. Inspect the handler and tests without editing or contacting the service. Check whether a second cancellation can issue a second refund. Return the relevant paths, evidence and anything the diff cannot establish.

As the worker, stay within the brief and the harness's permissions. Report a missing prerequisite instead of widening scope. Distinguish checks you ran from checks you recommend. Return the result and evidence, leaving integration to the main agent.
