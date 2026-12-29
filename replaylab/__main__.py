import argparse
import json
import sys
from pathlib import Path

from .benchmark import benchmark
from .replay import replay
from .scheduler import explore
from .schema import ROOT, canonical, load


def main():
    parser = argparse.ArgumentParser(prog="replaylab")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("validate", "run", "explore"):
        p = sub.add_parser(name)
        p.add_argument("scenario")
        if name != "validate":
            p.add_argument("--variant", choices=["fixed", "buggy"], default="fixed")
            p.add_argument(
                "--mode",
                "--strategy",
                choices=["fixed", "random", "systematic"],
                default="fixed" if name == "run" else "systematic",
            )
            p.add_argument("--seed", type=int)
            p.add_argument(
                "--max-schedules", type=int, default=1 if name == "run" else None
            )
            p.add_argument("--out", type=Path, default=Path("runs"))
            p.add_argument("--json", action="store_true")
    sub.add_parser("replay").add_argument("trace", type=Path)
    sub.add_parser("benchmark")
    sub.add_parser("serve").add_argument("--port", type=int, default=8765)
    a = parser.parse_args()
    if a.cmd == "serve":
        from .api import serve

        serve(a.port)
    elif a.cmd == "benchmark":
        benchmark()
        print((ROOT / "benchmarks/report.md").read_text())
    elif a.cmd == "replay":
        t = replay(json.loads(a.trace.read_text()))
        print("Identical canonical trace •", t["status"], t["failure"] or "pass")
    elif a.cmd == "validate":
        print("Valid:", load(a.scenario)["id"])
    else:
        s = load(a.scenario)
        x = explore(s, a.variant, a.mode, a.max_schedules, a.seed)
        a.out.mkdir(parents=True, exist_ok=True)
        first = None
        missed = 0
        for i, t in enumerate(x["runs"], 1):
            path = a.out / f"{s['id']}-{a.variant}-{a.mode}-{i}.json"
            path.write_text(canonical(t))
            if not all(t["hits"]) or t["status"] != "completed":
                missed += 1
            if t["failure"] and first is None:
                first = (path, t)
        if a.json:
            print(canonical(x))
        else:
            print(
                f"{len(x['runs'])} schedules • {x['distinct']} states • {x['violations']} violations • {missed} incomplete or missed fault • cuts {x['cuts']}"
            )
            if first:
                path, t = first
                for e in t["events"][: t["failure"]["event"]]:
                    print(
                        f"#{e['event']} t={e['time']} {e['attempt']} {e['phase']} → {e['outcome']}",
                        e["fault"] or "",
                    )
                print(t["failure"]["message"])
                print("python -m replaylab replay", path)
        return 1 if first else 3 if x["cuts"] or missed else 0
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        IndexError,
    ) as exc:
        print("Invalid input or artifact:", exc, file=sys.stderr)
        sys.exit(2)
