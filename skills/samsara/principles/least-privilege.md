# Limit authority to the next necessary action

For an action, identify the principal, resource, operation, purpose, destination and duration. Check what the current grant allows and what the execution environment actually exposes. Use the narrowest capability that completes the task. Prefer read-only inspection and synthetic inputs when sufficient.

A grant to inspect does not authorize sending a sample, running a package, changing permissions or publishing a finding. A parent grant is an upper bound for workers. A different worker, tool, recipient or fallback needs its own check. A prompt cannot isolate a credential from a process that inherits it.

In software, bind authorization to the verified caller, resource and action at each protected operation. Consider tenant, ownership and current permissions. Without an applicable grant, withhold the protected effect. Keep legitimate operations working and verify both paths.
