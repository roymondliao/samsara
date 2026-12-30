# Carry the guarantee into the implementation

Express the rule in the project's terms. Who may do what, to which resource, for what purpose? What must stay private or unchanged, even on failure? Identify the decision source and the observation that would contradict it.

Learn the project's language, architecture, established controls and test conventions before proposing a mechanism. Respect the user's preferences wherever they satisfy the rule. Compare alternatives on the same legitimate action and failure. When a preferred approach leaves a gap, show the consequence and propose the smallest adequate change. Leave changes to policy with its owner.

For each exposed behavior, name the enforcing component and when it runs. Reuse adequate controls. If implementation is authorized, put missing controls into project code, configuration, permissions or another effective mechanism together with the behavior. If the required change lies outside the grant, keep that dependency visible and avoid opening the unprotected path.

Separate proposed design, implemented control and verified effect. A prompt guides decisions. Enforcement depends on what actually executes. Retain an existing safeguard until its replacement demonstrably covers the same obligations. Require evidence and owner authority before weakening protections.
