from .scheduler import VERSION, explore
from .schema import Doc, canonical, digest, require
from .services import initial


def replay(trace: Doc) -> Doc:
    require(
        trace.get("engine") == VERSION and trace.get("trace_version") == 1,
        "incompatible trace version",
    )
    s = trace["scenario"]
    require(digest(s) == trace["scenario_hash"], "divergence: scenario")
    require(digest(initial(s)) == trace["initial_hash"], "divergence: initial state")
    result = explore(s, trace["variant"], seed=trace["seed"], record=trace)
    require(result["runs"], "replay exceeded bounds")
    actual = result["runs"][0]
    require(
        len(actual["events"]) == len(trace["events"]),
        f"divergence event {len(actual['events']) + 1}: extra decision",
    )
    require(
        canonical(actual) == canonical(trace),
        "divergence: final state, status or signature",
    )
    return actual
