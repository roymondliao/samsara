# Project Conversation Guidelines

These are **mandatory execution constraints**, not suggestions. Do NOT invent workarounds that bypass these rules.

## Dogfooding in this repository

When developing Samsara, use the capability under development on a real task in this repository whenever it fits. Keep this convention and Samsara-specific examples out of the distributed `skills/` tree.

1. Name the task and the expected outcome before trying the capability. For example, ask which copy of Samsara contains a new playbook, then check the answer against the actual files.
2. Identify the copy exercised (installed skill, commit, or working tree). An older installed skill can help develop a new feature, but it cannot demonstrate behavior it does not contain.
3. Check the outcome against independent evidence and a counterexample where applicable. Report what remains unverified. If the repository cannot exercise the behavior, use a representative fixture and state its limits.

## Writing Samsara instructions

Keep the goal, constraints and observable outcome clear. Add a procedural step only when it protects a specific decision or prevents a concrete failure. Before removing one, check the affected task and a counterexample. Keep examples separate from defaults.

## Python

1. **MUST** use `uv` to manage dependencies and `pyproject.toml` for dependency declarations. NEVER use `pip install` directly.
2. **MUST** activate the virtual environment before any Python command: `source .venv/bin/activate`
3. **MUST** use `pytest` to run tests. NEVER use `python -m pytest`, `$(which python3) -m pytest`, or any other raw Python invocation.
   ```
   $uv run pytest <test_file_or_directory>
   ```
4. **MUST** run `pre-commit` for code formatting and linting before committing. The `ty` hook checks the whole Python project.

## Infrastructure

5. **MUST** use `terraform` for infrastructure as code and follow below commands to check syntax:
   - `terraform fmt -check -recursive`
   - `terraform validate`
   - `terraform plan --var-file="<var_file>" -out="tfplan.binary"`
   - `terraform apply "tfplan.binary"`

## When a command fails or produces unexpected output

1. First check if this file already prescribes how to run it.
2. Fix the environment to match these rules (e.g., activate venv, install missing deps with `uv`).
3. NEVER invent alternative invocations to bypass the prescribed tool.
