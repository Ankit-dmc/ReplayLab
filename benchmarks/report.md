# ReplayLab · synthetic evaluation

Violating schedules / executed schedules. Each cell shows buggy then corrected.

| Scenario | Fixed | Random | DFS |
|---|---|---|---|
| conflict | 0/20 · 0/20 | 5/20 · 0/20 | 12/20 · 0/20 |
| last-item | 0/20 · 0/20 | 5/20 · 0/20 | 12/20 · 0/20 |
| lost-ack | 20/20 · 0/20 | 20/20 · 0/20 | 1/1 · 0/1 |
| lost-update | 0/20 · 0/20 | 5/20 · 0/20 | 12/20 · 0/20 |
| out-of-order | 20/20 · 0/20 | 20/20 · 0/20 | 4/4 · 0/4 |
| partial | 20/20 · 0/20 | 20/20 · 0/20 | 1/1 · 0/1 |

Canonical equality on 612/612 replays. Search took 824.1 ms in total with allocation tracing. Largest batch peak 328,642 bytes.

See [methods](../docs/benchmark-methodology.md) and [per-cell data](results.csv).
