# I41/I57 F4_BLOCKING cross-instance rollout report

## Scope and frozen configuration

This is a replay of saved GP trees only; no GP evolution or training resume was run.
Train75, GP seed 42, simulator seed 0, F4_BLOCKING release binaries, and the manifest-pinned tree pairs were used.
Per-rollout wall timeout: 7200 s.
The build has F4_EXACT_DISTINCT, F4_GAP_CHECK, F4_OCCUPANCY and F4_BLOCKING enabled; F4_SEGMENT_REPAIR, F4_INCREMENTAL, PROFILE and CAPTURE are disabled.
Base commit: `ab10cebcbdbffd18003408173f8f51dc36bb5dd9`. Native hashes: `f4batch=1ce4c957b9f926cd0f82cfab3d0a5c579240416e4d659b8e5ac4c56df4466bbe`, `fast_forecast=5f4ad75989a1d4c1f8ac7d9141f347af78770dbab7fdb605180acb1b5ee67212`.
The scheduler allowed at most 12 concurrent rollout workers; it had 8 cases total. Each rollout itself ran single-worker.
The training ledger/checkpoint was not opened and Test25 was not read.

## Completion and integrity

- Scheduler: 8/8 PASS; 0 timeout; 0 incomplete; 0 still running at end.
- Result integrity: **PASS**, 8/8 result files passed manifest, build, metric and audit checks.
- Every completed result has independent audit PASS and exact reported/recalculated J equality: **PASS**.

## Runtime and resource summary

- Scheduler wall time including cooldowns: 4542.20 s (01:15:42); recorded cooldowns: 2 x 180 s, total 360.00 s.
- Rollout runtime including any pause: min/median/mean/P95/max = 40.46/537.63/1761.43/4539.64/4539.64 s.
- Active runtime after subtracting only the logged pauses for affected workers: min/median/mean/P95/max = 40.46/537.63/1626.43/4179.64/4179.64 s.
- Sum of process CPU: 3.591 CPU-hours; largest sampled single-worker working set: 151.66 MiB.
- Aggregate candidates: 200,860,566; weighted accelerated share 64.26%; general forecast share 35.74%.
- Aggregate candidate rate divided by scheduler wall time (includes overlap and cooldown): 44221.02 candidates/s. Sum-of-rollout active throughput: 15437.26 candidates/s.
- Per-rollout native timers are reported as captured. The process suspension can overlap a native call, so native time is not cooldown-adjusted.

## Per-instance summary

| Instance | n | Runtime median (s) | Active mean (s) | Active P95 (s) | Active max (s) | Weighted accelerated | CPU hours | Max RAM MiB |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| I41 | 3 | 97.40 | 88.71 | 128.28 | 128.28 | 98.52% | 0.074 | 108.19 |
| I57 | 5 | 3986.69 | 2549.05 | 4179.64 | 4179.64 | 42.50% | 3.517 | 151.66 |

## Per-rollout results

| Case | Status | Runtime incl. pause (s) | Pause (s) | Active runtime (s) | CPU (s) | Native (s) | Batches | Candidates | Accelerated | Candidate/s | Peak RAM MiB | Audit |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| I57_P17 | PASS | 4539.64 | 360.00 | 4179.64 | 4152.17 | 4473.41 | 3031 | 20,072,771 | 0.00% | 4802.51 | 146.79 | PASS |
| I57_P54 | PASS | 4223.68 | 360.00 | 3863.68 | 3838.55 | 4156.54 | 3031 | 19,132,489 | 0.00% | 4951.88 | 140.93 | PASS |
| I57_P86 | PASS | 3986.69 | 360.00 | 3626.69 | 3603.75 | 3922.91 | 3031 | 27,920,779 | 14.97% | 7698.69 | 139.33 | PASS |
| I57_P87 | PASS | 751.65 | 0.00 | 751.65 | 746.61 | 686.64 | 3031 | 7,866,664 | 18.31% | 10465.79 | 134.43 | PASS |
| I57_P12 | PASS | 323.60 | 0.00 | 323.60 | 321.89 | 243.88 | 3031 | 47,825,458 | 97.39% | 147791.28 | 151.66 | PASS |
| I41_P12 | PASS | 128.28 | 0.00 | 128.28 | 128.08 | 101.49 | 1518 | 12,093,664 | 93.12% | 94272.95 | 107.91 | PASS |
| I41_P38 | PASS | 97.40 | 0.00 | 97.40 | 97.08 | 69.30 | 1518 | 57,333,472 | 99.60% | 588666.04 | 108.19 | PASS |
| I41_P42 | PASS | 40.46 | 0.00 | 40.46 | 40.58 | 12.90 | 1518 | 8,615,269 | 98.91% | 212925.70 | 106.95 | PASS |

## Historical E0/E2-A comparison

- All eight saved E0 references have exact semantic parity: 8/8 PASS and 0 mismatch. E2-A has 2 incomplete and 6 absent references; no completed E2-A pair is available here.
- Semantic comparison uses J reported/recalculated, distance, tardiness, late orders, independent audit, and decision signature, and requires the same pair/tree identity and rollout configuration.
- Historical E0 runtime ratios are shown below as contextual ratios only. The old runs used a 16-worker pool limit and a different concurrent workload; these are not official speedups, and no single-machine isolated pairwise speedup is claimed.

| Case | E0 runtime (s) | F4_BLOCKING runtime (s) | Context ratio E0/current | Semantic parity |
|---|---:|---:|---:|---|
| I41_P12 | 5229.62 | 128.28 | 40.77x | PASS |
| I41_P38 | 9602.83 | 97.40 | 98.60x | PASS |
| I41_P42 | 5003.09 | 40.46 | 123.65x | PASS |
| I57_P12 | 12814.44 | 323.60 | 39.60x | PASS |
| I57_P17 | 9523.37 | 4539.64 | 2.10x | PASS |
| I57_P54 | 7004.28 | 4223.68 | 1.66x | PASS |
| I57_P86 | 9481.75 | 3986.69 | 2.38x | PASS |
| I57_P87 | 2273.89 | 751.65 | 3.03x | PASS |

## Interpretation and recommendation

All eight targeted I41/I57 rollouts completed with F4_BLOCKING and passed independent audit. This extends evidence that the build can finish selected slow or previously problematic trees on these instances.
I57 remains the main performance concern: its three slowest cases have 0%, 0% and 14.97% accelerated candidates; the two quicker I57 cases have 18.31% and 97.39%. This pattern supports investigating when the blocking fast path is disabled, but does not by itself prove that low acceleration share is the only cause of runtime.
The sample is deliberately targeted (slow, timeout or representative positions), not a random or population-representative sample. It does not establish Pop100 x Gen10 runtime or full-seed throughput. Use it as a feasibility signal, then validate a representative set under an isolated, same-machine E0/E2-A comparison before publishing official speedups or adopting a full-seed runtime estimate.

## Reproduction and raw artifacts

- `manifest.json`, `case_manifest.json`, and `progress.json` preserve the selected cases, build/configuration hashes, and scheduler completion state.
- `results/I*.json` contains per-rollout metrics; `logs/` and `progress/` preserve execution records.
- `cooldown_events.jsonl` records both three-minute suspensions and resumes, including affected worker PIDs and batch counters.
- `result_integrity.json`, `rollout_results.csv`, `historical_parity.csv`, and `summary.json` are generated by `scripts/summarize_cross_instance.py`.
