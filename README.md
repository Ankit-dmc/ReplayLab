# ReplayLab

**Deterministic concurrency testing for agent tool calls** · Ankit Rawat

Two shoppers each read one available unit. Each reserves it. The inventory display still says zero, but the service has issued two reservations. Checking only for negative stock misses the bug.

ReplayLab explores the order of reads, commits and acknowledgements in small synthetic services. It checks business state after every transition and saves the schedule behind a failure. A corrected implementation can then face the same bounded search. The engine runs offline on a CPU, without credentials or a model.

## Reproduce in a minute

From this directory with Python 3.12, run the offline smoke suite.

```sh
python3.12 -m unittest discover -s tests
```

Run these commands individually. The second deliberately exits 1.

```sh
python3.12 -m replaylab run last-item --mode fixed --variant buggy
python3.12 -m replaylab explore last-item --strategy systematic --variant buggy --max-schedules 20
python3.12 -m replaylab replay runs/last-item-buggy-systematic-5.json
python3.12 -m replaylab explore last-item --strategy systematic --variant fixed
```

The baseline gives A the first turn at each tie. A finishes before B reads. DFS finds its first violation on schedule 5. A reads, B reads, A commits and acknowledges, then B commits using its stale snapshot. Event 5 breaks capacity. Rechecking stock inside commit rejects B and leaves a single reservation.

| Last item | Schedules | Violations | Distinct states |
|---|---:|---:|---:|
| Fixed order, buggy | 1 | 0 | 7 |
| DFS, buggy | 20 | 12 | 36 |
| DFS, corrected | 20 | 0 | 28 |

## Inspect an execution

Open [the standalone inspector](dashboard/offline.html) for engine recordings of all six scenarios. For live runs and replay verification use the following command and visit [the local server](http://127.0.0.1:8765).

```sh
python3.12 -m replaylab serve
```

The lanes describe the buggy path. The lower cards compare event positions with the corrected path. Retries can change path length. The local HTTP API accepts GET /api/catalog, GET /api/run?scenario=last-item&mode=systematic&limit=20&seed=17 and POST /api/replay with a JSON trace from a bundled fixture. Only use the development server locally.

## Other commands

```sh
python3.12 -m replaylab validate scenarios/lost-ack.json
python3.12 -m replaylab explore conflict --strategy random --seed 4 --max-schedules 10 --variant buggy --json
python3.12 -m replaylab replay benchmarks/lost-ack-buggy-systematic.json
python3.12 -m replaylab benchmark
python3.12 -m replaylab.export
```

Use a fixture ID or a JSON path. The default service variant is corrected. The scheduler and variant are independent. Run defaults to one path and explore to the fixture limit. A fixed scheduler picks one path. Random uses one seeded stream per invocation. Use --out DIR for a fresh archive. Repeating the same command replaces matching numbered files. Exit codes are 0 for success including a matching replay, 1 for a violation, 2 for invalid input or divergence and 3 for incomplete coverage or a missed fault without a violation. Benchmark regenerates the stored results. Export refreshes the HTML recording.

## Measured evidence

| Scheduler | Buggy fixtures detected | Corrected fixtures flagged | Executions | Sum of within-cell distinct states |
|---|---:|---:|---:|---:|
| Fixed | 3/6 | 0/6 | 240 | 87 |
| Random, seeds 0–19 | 6/6 | 0/6 | 240 | 207 |
| Bounded DFS | 6/6 | 0/6 | 132 | 243 |

All 612 traces replayed identically. The repeated fixed order adds no coverage. DFS stops when its tree is exhausted. These small, intentionally constructed examples cannot establish production reliability.

[Results](benchmarks/report.md) · [CSV](benchmarks/results.csv) · [Methods](docs/benchmark-methodology.md) · [Technical brief](docs/brief.md) · [Prior art](docs/prior-art.md)

## Architecture

```mermaid
flowchart TD
 A[JSON fixture or recorded intents] --> B[Validate schema and tool allowlist]
 B --> C[Virtual event queue]
 C --> D[Choose a ready actor]
 D --> E[Resolve configured fault]
 E --> F[Transition service and actor state]
 F --> G[Check invariants and record event]
 G --> C
 G --> H[Trace and first failure]
 H --> I[Replay verifier]
 H --> J[CLI and inspector]
```

The scheduler deep-copies the world at each branch. Only actors at the earliest due time may run. Ties follow actor array order, a seeded choice or every legal choice in depth-first order. A normal phase consumes zero virtual ticks. The event number resolves ordering within a tick. Wall time only limits search. Terminal checks run after the last actor finishes or stops.

[Faults and schema](docs/fault-model.md) · [Limitations](docs/limitations.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)

To try a recorded workflow, run `python3.12 -m replaylab.example`. The adapter in [example.py](replaylab/example.py) submits a synthetic refund with the fixture's fault target A1. The reference ledger records one debit of 900 minor units even though two attempts occur.
