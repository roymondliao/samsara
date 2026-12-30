# Two ways to choose the verification boundary

These examples assume confirmed rules. Replace the rules and entry points with the project's own.

## A partner reserves a room

The partner needs a durable reservation. The contract promises a stable ID, half-open intervals and no overlapping active reservations for the same room, even under contention.

**First demonstration.** Start with a free room. Submit 10:00–11:00 through the public API. Expect 201 and an ID. Read it back independently and check room, time and caller. Cancellation is a second outcome if the partner can accept creation separately.

| Work unit | Check that could reject the change |
|---|---|
| Apply the interval rule | 10:30–11:30 overlaps. 11:00–12:00 is legal. Rejecting everything fails the control. |
| Protect the write | From an empty state, force two valid writes to contend for the same slot. Observe the overlap, both outcomes and exactly one durable reservation. Sequential calls leave concurrency unknown. |
| Expose the result | Replay the demonstration. A conflicting call must return 409 and leave the original record intact. A 409 with a second record fails. |

The first two units alone cannot show that the partner gets a usable ID. If the customer instead books through a web form, include submission, feedback and a fresh view after reload.

## A library consumer checks overlap

For a library promising only interval classification, the consumer calls the exported function. Demonstrate that touching intervals return false and a shared minute returns true. The first slice can be one tested function. Adding storage, an HTTP endpoint or a user interface would expand the promise.
