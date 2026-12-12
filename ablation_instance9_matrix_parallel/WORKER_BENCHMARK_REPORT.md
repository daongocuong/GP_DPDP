# Parallel worker benchmark â€” preliminary, 2026-11-30

Fastest measured setting: **4 workers**, 61.94s for16 unique Train55 trees; 2.85x versus one worker. This is a provisional setting for a supervised ablation run, not evidence that this worker count is globally optimal. Full Training was not launched.

| Workers | Status | Wall s | Speedup | Efficiency | Rollouts/s | Peak tree MiB | Min free GiB | Retry |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | COMPLETED | 176.33 | 1.00 | 100.0% | 0.0907 | 197.1 | 2.56 | 0 |
| 2 | COMPLETED | 106.45 | 1.66 | 82.8% | 0.1503 | 316.2 | 2.10 | 0 |
| 4 | COMPLETED | 61.94 | 2.85 | 71.2% | 0.2583 | 536.6 | 2.10 | 0 |
| 8 | NOT_RUN | | | | | | | |
| 16 | NOT_RUN | | | | | | | |


## Locked workload and budget

BENCHMARK_LOCK.json was written before the first rollout:16 unique G0 tree hashes, selected by complexity quantiles (nodes,member), logical order fixed; nodes5â€“31, depth2â€“4,12 trees with protected division. A1 Train55, evaluator NEW exact r05 map, simulator seed0, same vehicle data, time slot600, original timeouts, full retention. This does not represent evolved depth8/bloated trees. All five namespaces were prepared with empty independent caches. No GP evolution, Validation or Test was run.

Actual attempts used: **48/80**. Atomic attempt-slot directory creation guards every invocation of the actual rollout function, including retries. The four-tree serial pilot is included in the serial16, not extra work. Retries and timeouts across completed levels: 0 and0. No historical fitness or E0 instrumentation timing was reused.

## Fairness and timing

All completed settings used the same ordered16 unique requests and cold run-local caches, with no within/cross-level fitness cache hits. For each logical request, J and the full independently scored distance/tardiness result match the serial reference. Source/runtime/data/evaluation identity is verified by the generic adapter and per-result provenance checks. Namespace protocol hashes differ by execution; evaluation fingerprints match.

Wall time is monotonic session elapsed including pool startup, evaluation, ordered result commit, cache/checkpoint writes and pool shutdown. It excludes namespace preparation, preflight verification and the gap between serial sessions. Serial was split4+12 across two coordinator processes to check resume; elapsed is the sum of the two sessions, so serial includes an extra pool startup. Other levels used one session. This can slightly inflate speedup. No sum of worker times is used as elapsed.

This harness reuses pinned ProcessPool/spawn, worker initializer, NEW evaluator, Job PID monitoring and monitoring-gap retry logic. It does not execute the GP trainer's whole generation loop or its progress callback; performance therefore measures fixed-tree evaluation plus benchmark checkpoint overhead, not complete Training. Only one workload/order/measurement per setting was used: OS cache, background OS activity and run order may affect the results.

## Resource limits and interpretation

RESOURCE_GATES.json records Windows Python process checks, WSL status, RAM/disk and attempt budget before increasing workers. Memory forecast was fixed after the four-tree pilot:1GiB reserve + worker_count Ã— pilot process-tree peak Ã—1.25. A failed early process check was a Windows venv redirector belonging to the gate itself; the corrected check excludes only its own PID/parent. No trainer was stopped or modified.

Skipped settings: 8 workers: RAM below locked conservative forecast: 1GiB reserve + workers * pilot peak * 1.25; 16 workers: RAM below locked conservative forecast: 1GiB reserve + workers * pilot peak * 1.25.

RAM is a sampled1s aggregate process-tree working set (RSS); shared pages may be counted multiple times and short spikes can be missed. Min free system RAM is recorded separately. CPU percentage uses Windows system times and sampled process times; tree CPU is normalized by logical CPU count and may undercount short-lived children. Logical IO transfer counters are **not physical disk bandwidth**; physical disk latency/queue depth was not measured. Retained file bytes are measured after completion, not peak transient disk usage.

Worker capacity idle seconds = workersÃ—session elapsed minus summed task wall time; it includes spawn, tail imbalance and commit/shutdown, not direct OS idle-state instrumentation. Job-monitor seconds are sums of timed API enumeration costs in worker metrics, not elapsed wall time. Resource-sampler overhead is separately recorded. See WORKER_BENCHMARK.csv and WORKER_RESOURCE_PROFILE.csv.

## Recommendation and remaining gates

Use **4 workers provisionally** for the next authorized, supervised ablation execution on this machine, with the same RAM/disk reserve checks. Reassess using deeper/larger evolved trees and the currently available RAM before a full run; this benchmark cannot establish performance at all tree complexities. Do not infer a skipped worker setting would be slower: it was not measured.

All completed fixed-tree comparisons PASS. Real benchmark resume was demonstrated at serial cursor4â†’16; this is separate from GP breeding RNG/generation-barrier resume. Parallel GP interruption, in-flight crash/orphan recovery and full Training determinism remain outside this benchmark. Historical runs and the locked serial/parallel driver sources were not edited. No full Training follows automatically.

Charts: WORKERS_WALL_TIME.svg, WORKERS_SPEEDUP.svg, WORKERS_THROUGHPUT.svg, WORKERS_RAM.svg.

Reproduce with the isolated NEW interpreter: benchmark_harness.py initialize (new namespace only); level --workers 1 --limit 4 then a new process level --workers 1 --limit 12; benchmark_resource_gate.py --workers N then level --workers N --limit 16 only when gate passes. Existing namespaces must never be reset to erase cache or checkpoint evidence. The fixed ROOT name intentionally refuses reinitialization. summarize_worker_benchmark.py regenerates tables/charts without simulation.

Exact executable commands and preparation notes: BENCHMARK_RUN_COMMANDS.md. Post-run Python process snapshot is empty; all benchmark run locks were released.
