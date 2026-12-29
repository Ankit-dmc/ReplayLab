import heapq
import random
import time
from copy import deepcopy
from dataclasses import dataclass, field

from .faults import trigger
from .invariants import MESSAGES, check
from .schema import Doc, digest, require, validate
from .services import commit, initial

VERSION = "1.0"


@dataclass
class Actor:
    name: str
    step: int = 0
    phase: str = "read"
    attempt: int = 1
    local: Doc = field(default_factory=dict)


@dataclass
class World:
    data: Doc
    actors: list[Actor]
    queue: list[tuple[int, int]]
    hits: list[int]
    clock: int = 0
    failure: Doc | None = None

    def key(self, depth):
        return digest(
            [
                self.data,
                [vars(a) for a in self.actors],
                sorted(self.queue),
                self.hits,
                self.clock,
                self.failure,
                depth,
            ]
        )

    def choices(self):
        return sorted(i for due, i in self.queue if due == self.queue[0][0])

    def status(self):
        if self.queue:
            return "active"
        return (
            "deadlocked"
            if any(a.phase not in ("done", "stopped") for a in self.actors)
            else "completed"
        )


def advance(s, w, i, n, fixed, recorded=None):
    due = w.queue[0][0]
    w.queue.remove((due, i))
    heapq.heapify(w.queue)
    w.clock = due
    a = w.actors[i]
    steps = s["actors"][i]["steps"]
    op = steps[a.step]
    key = op["id"]
    phase = a.phase
    attempt = a.attempt
    fault = trigger(s["faults"], w.hits, key, attempt, phase)
    if recorded is not None:
        require(recorded.get("fault") == fault, f"divergence event {n}: illegal fault")
        fault = recorded["fault"]
    before = deepcopy(w.data)
    outcome = phase
    delay = 0
    if fault == "delay":
        delay = 5
        outcome = "deferred"
    elif fault == "cancel":
        a.phase = "stopped"
        outcome = "cancelled"
    elif fault in ("timeout", "unavailable", "lost_ack", "duplicate"):
        if attempt < s["bounds"]["attempts"] and (
            fixed or fault in ("lost_ack", "duplicate")
        ):
            a.attempt += 1
            a.phase = "read"
            a.local = {}
            delay = 1
            outcome = "retry" if fault != "duplicate" else "redelivery"
        else:
            a.phase = "stopped"
            outcome = "exhausted" if attempt >= s["bounds"]["attempts"] else "abandoned"
    elif phase == "read":
        a.local = deepcopy(w.data)
        a.phase = "commit"
    elif phase == "commit":
        outcome = commit(w.data, op, a.local, fixed)
        a.phase = "ack"
    else:
        a.step += 1
        a.attempt = 1
        a.local = {}
        a.phase = "done" if a.step == len(steps) else "read"
    if a.phase not in ("done", "stopped"):
        heapq.heappush(w.queue, (due + delay, i))
    checks = check(s, w.data, w.actors, w.status() == "completed")
    for k, ok in checks.items():
        if not ok and w.failure is None:
            w.failure = dict(event=n, rule=k, message=MESSAGES[k])
    return dict(
        event=n,
        actor=a.name,
        choice=i,
        operation=key,
        attempt=f"{key}/{attempt}",
        time=due,
        phase=phase,
        fault=fault,
        outcome=outcome,
        before=digest(before),
        after=digest(w.data),
        diff={k: [before[k], deepcopy(v)] for k, v in w.data.items() if before[k] != v},
        checks=checks,
    )


def explore(
    s: Doc,
    variant="fixed",
    mode="systematic",
    limit=None,
    seed=None,
    dedup=False,
    record=None,
) -> Doc:
    validate(s)
    require(
        variant in ("buggy", "fixed") and mode in ("fixed", "random", "systematic"),
        "invalid variant or scheduler",
    )
    b = s["bounds"]
    cap = b["schedules"] if limit is None else min(limit, b["schedules"])
    require(cap > 0, "positive schedule limit required")
    seed = s.get("seed", 0) if seed is None else seed
    start = World(
        initial(s),
        [Actor(a["id"]) for a in s["actors"]],
        [(0, i) for i in range(len(s["actors"]))],
        [0] * len(s["faults"]),
    )
    deadline = time.monotonic() + b["seconds"]
    runs: list[Doc] = []
    seen: set[str] = set()
    cuts: set[str] = set()
    branches = pruned = 0
    rng = random.Random(seed)

    def walk(w, path, keys):
        nonlocal branches, pruned
        depth = len(path)
        h = w.key(depth)
        if record is not None:
            require(
                depth < len(record["states"]) and h == record["states"][depth],
                f"divergence event {depth}: world",
            )
        if dedup and mode == "systematic" and h in seen:
            pruned += 1
            return
        seen.add(h)
        keys = keys + [h]
        status = w.status()
        if status == "active":
            for reason in ("events", "depth"):
                if depth >= b[reason]:
                    cuts.add(reason)
                    status = "truncated"
        if status != "active":
            runs.append(
                dict(
                    trace_version=1,
                    engine=VERSION,
                    scenario=s,
                    scenario_hash=digest(s),
                    initial_hash=digest(start.data),
                    seed=seed,
                    variant=variant,
                    events=path,
                    states=keys,
                    final=w.data,
                    hits=w.hits,
                    status=status,
                    failure=w.failure,
                )
            )
            return
        choices = w.choices()
        if record is not None:
            require(
                depth < len(record["events"]),
                f"divergence event {depth + 1}: missing decision",
            )
            i = record["events"][depth]["choice"]
            require(i in choices, f"divergence event {depth + 1}: illegal actor")
            choices = [i]
        elif mode == "random":
            choices = [rng.choice(choices)]
        elif mode == "fixed":
            choices = choices[:1]
        for i in choices:
            if len(runs) >= cap:
                cuts.add("schedules")
                return
            if branches >= b["branches"]:
                cuts.add("branches")
                return
            if time.monotonic() >= deadline:
                cuts.add("seconds")
                return
            branches += 1
            child = deepcopy(w)
            e = advance(
                s,
                child,
                i,
                depth + 1,
                variant == "fixed",
                record["events"][depth] if record is not None else None,
            )
            if record is not None:
                require(
                    e == record["events"][depth],
                    f"divergence event {depth + 1}: transition or fault",
                )
            walk(child, path + [e], keys)

    for _ in range(cap if mode == "random" and record is None else 1):
        walk(start, [], [])
        if cuts.intersection({"seconds", "branches"}):
            break
    return dict(
        runs=runs,
        distinct=len(seen),
        branches=branches,
        pruned=pruned,
        cuts=sorted(cuts),
        violations=sum(bool(r["failure"]) for r in runs),
    )
