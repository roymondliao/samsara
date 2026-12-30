# Review a change in executable trust

Apply to packages, build actions, plugins, skills, MCP servers and other tools when their origin, code, privileges or data access changes.

1. Identify the needed capability and current approved alternative. Inspect the actual manifest, resolved dependency changes, source, maintainer or publisher and integrity evidence supported by the project. Record versions and the scope of any advisory data.
2. Check what can execute during installation, build and use. Identify inherited credentials, filesystem and network access, remote destinations, and changes to transitive dependencies. Review instructions a new skill introduces as well as scripts.
3. Prefer the existing dependency manager, lock and review process. Use approved audits with safe inputs. Check what metadata an external service would receive before submitting anything. A review request does not authorize installation or execution.
4. For authorized changes, constrain privileges, preserve a recovery path and verify the resolved version and required behavior in isolation. Recheck affected controls after replacement. A clean advisory report covers only its sources, date and resolved scope.

If origin, install effects or access cannot be established, say which action remains blocked and which evidence would resolve it. Continue independent work with available trusted tools.
