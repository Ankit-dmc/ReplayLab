import csv
import json
import platform
import time
import tracemalloc

from .replay import replay
from .scheduler import VERSION, explore
from .schema import ROOT, canonical, digest, load


def benchmark(out=ROOT / "benchmarks"):
    out.mkdir(exist_ok=True)
    suite = [load(p.stem) for p in sorted((ROOT / "scenarios").glob("*.json"))]
    seeds = list(range(20))
    manifest = dict(
        engine=VERSION,
        python=platform.python_version(),
        platform=platform.platform(),
        seeds=seeds,
        fixtures={s["id"]: digest(s) for s in suite},
        budget=20,
    )
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2))
    rows = []
    with (out / "per_run.jsonl").open("w") as log:
        for s in suite:
            for variant in ("buggy", "fixed"):
                for mode in ("fixed", "random", "systematic"):
                    tracemalloc.start()
                    start = time.perf_counter()
                    batches = (
                        [explore(s, variant, mode, 20)]
                        if mode == "systematic"
                        else [
                            explore(s, variant, mode, 1, i if mode == "random" else 0)
                            for i in seeds
                        ]
                    )
                    elapsed = (time.perf_counter() - start) * 1000
                    peak = tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
                    runs = [r for batch in batches for r in batch["runs"]]
                    violations = verified = active = recovered = decisions = 0
                    first = first_step = None
                    for i, r in enumerate(runs, 1):
                        fail = r["failure"]
                        if fail:
                            violations += 1
                            if first is None:
                                first = i
                                first_step = decisions + fail["event"]
                                (out / f"{s['id']}-{variant}-{mode}.json").write_text(
                                    canonical(r)
                                )
                        decisions += len(r["events"])
                        hit = bool(r["hits"]) and all(r["hits"])
                        active += int(hit)
                        recovered += int(
                            hit and not fail and r["status"] == "completed"
                        )
                        equal = canonical(replay(r)) == canonical(r)
                        verified += int(equal)
                        print(
                            canonical(
                                dict(
                                    scenario=s["id"],
                                    variant=variant,
                                    mode=mode,
                                    index=i,
                                    seed=r["seed"],
                                    decisions=[e["choice"] for e in r["events"]],
                                    status=r["status"],
                                    hits=r["hits"],
                                    failure=fail,
                                    equal=equal,
                                    hash=digest(r),
                                )
                            ),
                            file=log,
                        )
                    rows.append(
                        dict(
                            scenario=s["id"],
                            variant=variant,
                            mode=mode,
                            schedules=len(runs),
                            states=len({k for r in runs for k in r["states"]}),
                            violations=violations,
                            first=first,
                            first_decision=first_step,
                            ms=round(elapsed, 3),
                            peak_bytes=peak,
                            equal=verified,
                            truncated=sum(r["status"] == "truncated" for r in runs),
                            deadlocked=sum(r["status"] == "deadlocked" for r in runs),
                            cuts=",".join(
                                sorted({c for x in batches for c in x["cuts"]})
                            ),
                            activated=active,
                            recovered=recovered,
                        )
                    )
    with (out / "results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    report = [
        "# ReplayLab · synthetic evaluation",
        "",
        "Violating schedules / executed schedules. Each cell shows buggy then corrected.",
        "",
        "| Scenario | Fixed | Random | DFS |",
        "|---|---|---|---|",
    ]
    for s in suite:
        cells = [
            " · ".join(
                f"{r['violations']}/{r['schedules']}"
                for r in rows
                if r["scenario"] == s["id"] and r["mode"] == m
            )
            for m in ("fixed", "random", "systematic")
        ]
        report.append("| " + s["id"] + " | " + " | ".join(cells) + " |")
    report.extend(
        [
            "",
            f"Canonical equality on {sum(r['equal'] for r in rows)}/{sum(r['schedules'] for r in rows)} replays. Search took {sum(r['ms'] for r in rows):.1f} ms in total with allocation tracing. Largest batch peak {max(r['peak_bytes'] for r in rows):,} bytes.",
            "",
            "See [methods](../docs/benchmark-methodology.md) and [per-cell data](results.csv).",
        ]
    )
    (out / "report.md").write_text("\n".join(report) + "\n")
    return rows
