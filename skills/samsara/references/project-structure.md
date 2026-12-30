# Place the same behavior in two different projects

Suppose a partner must reserve a room through HTTP. Confirmed rule for this example: active reservations for one room cannot overlap. Paths below illustrate responsibilities. Adapt them to the language and framework.

## Confirmed blank start

```text
src/
  http/reservations          parse a request and map the outcome
  reservations/create        decide whether the caller may reserve
  reservations/interval      express the overlap rule
  reservations/store         enforce a conflict-safe write
tests/
  unit/                      interval boundaries
  integration/               request, contention and readback
```

The HTTP adapter calls the reservation operation. The operation uses domain values and asks the store for a conditional write. The domain does not depend on HTTP. Small projects may keep these responsibilities in fewer files.

To demonstrate the first slice, start an isolated instance with an empty test store, send a valid request, read back the result, challenge it with a conflicting request and clean up only the instance and data created for this run. Choose exact launch commands once the stack is known. A second service or shared storage framework has no consumer yet.

## Existing layers and a second writer

```text
controllers/reservations -> services/reservations -> repositories/reservations -> bookings
jobs/import -----------------------------------------------------------------> bookings
```

Reuse the controller for response mapping. Preserve the importer's error format. A service check alone misses imports. If both paths can use one protected repository operation, route both through it and verify that no caller bypasses it. If the job writes independently, investigate enforcement at the shared store. Confirm its capabilities before relying on a constraint.

Race an import against the API for the same slot. Verify contention, one durable result and the documented response at each entry point. Retain the legal adjacent-slot control. Missing access to the job leaves its behavior unknown. A missing README cannot establish that a project is empty.
