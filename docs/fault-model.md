# Writing a fixture

Start with a copy of scenarios/last-item.json. Version 1 is closed to unknown fields. The executable schema is replaylab/schema.py. Supply an ID, description, initial integer stock, count and version, an allowlist, actors with unique IDs and nonempty ordered steps, faults, invariants, bounds and expected outcomes for the two variants. Seed is optional. Each step has a globally unique id, tool and positive integer value. The ID is the logical idempotency key. Attempt A1/2 is a second request for operation A1. Each reservation is one unit. Increment uses value as a delta, publish as a version and monetary operations as minor units. Other tools use 1.

Each fault selects one operation and attempt. Its phase is determined by kind. A trigger fires at most once. A zero hit count means untested recovery.

| Kind | Phase | Effect |
|---|---|---|
| delay | read | Requeue at t + 5 so another message can overtake it |
| timeout, unavailable | commit | No mutation. Corrected actor retries at t + 1 |
| cancel | commit | Stop without mutation |
| lost_ack | ack | Keep the commit. Retry at t + 1 |
| duplicate | ack | Redeliver the same operation at t + 1 |

Attempts include the first request. Exhaustion stops the workflow. In the reference service, successful mutations store the key and subsequent deliveries return cached status. Read captures a snapshot. Validation and mutation form one commit phase. The deliberately buggy branch accepts stale snapshots and omits deduplication. All code paths operate on local data only.

| Fixture | Check | Correction |
|---|---|---|
| last-item | Nonnegative stock plus reservation conservation | Recheck live capacity |
| lost-ack | At most one negative ledger entry per operation and sum equals net | Reuse key |
| lost-update | Counter equals initial count plus accepted deltas | Atomic increment |
| conflict | At most one distinct terminal status | Check live order state |
| out-of-order | Version never below observed high-water mark | Ignore stale versions |
| partial | A positive charge agrees with delivery at completion | Retry delivery |

Progress requires every actor to finish with a response, including an explicit rejection. Progress and settlement apply only at completion. All other rules apply after every phase. Settlement assumes a single positive charge and one delivery without refunds. The high-water mark and delta total are audit fields maintained by the synthetic service. The evaluator reads these independently of actor responses.

Bounds limit events and depth per path, branches (expanded edges), schedules and real seconds per search, and attempts per operation. Event or depth cuts emit a truncated trace. Global cuts stop new work and appear in cuts even when no path completed. An unfinished actor without queued work is classified as deadlocked.
