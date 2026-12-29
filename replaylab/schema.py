import hashlib
import json
import re
from copy import deepcopy
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
Doc = dict[str, Any]
OPS = {
    "reserve",
    "refund",
    "increment",
    "cancel",
    "ship",
    "publish",
    "charge",
    "deliver",
}
RULES = {
    "capacity",
    "unique_refund",
    "balance",
    "increments",
    "exclusive",
    "monotone",
    "settled",
    "progress",
}
PHASES = {
    "timeout": "commit",
    "unavailable": "commit",
    "lost_ack": "ack",
    "duplicate": "ack",
    "delay": "read",
    "cancel": "commit",
}


def canonical(x: Any) -> str:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(x: Any) -> str:
    return hashlib.sha256(canonical(x).encode()).hexdigest()


def require(ok: Any, msg: str):
    if not ok:
        raise ValueError(msg)


def exact(x, fields):
    require(
        isinstance(x, dict) and set(x) == set(fields.split()),
        f"expected fields: {fields}",
    )


def number(n, lo=0, hi=1000000):
    require(type(n) is int and lo <= n <= hi, f"expected integer {lo}..{hi}, got {n!r}")


def validate(s: Doc) -> Doc:
    exact(
        s,
        "version id description initial actors allowed faults bounds invariants expected"
        + (" seed" if "seed" in s else ""),
    )
    require(
        s["version"] == 1 and type(s["version"]) is int, "unsupported schema version"
    )
    require(
        re.fullmatch("[a-z0-9-]{1,60}", s["id"]) and isinstance(s["description"], str),
        "invalid id or description",
    )
    number(s.get("seed", 0), 0, 2**63 - 1)
    exact(s["initial"], "stock count version")
    for v in s["initial"].values():
        number(v)
    for k in ("actors", "allowed", "faults", "invariants"):
        require(isinstance(s[k], list), k + " must be an array")
    require(s["allowed"] and set(s["allowed"]) <= OPS, "unknown operation")
    require(s["invariants"] and set(s["invariants"]) <= RULES, "unknown invariant")
    require(
        s["expected"] == {"buggy": "violation", "fixed": "pass"},
        "expected buggy violation and fixed pass",
    )
    exact(s["bounds"], "events depth branches schedules seconds attempts")
    for k, v in s["bounds"].items():
        number(
            v,
            1,
            {"depth": 256, "events": 256, "seconds": 300, "attempts": 10}.get(
                k, 100000
            ),
        )
    ids: set[str] = set()
    actors: set[str] = set()
    require(1 <= len(s["actors"]) <= 16, "need 1..16 actors")
    for a in s["actors"]:
        exact(a, "id steps")
        require(
            re.fullmatch("[A-Za-z0-9_-]+", a["id"]) and a["id"] not in actors,
            "invalid or duplicate actor",
        )
        actors.add(a["id"])
        require(
            isinstance(a["steps"], list) and 1 <= len(a["steps"]) <= 32,
            "need 1..32 steps",
        )
        for op in a["steps"]:
            exact(op, "id tool value")
            require(
                re.fullmatch("[A-Za-z0-9_-]+", op["id"]) and op["id"] not in ids,
                "invalid or duplicate operation ID",
            )
            ids.add(op["id"])
            require(op["tool"] in s["allowed"], "tool outside allowlist")
            number(op["value"], 1)
    triggers = set()
    for f in s["faults"]:
        exact(f, "operation attempt kind")
        number(f["attempt"], 1, 10)
        require(
            f["operation"] in ids and f["kind"] in PHASES, "unknown fault or target"
        )
        key = (f["operation"], f["attempt"], PHASES[f["kind"]])
        require(key not in triggers, "ambiguous fault trigger")
        triggers.add(key)
    return s


def load(name: str) -> Doc:
    p = (
        ROOT / "scenarios" / f"{name}.json"
        if re.fullmatch("[a-z0-9-]+", name)
        else Path(name)
    )
    return validate(json.loads(p.read_text()))


def submit(s: Doc, actors: list[Doc]) -> Doc:
    """Accept recorded tool intents only. No callbacks or dynamic dispatch."""
    return validate(dict(deepcopy(s), actors=deepcopy(actors)))
