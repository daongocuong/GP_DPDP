# I49 F4_BLOCKING rollout evaluation

## Frozen configuration

- Base commit: `ab10cebcbdbffd18003408173f8f51dc36bb5dd9`.
- Feature/config: F4, Train75, GP seed 42, simulator seed 0.
- Compile macros: EXACT_DISTINCT, GAP_CHECK, OCCUPANCY, BLOCKING on; SEGMENT_REPAIR, INCREMENTAL, PROFILE, CAPTURE off in release.
- Worker pool: 12. Per-rollout timeout: 7,200 seconds.
- The training ledger and checkpoint were not opened.
- The target full-seed training settings are recorded separately from this saved-tree benchmark; this report does not claim that a Pop100 x Gen10 training run was executed.

## Runtime and CPU cooldown

- Scheduler wall time including cooldowns: 3219.036 seconds.
- Cooldowns: 1 x 180.000 seconds; 7 worker processes were suspended and resumed, with no worker restart.
- Sum of rollout process CPU time: 6.284 CPU-hours; maximum individual worker peak RAM: 138.453 MiB.
- Cooldown time was included in observed wall runtime for: P17, P22, P54, P58, P68, P86, P94.
- Active-runtime min / median / mean / P95 / max excluding cooldown: 87.952 / 970.535 / 1138.011 / 2802.506 / 2895.509 seconds.
- Native timers are retained as recorded. A process suspended mid-native-call may include some or all of the 180 second pause in that call timer, so no cooldown subtraction is applied to native time.

## Snapshot parity gate

- Status: **PASS**; 18/18 saved snapshots.
- Compared batch result, candidate order, candidate identity, feasibility, feature vectors and S scores. The internal `used_segments` flag is reported separately because a changed path flag is the intended optimization.

## Full-rollout results

- Selected cases: 20; PASS 20; timeout 0; incomplete 0.
- Runtime min / median / mean / P95 / max, completed PASS only: 87.952 / 970.535 / 1201.011 / 2982.506 / 3075.509 seconds.
- Across all cases: 806279367 candidates; weighted accelerated ratio 84.03%.
- Timeout elapsed time is censored and excluded from completed-runtime statistics.
- Historical E0/E2-A raw ratios are included in the CSV as context only. Their measurements were taken under a different concurrent worker pool, so they are not official speedups.
- The selected list is enriched for previous timeout/slow cases; it cannot estimate full-seed I49 completion rate or average runtime.

## Integrity and historical parity

- Pinned result integrity: **PASS**, 20/20 checked.
- Completed historical comparisons: 7 exact semantic matches; 6 references were incomplete; 27 had no saved result.
- Exact matching references: P42/E0, P42/E2A, P12/E0, P12/E2A, P17/E0, P54/E0, P86/E0.
- No mismatch was found among completed matching references. P38/P41 historical E0/E2-A results were incomplete, so their new full rollouts have no full-rollout baseline parity claim.
- Old/new runtime ratios remain contextual only because the historical pool limit was 16 and F4_BLOCKING used 12; cooldown is also excluded only in the active-runtime ratio columns.
- Invalid initial 225-order pilot outputs are archived under `benchmark/F4_BLOCKING/invalid_attempts/` and excluded from every statistic.

## Per-case table

| P | Status | Observed wall (s) | Active (s) | Native (s) | Batches | Candidates | Accelerated | Peak MiB | Audit |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 42 | PASS | 87.952 | 87.952 | 47.186 | 2283 | 45860644 | 99.52% | 130.094 | PASS |
| 3 | PASS | 1797.157 | 1797.157 | 1735.170 | 2283 | 19827213 | 42.94% | 115.859 | PASS |
| 12 | PASS | 321.224 | 321.224 | 251.175 | 2283 | 31362632 | 96.67% | 127.227 | PASS |
| 18 | PASS | 894.092 | 894.092 | 817.044 | 2283 | 25061994 | 82.31% | 128.672 | PASS |
| 22 | PASS | 2118.074 | 1938.074 | 2048.412 | 2283 | 20322462 | 44.83% | 128.637 | PASS |
| 38 | PASS | 732.494 | 732.494 | 661.857 | 2283 | 153182136 | 98.35% | 126.984 | PASS |
| 41 | PASS | 261.699 | 261.699 | 181.024 | 2283 | 140702860 | 99.84% | 133.039 | PASS |
| 43 | PASS | 119.256 | 119.256 | 34.383 | 2283 | 10890896 | 97.44% | 137.082 | PASS |
| 45 | PASS | 186.011 | 186.011 | 114.144 | 2283 | 23471203 | 92.35% | 127.871 | PASS |
| 53 | PASS | 200.080 | 200.080 | 130.490 | 2283 | 36135688 | 97.55% | 124.547 | PASS |
| 58 | PASS | 2972.898 | 2792.898 | 2912.267 | 2283 | 22287205 | 31.11% | 122.656 | PASS |
| 68 | PASS | 3075.509 | 2895.509 | 3015.738 | 2283 | 27486536 | 2.47% | 129.602 | PASS |
| 83 | PASS | 355.615 | 355.615 | 264.259 | 2283 | 149274933 | 99.84% | 138.375 | PASS |
| 90 | PASS | 108.495 | 108.495 | 24.299 | 2283 | 14689072 | 97.53% | 138.453 | PASS |
| 91 | PASS | 1046.978 | 1046.978 | 974.024 | 2283 | 15988809 | 69.89% | 126.559 | PASS |
| 93 | PASS | 1211.853 | 1211.853 | 1142.956 | 2283 | 18571068 | 64.65% | 124.691 | PASS |
| 94 | PASS | 2982.506 | 2802.506 | 2922.930 | 2283 | 23569231 | 37.51% | 123.883 | PASS |
| 17 | PASS | 1936.178 | 1756.178 | 1874.565 | 2283 | 8034653 | 0.00% | 121.562 | PASS |
| 54 | PASS | 1735.927 | 1555.927 | 1672.869 | 2283 | 7551124 | 0.00% | 120.172 | PASS |
| 86 | PASS | 1876.215 | 1696.215 | 1818.902 | 2283 | 12009008 | 13.31% | 120.715 | PASS |

## I41/I57 saved-tree extension

- Completed 8/8 targeted rollouts; timeouts 0; incomplete 0; integrity **PASS**.
- Scheduler wall including two logged cooldowns: 4542.196 seconds; process CPU 3.591 CPU-hours; max sampled worker RAM 151.664 MiB.
- Active runtime min/median/mean/P95/max across the 8 selected cases: 40.461/537.628/1626.426/4179.639/4179.639 seconds.
- Weighted accelerated share: 64.26%. Historical E0 semantic parity: 8 exact matches; E2-A references: 2 incomplete and 6 absent. Runtime ratios are contextual only, not official speedups.
- I57 had the longest selected cases and low acceleration on P17/P54/P86; further analysis of disabled fast-path conditions is recommended. These selected trees do not estimate full-seed runtime.
- Detailed per-case report, CSVs, integrity check and cooldown log: `benchmark/cross_instance/final_report.md` and the adjacent artifacts.

## Combined targeted replay outcome

- I49 plus I41/I57: 28/28 selected saved-tree rollouts passed; zero timeout and incomplete cases; all corresponding result-integrity checks passed.
- This confirms the build completed the selected slow/timeout-focused trees on the measured Windows setup. The selected set is not a random population sample and does not establish full-seed completion time or population-wide performance.

## User-specified target full-seed training configuration

This is the proposed configuration for a future I49 full-seed run. The rollout benchmark above only replayed saved trees.

| Parameter | Value |
|---|---|
| Instance | I49 |
| GP seed | 42 |
| Simulator seed | 0 |
| Population | 100 |
| Generations | 10 |
| Feature set | F4 |
| Native | F4_BLOCKING |
| Workers | 12 when using the same machine as this benchmark |
| Rollout timeout | 7,200 seconds |
| Checkpoint | after_each_individual |
| Dataset | Train75 |

The per-individual checkpoint frequency is recorded as the requested target; it was not exercised or validated by saved-tree replay.
