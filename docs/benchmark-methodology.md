# Reading the benchmark

The manifest records the pre-search SHA-256 digest of each canonical version 1 fixture, Python version, platform, seeds and budget. Both variants use the same initial state, fault rules and checks. The only treatment is implementation behavior. Fixed repeats one order 20 times to expose its lack of variability. Random takes one independent first draw per seed from 0 through 19. Systematic runs a single DFS with at most 20 leaves. Thus budgets match in maximum schedules, not in CPU work. DFS shares prefixes and stops early on small trees. No pruning was used.

The three two-actor race fixtures fail for seeds 4, 6, 7, 8 and 10. The other three buggy fixtures fail for all seeds. All corrected paths passed. This suite deliberately reuses a race structure, so the observations are correlated. A hit means any violated invariant in the fixture. The first column named first is a one-based schedule index. first_decision counts preceding complete path lengths plus the first bad event. Empty means no violation. per_run.jsonl records seeds, decisions, failures, hits and canonical trace digests. The first failing trace per cell is saved separately.

The independent inventory oracle chooses three of six positions for A. Of 20 strings, four start AA and four start BB. In the other 12 both actors read before the first write. The tests compare each legal string and outcome.

Distinct states include the root. Keys include service data, all actor snapshots and program counters, pending events, hit counters, clock, first failure and depth within one fixed configuration. Optional DFS deduplication merges only equal keys under the same configuration. This preserves modeled reachable outcomes with sufficient budget but discards path multiplicity. Tests compare reachable final states and failure signatures with pruning off and on.

perf_counter measures batch search in milliseconds with tracemalloc enabled. Peak is traced Python allocation bytes per batch, excluding earlier allocations, process RSS, replay and writing results. The recorded total was 824.1 ms and maximum peak 328,642 bytes. Latencies vary by host. Virtual ticks carry no latency interpretation.

All 252 applicable runs fired every configured rule. Recovery requires activation, completion and no violation. Corrected runs recovered 126/126 and buggy runs 0/126. There were zero deadlocks, truncated paths or global cuts. Canonical replay equality includes intermediate world hashes, faults and the final signature. The six hand-built fixtures are independent of any published benchmark.
