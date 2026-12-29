# ReplayLab | Technical brief
Ankit Rawat · Independent prototype

**Can two successful tool calls leave an impossible state?** A single shopping workflow reserves the last item correctly. Two workflows can both read the same available unit and issue separate reservations. The visible stock ends at zero. Only a check that counts reservations alongside available units catches this particular failure.

## What the engine controls

ReplayLab runs scripted actors against small stateful services. It can pause each operation before a read, commit or acknowledgement. A virtual queue selects the next actor. A fault can prevent mutation or hide a successful commit from the caller. An independent evaluator checks the authoritative business state.

In the inventory fixture the fixed order completed cleanly. Bounded depth-first exploration exposed overselling in 12 of 20 orderings. Rechecking capacity at commit eliminated the violation in all 20. The stored trace shows the first bad event and both state hashes. It can be checked again without a model call.

## Where an adapter could fit

A stateful API simulator such as those described by Rystic or Hue could supply a resettable synthetic environment. An adapter would translate a captured interaction into allowlisted operations with stable business IDs, expose controllable yield points, and return snapshots for invariant checks. A black-box HTTP API allows control over request ordering and retries. Exploring races inside a transaction requires explicit hooks or a separate service model.

## Evidence and scope

In six authored fixtures, fixed ordering detected three bugs. Seeded sampling and bounded exploration each found six. All 612 executions replayed identically. No corrected fixture failed under these bounds. The tiny examples do not estimate real deployment failure rates. They exercise operation semantics and exclude model reasoning. No integration or affiliation is implied.

A useful next experiment would compare one captured retry workflow against a simulator with a reset hook, then check whether both implementations agree on ledger state after a lost acknowledgement.
