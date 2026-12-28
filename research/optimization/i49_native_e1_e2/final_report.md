# Final report: I49 native E1/E2 study

## Result

**Classification: CONDITIONAL PASS.** E1 isolated the dominant work in `Graph.batch`; E2-A restored the segment forecast path under an exact per-vehicle distinct-visitor capacity proof. E2-A matched E0 candidate and group outputs on all 18 saved snapshots, with no recorded mismatch. The test set does not cover every port-contention boundary, and the 17 category-C full-rollout replays were right-censored at 300 seconds. E2-B and E2-C remain disabled.

## Source and build

- Baseline: FixedM20, F4, seed 42, instance 49, Train75, simulator seed 0, 12 workers.
- Branch: `optimization/i49-native-e1-e2`.
- Modified source: `dvrpsim/native/f4batch.cpp`, `dvrpsim/native/segments.inc`, `dvrpsim/setup_native.py`.
- Compiler: MSVC 19.44.35230, Python 3.13.17 / cp313-win_amd64, `/O2 /std:c++17 /fp:strict`; fast-math was not used.
- Baseline, final source and per-variant binary SHA-256 values are in `baseline_manifest.json` and `profiling/builds/`.

## Bottleneck and E2-A behavior

E1 profiling of P41 group 1357 recorded 1,324,430 examined arrangements and 82,389 feasible candidates. The conservative global factory visitor test exceeded capacity at one factory, disabling segment evaluation even though that captured group had zero actual port-wait events. `unchanged_others` took 60.786 seconds inclusive and 56.992 seconds exclusive in the instrumented sample. It scanned about 108.8 million unchanged-route nodes and copied about 108.7 million route nodes. Full simulation took about 0.00081 seconds in that sample. The E1 profile had material overhead (about 54% on this group), so release timings below come from separately built release binaries.

E2-A constructs candidate-specific distinct-vehicle counts at each factory. It permits the segment path only when every factory remains within its port capacity; ambiguous cases fall back to the existing general forecast. This restored 385,485 accelerated feasible-candidate evaluations across the 18 snapshots, with the same feasible counts. The P41 groups 1357-1360 gained the largest snapshot speedups. This is evidence for the recovered branch and the expensive route work it avoids; it is not evidence that every group in a complete rollout has the same speedup.

## Release snapshot benchmark

Each batch used the same captured input. There was a warm-up, five measured repetitions for short batches and three for very slow batches. The table reports median batch wall time and `E0 / E2-A` speedup.

| Position | Group | Original group | E0 median (s) | E2-A median (s) | Speedup |
|---:|---:|:---:|---:|---:|---:|
| 12 | 667 | C | 0.00713 | 0.00732 | 0.97x |
| 12 | 668 | C | 0.80670 | 0.00688 | 117.25x |
| 12 | 669 | C | 0.00673 | 0.00675 | 1.00x |
| 12 | 720 | C | 0.00758 | 0.00738 | 1.03x |
| 12 | 721 | C | 0.88406 | 0.00769 | 115.01x |
| 12 | 722 | C | 0.95378 | 0.00799 | 119.30x |
| 15 | 300 | B | 0.00509 | 0.00543 | 0.94x |
| 38 | 611 | C | 1.53400 | 1.58424 | 0.97x |
| 41 | 1356 | C | 0.06994 | 0.07485 | 0.93x |
| 41 | 1357 | C | 40.55860 | 0.07411 | 547.29x |
| 41 | 1358 | C | 40.94371 | 0.07178 | 570.43x |
| 41 | 1359 | C | 40.79996 | 0.07152 | 570.50x |
| 41 | 1360 | C | 40.78835 | 0.07619 | 535.33x |
| 42 | 1467 | C | 0.03954 | 0.04055 | 0.98x |
| 42 | 1468 | C | 8.38206 | 0.03712 | 225.78x |
| 42 | 1469 | C | 0.04003 | 0.04235 | 0.95x |
| 66 | 1357 | A | 0.00490 | 0.00485 | 1.01x |
| 71 | 1357 | A | 0.00714 | 0.00647 | 1.10x |

Group summary: category C median 115.01x (range 0.93-570.50x), with 8 of 15 snapshots at or above 2x; category A median 1.06x (range 1.01-1.10x); category B has one tiny batch at 0.94x. Eight of the nine E0 snapshots at least 0.1 seconds were faster under E2-A by more than 2x. Small-batch changes are near measurement scale and are not evidence of a meaningful regression.

The controlled 12-process P41 group-1357 batch run took 119.236 seconds under E0 and 1.0055 seconds under final E2-A, about 118.6x wall-time speedup. Candidate throughput changed from 8,292 to 983,282 per second. Aggregate worker CPU time was 1,414.81 versus 8.83 seconds; sum of per-process peak working sets was 1,199.48 versus 1,202.06 MB, and maximum per-process peak working set was 100.47 versus 100.66 MB. This is a 12-process snapshot benchmark, not a complete 12-worker training rollout.

## Semantic parity

- Candidate and group replay: **18 PASS, 0 FAIL**. Candidate enumeration/order, insertion choices, F4 features/scores, and group result match E0 on the captured fixtures.
- Complete category-A rollouts: **2 PASS, 0 FAIL** (positions 66 and 71). Decision-signature SHA-256, reported/recalculated objective, distance, delay, late-order count, and independent audit match E0 and the historical ledger values. Whole-rollout times were about 44.66/44.69 seconds for P66 and 47.28/47.29 seconds for P71, effectively unchanged because these rollouts did not use the recovered segment path.
- Edge coverage includes real repeated visits (P41 group 1357 had 2,473), a route of up to 1,486 stops, locked visits, current service, and coalescing activity. Controlled tests are still missing for a single factory with one port, simultaneous arrivals, same-factory pickup/delivery, tied candidates, actual cross-vehicle waiting and downstream propagation, and a captured case with actual port wait. Coalescing ran, but a controlled stop-count-change case was not isolated.

## Rollout diagnostic for original category C

All 17 original category-C trees were replayed with E2-A on Train75, at up to 12 workers, without automatic retries or ledger access. Each hit the external 300-second diagnostic cap. `completed_runtime_seconds` is null for every row; these are right-censored observations, not completed runtimes. No category-C tree is therefore counted as completed under E2-A, and this study does not establish whether any would finish before the original 3,600-second training limit.

## Recommendation and preservation

Keep E2-A in an opt-in research build while completing the missing boundary cases and longer category-C end-to-end observations. Do not enable E2-B/C on these results. E3 incremental forecast reuse is the next research direction because `unchanged_others` dominated the profiled P41 group; no E3 code was written here.

The existing before/after integrity evidence records 83 fitness rows and identical evaluation, position, rollout-call, checkpoint-table, and checkpoint JSON digests. This E1/E2 work did not write to the training ledger or checkpoint, change RNG state, run training, or read Test25. A later direct read-only SQLite recheck was blocked by `unable to open database file`, so the report relies on the saved matching before/after integrity records and on the isolated experiment never opening the original ledger for writing.

## Reproduction and data

See `reproduction_commands.ps1`. Source changes, patches, fixtures, benchmark measurements, parity outputs, profiling counters, build hashes, and environment details are retained alongside this report. Dataset files, the original ledger, and `.pyd` binaries are not included.
