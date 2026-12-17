# Pop100 Runtime Audit — Instance 9

**Read-only audit.** This pass did not run training, validation, Test, VNSME, replay, a rollout, profiling, benchmarking, or a test suite. It changed no implementation/configuration or pre-existing run artifact. It creates only this audit folder and its ZIP.

## Executive result and provenance boundary

Target run: `D:\LA\dvrpsim\gp_runs\dpdp_100_orders_pop100_g10_seed42_r06`. The persisted result is `COMPLETED`, 10/10 generations, 1,000/1,000 Train member positions; checkpoint phase `COMPLETE`, generation 9, next member 100. Protocol SHA-256: `a55ca508ace59492f998aa2e56d7cf689c8373105ad042259f1ea6b846a78d86`. Evolution fingerprint: `44ddbfd96a8575728ae32e1427a640fca6b63f1a2146fdfe7b9b4a4196be7750`.

Run metadata records Git revision `0115fb423af2180dde130c20b90f3049bf96c047`; current repository branch is `complete-gp-dpdp`, HEAD `029ea03c9c3fc670abb6567292b67c5b2e4db1b2`. The worktree is dirty (unrelated RMDP/SDDP deletions and untracked `gp_dpdp_100_pop100_runner.py`). All 20 source files pinned in `experiment_config.json` match current file hashes; the current runner hash matches the checkpoint’s `orchestration_source_sha256`. Therefore relevant source contents are verified, although the current Git label/worktree are not the recorded commit state. No current-host hardware values are attributed to the historical run.

Recorded runtime: Python 3.14.4 AMD64, dvrpsim 0.0.1, SimPy 4.1.2. The Windows Job Object supervisor indicates Windows execution. CPU model, physical RAM, Windows build, disk type/load, and parent process memory were not recorded. One rollout worker is inferred from the serial member loop and synchronous rollout call.

## 1. Dataset and actual split

The manifest identifies original benchmark source `instance_9/100_1.csv`, 100 unique original orders, and `source_not_subset=true`. The source inventory selected the smallest instance ID with exactly 100 original orders: instance 9. Source order SHA-256: `6e7225d59b26f955166591beebf575a8fd97e10fd719a0762a851a393cda1962`; data source commit: `e4ef3a1c92d19d1d08c3ef0e2156b6fecefdbe04`.

| Dimension | Recorded value |
|---|---:|
| Original orders / expanded items | 100 / 175 |
| Vehicles / capacity | 5 / 15 standard-pallet units each |
| Factories in network / active in orders | 154 / 17 |
| Insertion groups (lots) | 101 total: Train 55, Validation 21, Test 25 |
| Release span | 578–86,290 s (00:09:38–23:58:10), 85,712 s |
| Slot | 600 s, origin midnight |

Thresholds are fractions of the release-time span: Train `[578,52005.20)`, Validation `[52005.20,69147.60)`, Test `[69147.60,86290]`. Equal release timestamps remain together. Target ratio is 60/20/20, actual count is **55/20/25 orders**, because release times are discrete. The run uses this frozen actual split. Fleet resets across partitions; rollouts are independent and do not carry state across partitions.

| Partition | Orders | Items | Groups | Occupied 600s slots | Max orders/slot | Actual release range |
|---|---:|---:|---:|---:|---:|---|
| Train | 55 | 91 | 55 | 42 | 3 | 00:09:38–14:20:18 |
| Validation | 20 | 50 | 21 | 15 | 2 | 14:28:12–18:57:55 |
| Test | 25 | 34 | 25 | 16 | 3 | 19:20:14–23:58:10 |

All 100 orders have unique second-level release times (same-second concurrent maximum 1). Of 72 occupied time slots, 47 have one order, 22 have two, and 3 have three. One 18-item Validation order (`1648150066`) is next-fit split into groups 15 and 3; all others fit in one group. Items are indivisible. The simulator sees only orders in the partition; it continues with outstanding work after the last release. Its periodic updater runs every 600 simulated seconds while orders remain open; maximum simulated horizon is 604,800 s (7 days).

## 2. Actual configuration from frozen artifacts

| Parameter | Recorded value |
|---|---|
| Population / generation labels | 100 / G0–G9, 10 evaluated generations |
| GP seed / simulator seed | 42 / 0 |
| Fitness | Minimize raw, independently verified Train total-score J |
| Elitism / tournament | 1 / 3 |
| Crossover / mutation | 0.8 / 0.3 |
| Initialization | Ramped full/grow; target depths cycle 2, 3, 4 |
| Maximum depth / nodes | 5 / 63 |
| Operators | `+`, `-`, `*`, protected `/` |
| Features | `delta_distance_km`, `delta_tardiness_seconds`, `delta_waiting_seconds`, `new_order_slack_seconds`, `min_residual_capacity` |
| Validation | After G9; top 5 unique valid trees ranked by Train J, nodes, canonical expression |
| Final selection | Lowest Validation J, then Train J, nodes, canonical expression |
| Decision / rollout timeout | 600 s / 3,600 s; runner wall guard 3,660 s |
| Simulation horizon / time slot | 604,800 s / 600 s |
| Invalid/timeout policy | J is null; exclude from candidate/parent pools; no retry by tree hash |
| VNSME | Test only; verified baseline reused, no new baseline rollout |

Train/Validation/Test evaluation fingerprints: `799d98495b65b9aadd88f07f7832cd8677af1156f7f1e2b2aa507c261ba1220c`, `bf7887f7148ccd2abaaf1bf6808e2740e21a26537d3b53dca7d7e2c0a0a3bd75`, `3172d7524fb320708e6e2bb787d09c8f015d599c1fa546d40f2a249db0b987f5`; VNSME Test fingerprint `188f83b65b528ceffe068b8e846aa4f0523c78d353b010980cca14f61d14c7e2`.

Imported Train cache had 461 compatible entries; 57 were used. Cache hits validate tree hash, evaluation fingerprint, protocol, stored J and status. The run also had 185 within-run hits. Duplicate canonical trees are not rolled out a second time. Cache is partition-specific. GP division is protected (`abs(denominator) <= 1e-9` returns numerator), values saturate at `1e12`; non-finite results invalidate the rollout.

## 3. Timeline and the “about four hours” description

UTC. Active start is derived from completion timestamp minus monotonic elapsed, not independently wall-clocked; console creation is within about 30 ms.

| Phase | Start | End | Elapsed | Source / certainty |
|---|---|---|---:|---|
| Config freeze to active start | 00:34:46.433 | 00:48:54.343 | 14m 07.909s | Derived timestamp gap, not a phase timer |
| Active trainer | 00:48:54.343 | 03:53:50.769 | 3h 04m 56.426s | Measured `elapsed_wall_seconds` |
| Sum G0–G9 timers | — | — | 3h 01m 19.818s | Measured generation timers; overlap rollouts |
| G9 cumulative timer | — | 03:53:32.177 | 3h 04m 37.834s | Checkpoint cumulative field |
| G9 completion to trainer completion | 03:53:32.177 | 03:53:50.769 | 18.593s | Derived difference; Validation, selection, GP Test and final overhead |
| Run REPORT.md filesystem time | — | 03:53:51.408 | — | Post-run artifact timestamp |
| Comparative report filesystem time | — | 04:17:02.927 | — | Post-run reporting, not trainer time |
| Historical VNSME Test | — | — | 45m 35.328s | Prior run, reused; excluded from r06 |

Active experiment time was about 3h05m. Config freeze through comparative report was about 3h42m, explaining a rounded “about four hours.” Generation and rollout timers overlap and must not be added. Validation: 5 fresh rollouts, supervisor wall sum 12.564 s and evaluator wall 13.518 s. Selection timestamp is 03:53:47.762857Z, without a standalone timer. GP Test: one fresh rollout, 2.483 s supervisor wall / 2.660 s evaluator wall. VNSME baseline wall 2,735.328 s happened in an earlier run.

## 4. Evaluation counts and generation profile

Train requested 1,000 member evaluations: **758 fresh rollouts**, 57 imported-cache hits and 185 within-run hits (242 hits total). 815 distinct Train hashes were evaluated across new and imported compatible results. There were 0 recovered rollouts, 0 invalid, 0 timeouts, 0 retry-by-hash. Every generation had 100 valid members. Five Validation and one GP Test rollout completed. All 764 fresh GP rollouts passed feasibility and their independent score matched the runner.

| Gen | Valid | Unique / duplicates | Cache hits / fresh (cross-run, within-run) | New | Best Train J | Mean / median J | Generation wall | Rollout wall | Nodes min / median / max | Depth min / median / max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| G0 | 100 | 100 / 0 | 50 / 50 (50, 0) | 50 | 80,939.262 | 15,589,381.449 / 18,826,776.573 | 1,076.353 s | 1,032.096 s | 5 / 13 / 31 | 2 / 3 / 4 |
| G1 | 100 | 98 / 2 | 18 / 82 (4, 14) | 82 | 60,678.700 | 12,080,698.977 / 15,033,946.342 | 2,081.264 s | 1,984.713 s | 1 / 15 / 35 | 0 / 4 / 5 |
| G2 | 100 | 97 / 3 | 19 / 81 (1, 18) | 81 | 60,678.700 | 9,786,752.928 / 3,099,096.393 | 1,525.178 s | 1,446.597 s | 1 / 19 / 39 | 0 / 4 / 5 |
| G3 | 100 | 97 / 3 | 19 / 81 (1, 18) | 81 | 60,678.700 | 8,641,018.455 / 1,842,083.409 | 1,270.237 s | 1,191.004 s | 1 / 25 / 35 | 0 / 4 / 5 |
| G4 | 100 | 96 / 4 | 20 / 80 (0, 20) | 80 | 60,678.700 | 6,152,797.980 / 207,132.393 | 1,097.205 s | 1,021.047 s | 1 / 27 / 35 | 0 / 5 / 5 |
| G5 | 100 | 95 / 5 | 27 / 73 (1, 26) | 73 | 60,678.700 | 5,421,733.210 / 150,008.540 | 959.127 s | 884.175 s | 1 / 27 / 37 | 0 / 5 / 5 |
| G6 | 100 | 96 / 4 | 17 / 83 (0, 17) | 83 | 60,678.700 | 4,699,176.081 / 97,374.571 | 790.072 s | 711.729 s | 1 / 27 / 37 | 0 / 5 / 5 |
| G7 | 100 | 98 / 2 | 24 / 76 (0, 24) | 76 | 60,678.700 | 3,688,938.864 / 87,261.013 | 756.190 s | 666.007 s | 1 / 25 / 37 | 0 / 5 / 5 |
| G8 | 100 | 94 / 6 | 24 / 76 (0, 24) | 76 | 42,994.749 | 2,821,235.925 / 85,900.304 | 604.966 s | 507.546 s | 1 / 25 / 39 | 0 / 5 / 5 |
| G9 | 100 | 95 / 5 | 24 / 76 (0, 24) | 76 | 42,994.749 | 3,397,021.662 / 85,900.304 | 719.228 s | 636.807 s | 1 / 23 / 37 | 0 / 5 / 5 |

The best score fell from 80,939.262 at G0 to 60,678.700 at G1, plateaued through G7, then improved 29.1% at G8 to 42,994.749; G9 did not improve it. G0 best ties Pop50 G0. Uniqueness remains 94–100/100 with at most six duplicates, so raw best-score stagnation is observed, but population-wide collapse or premature convergence is not established by these counts.

G0 members 0–3 were the four distinct feasibility-gate trees and were reused from the prior run, not re-run in r06. They completed the full Train partition with PASS feasibility, independent-score match and all 55 orders/91 items:

| Member | Depth/nodes | Canonical hash | Train J | Historical wall | Decisions / candidate scores |
|---:|---:|---|---:|---:|---:|
| 0 | 2/7 | `9cc61c31f89b7b777ad4c19d2953599c8d07d5973f4ef3f7446e82d76ad89795` | 142,068.267 | 3.740 s | 128 / 1,402 |
| 1 | 3/15 | `9527ad489cea774c176ee5076caacd07b5b2acd2a66b1c33cc9ce934d89092f8` | 15,726,485.331 | 33.799 s | 425 / 3,534 |
| 2 | 4/31 | `259210bfa968e0666a7c8493ab1dbe17f6e72bc24f0ea42d75aa9ff20440017b` | 28,246,174.540 | 46.119 s | 550 / 4,815 |
| 3 | 2/7 | `278488f6bf3ccc2074c4c6dbb10178c1eb8acd30fde6419768797a5e10467388` | 1,005,508.516 | 4.910 s | 143 / 1,994 |

These historical wall times average 22.142 s (max 46.119 s), all below the 300 s target. They are source-run observations and were cache-reused; not current-run timings. Full expressions are listed in Appendix A. Decision distributions and memory are preserved in source rollout summaries and summarized in `TIMING.csv`.

## 5. Population comparison

| Pop | Requests | Fresh Train | Train hits | Train fresh wall / median | Trainer elapsed | Best Train J | Selected Validation J | GP Test J | Test distance / tardiness / late |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 10 | 100 | 64 official (+4 prior Gate) | 36 | 646.352 s / 3.149 s | unavailable | 69,188.496 | 325,420.644 | 9,765.889 | 385.0 km / 3,488 s / 4 |
| 50 | 500 | 393 | 107 (11 imported, 96 within) | 3,995.349 s / 4.069 s | 4,357.434 s | 42,490.962 | 24,221.113 | 6,793.302 | 355.4 km / 2,420 s / 2 |
| 100 | 1,000 | 758 | 242 (57 imported, 185 within) | 10,081.722 s / 4.028 s | 11,096.426 s | 42,994.749 | 14,190.616 | 72.720 | 363.6 km / 0 s / 0 |

Pop10 has 68 Train summary files: 4 old Gate rollouts plus 64 fresh official-training rollouts. Its trace records 100 requests, 36 cache hits and 64 misses. Overall Pop10 elapsed is missing; the incomplete attempt is not a valid completed elapsed measurement. Pop50→Pop100 active-elapsed ratio is 2.546, fresh rollouts 1.929, fresh rollout wall 2.523. The runs have aligned instance/split/source hashes and Python, but lack host CPU/RAM/disk/load, so treat the ratio as descriptive, not causal scaling.

Compared with Pop50, Pop100 Train best is 1.19% higher (worse), Validation J is 41.4% lower, Test J is 98.9% lower. Different partition sizes/releases mean raw J across Train/Validation/Test should not be used alone as an overfitting metric. The Test result was run only after selection was recorded. GP Test J=72.72 remains 39.90 (121.6%) above VNSME J=32.82. VNSME has 164.1 km, zero tardiness, zero late orders; P100 GP has 363.6 km, zero tardiness, zero late orders. VNSME baseline was `REUSED_VERIFIED`; its 2,735.328 s historical runtime is excluded from P100 elapsed.

## 6. Measured bottlenecks

Fresh Train child wall across 758 rollouts is 10,081.722 s: mean 13.300, median 4.028, nearest-rank P95 39.416, max 53.243 s. Evaluator-level Train wall is 10,567.811 s; the 486.089 s difference includes wrapper verification/audit but is not separately attributed. Train has 208,753 decision callbacks: END timer sum 8,419.462 s, mean 40.332 ms, median 7.340 ms, P95 50.877 ms, maximum 8.113 s.

20,940,490 candidate pairs were examined; 18,999,213 (90.73%) were rejected by feasibility and 1,941,277 feasible candidates were forecast/featured/scored. Measured in-loop totals:

| Operation | Seconds | Scope |
|---|---:|---|
| Insertion policy inclusive | 7,677.796 | 208,753 Train decisions |
| Candidate feasibility | 5,818.798 | 20.94M candidate pairs |
| Forecast | 682.246 | Feasible candidates |
| ├ schedule prediction | 563.243 | Nested in forecast; do not add |
| └ metric accounting | 114.841 | Nested in forecast; do not add |
| Feature extraction | 166.257 | Feasible candidates |
| GP scoring | 30.539 | 1.941M candidates, approx. 15.7 µs each |
| Route copy | 120.199 | Profile aggregate |
| Candidate enumeration residual | 38.552 | Profile aggregate |
| Grouping | 67.189 | Profile aggregate |
| Snapshot | 232.203 | Profile aggregate |
| Route-update residual | 521.814 | Residual phase, not a standalone primitive |

Measured evidence points to candidate feasibility as the largest named inner-loop cost. It accounts for 5,818.8 seconds of in-loop timers and 57.7% of fresh Train child wall as an aggregate ratio; this is not exclusive CPU attribution. Fine capacity/LIFO subphase timing is unavailable because official GP used `--no-feasibility-profile`. Group profiles show 9,625,073 group occurrences, 9,583,383 already admitted/skipped, 41,690 assigned and zero deferred.

Run directory is about 10.306 GB / 10,492 files; Train subtree about 10.273 GB. JSONL totals about 8.855 GB, JSON 1.377 GB, `.log` 73 MB. Train decision trace is 384.61 MiB for 208,753 decisions; 835,012 START/END/PROGRESS records; each append flushes and fsyncs. Largest single decision trace is about 26.9 MB. This is measured I/O volume and sync frequency; disk contention as a wall bottleneck is only a hypothesis (no disk telemetry).

## 7. Call flow and code-level analysis

Flow: continuation CLI → `run_main` verifies locked config/checkpoint/source → sequential member loop → canonical tree cache → one supervised Python subprocess for each new rollout → `run_dpdp_insertion.py` and synchronous SimPy callback → insertion policy → candidates → full feasibility → fleet forecast → features → GP score → deterministic selection/commitment guard → complete simulation → J → independent verifier and route/event audit. There is no subprocess per decision or candidate.

- `gp_dpdp_100_pop100_runner.py:1746–1822`: verify locked run/checkpoint/source; iterate one member at a time; call `evaluate_cached`; persist tree/cache state/member pointer after every member. `:1861–1885`: restore GP RNG and verify recorded breeding trace before saving next population/RNG. `:1923–2005`: deduplicate valid hashes over G0–G9, rank top 5, run Validation, save selection, then proceed to GP Test.
- `gp_dpdp_100_feasibility.py:591–689`: one child per fresh rollout, 50 ms supervisor poll, 600 s decision timeout/3,600 s rollout timeout; after clean completion run independent score verifier and event/route audit. `:692–714`: cache key is tree hash; summary hash/protocol/J/status checked.
- `dpdp_insertion.py:37–67`: original order groups, capacity15, next-fit; order sort is due/release/ID, items quantity descending then item ID. Candidate item groups are indivisible.
- `dpdp_insertion.py:242–287`: enumerate vehicle and mutable pickup/delivery positions with pickup preceding delivery. Feasibility runs before forecast/features. Candidate iterator is lazy; no full candidate list/sort.
- `dpdp_insertion.py:301–396`: process observed groups, skip already admitted, score feasible candidates, tie break deterministically `(rank, vehicle, pickup index, delivery index)`, retain current best, update working plans after selection.
- `dpdp_feasibility.py:56–243`: validates item/fleet universe, current and committed route, pickup-before-delivery, capacity, LIFO, location consistency and completion. Fail-fast; invalid candidates may already have incurred the scan.
- `dpdp_schedule.py:12–92`: forecasts dock/service times on fixed routes across fleet for each feasible candidate.
- `dpdp_gp.py:136–179`: tree checked/initialized once for the ranker; recursive expression evaluation for each feasible candidate with protected division/saturation/finite checks. All five features are extracted even if a tree uses fewer.
- `dpdp_contract.py:90–183`: check/record commitment consistency. Outer guard/contract checks can revalidate plans after policy validation; this repeated work has no isolated timer.
- `run_dpdp_insertion.py:79–93,151–205,243–247,397–448`: callback timing and trace START/PROGRESS/END; flush+fsync per event. Callback is synchronous; not a process launch.
- `src/dvrpsim/utils/updaters.py:7–32`, `src/dvrpsim/model.py:265–329`: 600 simulated-second periodic updater while open requests remain; SimPy event loop has no real-time sleep.
- `verify_dpdp_score.py:83–199`: independently recompute `J = total_distance_km / 5 + total_tardiness_seconds * 10000 / 3600`. J is only exposed for complete, feasible, independently matching rollouts.

For a mutable suffix with n future visits, pair insertion examines up to `(n+1)(n+2)/2` pickup-before-delivery pairs per vehicle if no first visit is locked, or `n(n+1)/2` with a locked first visit. Work therefore depends on actual route lengths and feasibility scans: across D decisions/groups/vehicles, roughly `sum O(L_v^2 × (whole-fleet feasibility + feasible fleet forecast + feature + tree-size S scoring))`. It is not justified to assume linear time in order count/population.

## 8. Recommendations and missing measurements

Prioritize measurement before changing algorithms: (1) profile one existing worst-wall Train tree; (2) enable detailed feasibility phase timers for that one diagnostic rollout; (3) only then consider implementation-level reuse/incremental checks if differential tests establish identical candidate feasibility, ranking/tie breaks, final routes and independent J; (4) treat fsync batching separately because it changes crash durability, and test recovery bounds. Do not shrink population/generations/dataset, prune search, alter features or skip slow candidates.

Proposed manual command (not executed): one full Train rollout using existing slowest Train tree hash prefix `9dbeaa48f7f8` (observed 53.243 s), writes to a new folder below the audit directory, and omits `--no-feasibility-profile`. cProfile overhead may change runtime; direct runner omits the official supervisor wrapper and independent audit. It is diagnostic, not official J evidence.

```powershell
.venv\Scripts\python.exe -m cProfile -o docs\analysis\pop100_runtime_audit_20261120_124804\rollout_profile.pstats run_dpdp_insertion.py `
  --policy gp --contract-version dpdp-execution-commitment-v3 `
  --instance-directory gp_runs\dpdp_100_orders_pop100_g10_seed42_r06\data\train `
  --data-directory third_party\huawei-xingtian\simulator\dpdp_competition\benchmark `
  --seed 0 --wall-seconds 3660 --max-simulation-seconds 604800 `
  --output docs\analysis\pop100_runtime_audit_20261120_124804\profiled_rollout_9dbeaa48 `
  --stage-trace docs\analysis\pop100_runtime_audit_20261120_124804\profiled_rollout_9dbeaa48.jsonl `
  --stage-partition train `
  --tree gp_runs\dpdp_100_orders_pop100_g10_seed42_r06\trees\evolved_g01_m33_9dbeaa48f7f8.json `
  --decision-progress
```

Not recorded: CPU/RAM/OS build/load/disk metrics, parent memory, per-capacity/LIFO timings, independent auditor/verifier split, cProfile, exact Pop10 total elapsed, and full per-function CPU time. All source/data/protocol/run/generation/score/cache/baseline/decision-count artifacts needed for this audit are present. No simulation or code change occurred.

## Artifact references

- Run: `D:\LA\dvrpsim\gp_runs\dpdp_100_orders_pop100_g10_seed42_r06`
- Protocol: `D:\LA\dvrpsim\gp_runs\dpdp_100_orders_pop100_g10_seed42_r06\protocol.json` and `protocol.sha256`
- Data/split: `temporal_split_manifest.json`, `data\train`, `data\validation`, `data\test`
- Training: `official_training\g0.json`–`g9.json`, `resume_checkpoint.json`, `training_result.json`, `selection_decision.json`
- Rollouts/cache: `rollouts\`, `cache\`, `imported_cache_manifest.json`
- This report folder: `docs\analysis\pop100_runtime_audit_20261120_124804`

## Appendix A. Four reused G0 feasibility-gate trees

These are the first four unique canonical hashes in member-index order. The complete 100-tree G0 population is preserved in `g0_population_manifest.json`; these four full Train rollouts were completed in the prior feasibility run and reused from verified cache in r06.

| Member | Hash | Train J | Wall s | Decision mean / median / P95 / max (s) | Peak child memory |
|---:|---|---:|---:|---|---:|
| 0 | `9cc61c31f89b7b777ad4c19d2953599c8d07d5973f4ef3f7446e82d76ad89795` | 142,068.2667 | 3.7396 | 0.011152 / 0.006221 / 0.029002 / 0.103701 | 252,096,512 B |
| 1 | `9527ad489cea774c176ee5076caacd07b5b2acd2a66b1c33cc9ce934d89092f8` | 15,726,485.3311 | 33.7994 | 0.072951 / 0.010277 / 0.341563 / 5.019794 | 251,301,888 B |
| 2 | `259210bfa968e0666a7c8493ab1dbe17f6e72bc24f0ea42d75aa9ff20440017b` | 28,246,174.5400 | 46.1185 | 0.078257 / 0.009926 / 0.164387 / 6.343887 | 251,236,352 B |
| 3 | `278488f6bf3ccc2074c4c6dbb10178c1eb8acd30fde6419768797a5e10467388` | 1,005,508.5156 | 4.9103 | 0.018542 / 0.008966 / 0.091660 / 0.253091 | 251,400,192 B |

Expressions:

- **G0 member 0:** `((delta_tardiness_seconds + delta_distance_km) + (delta_distance_km + delta_tardiness_seconds))`
- **G0 member 1:** `(((delta_waiting_seconds - delta_tardiness_seconds) + (new_order_slack_seconds * delta_waiting_seconds)) / ((-0.486 + min_residual_capacity) + (delta_distance_km * delta_tardiness_seconds)))`
- **G0 member 2:** `((((new_order_slack_seconds + delta_waiting_seconds) - (delta_tardiness_seconds - delta_distance_km)) + ((new_order_slack_seconds - min_residual_capacity) - (delta_distance_km - delta_distance_km))) * (((min_residual_capacity * -0.741) / (new_order_slack_seconds / delta_tardiness_seconds)) * ((new_order_slack_seconds * -0.402) - (-1.447 - delta_distance_km))))`
- **G0 member 3:** `((new_order_slack_seconds / new_order_slack_seconds) - (delta_distance_km + min_residual_capacity))`
