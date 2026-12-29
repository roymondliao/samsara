# Choose the smallest outcome someone can use

Name the consumer and the entry point they actually use. Complete this sentence before splitting by component.

> Given ___, when ___ uses ___, they can observe ___, and ___ still holds.

A slice ends at an independently demonstrable behavior. Include every boundary needed to see its effect. An API may be the whole surface for a partner. If the promise is a browser interaction, a successful API request alone leaves that promise open. A pure function may need just a call and a return value.

- **Split** when two outcomes can be demonstrated separately. Keep any joint release condition visible.
- **Join** work that only proves an internal step. A schema, a handler and a view may all serve one slice. A technical prerequisite can land separately when it has a named consumer, a check and a safe intermediate state.
- **Protect** the conditions that must hold from first use. Include competing writers, rejected operations and recovery when they can invalidate the result. Never defer a required safeguard to a later slice.
- **Trim** a proposed unit if removing it changes no required outcome, safety property or ability to verify.

A work unit is a change small enough for one decisive check. Several may support a slice. Keep the project's module layout and test conventions. A slice implies no new directory, ticket or PR.
