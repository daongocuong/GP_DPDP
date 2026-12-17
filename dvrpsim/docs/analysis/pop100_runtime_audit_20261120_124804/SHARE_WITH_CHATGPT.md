# Self-contained handoff: Pop100 runtime audit, Instance 9

## Scope, provenance and outcome

Read-only review of `D:\LA\dvrpsim\gp_runs\dpdp_100_orders_pop100_g10_seed42_r06`. No training, validation, Test, VNSME, replay, rollout, profiling, benchmark, test suite or code/config change was performed during this audit. Only a new analysis folder and ZIP were created.

Run COMPLETE: 100 original orders, 175 items, 5 vehicles; population100; G0–G9; GP seed42; simulator seed0. Trainer elapsed 11,096.426s (3h04m56.426s), derived active start 2026-11-20 00:48:54.343Z, end03:53:50.769Z. Freeze was00:34:46.433Z; comparative report timestamp04:17:02.927Z. Freeze-to-report≈3h42m, explaining “about four hours.” Historical VNSME wall2,735.328s was reused, excluded from this run.

Protocol SHA-256 `a55ca508ace59492f998aa2e56d7cf689c8373105ad042259f1ea6b846a78d86`; evolution fingerprint `44ddbfd96a8575728ae32e1427a640fca6b63f1a2146fdfe7b9b4a4196be7750`. Run Git revision `0115fb423af2180dde130c20b90f3049bf96c047`; current branch/HEAD `complete-gp-dpdp` / `029ea03c9c3fc670abb6567292b67c5b2e4db1b2`. Worktree has unrelated RMDP/SDDP deletions and an untracked Pop100 runner. All20 pinned source file hashes match; runner hash matches checkpoint orchestration hash. Python3.14.4 AMD64, dvrpsim0.0.1, SimPy4.1.2. CPU/RAM/OS build/storage/load not recorded. One serial worker is inferred from code.

## Dataset and split

Original source `instance_9/100_1.csv`; `source_not_subset=true`, smallest instance ID with exactly100 original orders. Network/active factories154/17; vehicles5 capacity15. Release span578–86,290 seconds (85,712s), slot600s. Split thresholds: Train `[578,52005.20)`, Validation `[52005.20,69147.60)`, Test `[69147.60,86290]`. Requested 60/20/20 by release span results in actual **55/20/25 orders**, with timestamp ties kept together, fleet reset, no partition carryover.

| Partition | Orders | Items | Groups/lots | Occupied slots | Max orders in slot | Release range |
|---|---:|---:|---:|---:|---:|---|
| Train | 55 | 91 | 55 | 42 | 3 | 00:09:38–14:20:18 |
| Validation | 20 | 50 | 21 | 15 | 2 | 14:28:12–18:57:55 |
| Test | 25 | 34 | 25 | 16 | 3 | 19:20:14–23:58:10 |

Total101 groups. One 18-item Validation order splits next-fit into15+3; other orders are one group; items indivisible. Same-second concurrency max1; 72 occupied 10-minute slots have47 with one order,22 with two,3 with three. Simulation continues on outstanding work after releases; periodic updater every600 simulated seconds; horizon604,800s.

## Locked configuration

Elitism1, tournament3, crossover0.8, mutation0.3; ramped full/grow target depths2/3/4, max depth5/nodes63; primitives `+ - * /`; features `delta_distance_km`, `delta_tardiness_seconds`, `delta_waiting_seconds`, `new_order_slack_seconds`, `min_residual_capacity`. Fitness is min raw independently verified Train J. Validation after G9: top5 unique valid canonical trees ordered Train J/nodes/canonical; final selection minimum Validation J, then Train J/nodes/canonical. Timeouts: decision600s, rollout3600s, runner guard3660s; invalid/timeout J=null, excluded, no retry by hash. VNSME Test only, verified baseline reused. Protected division returns numerator for denominator abs≤1e-9; tree values saturate at1e12; nonfinite invalidates rollout.

## Training counts and generation results

Train1000 member requests: 758 new rollouts; 57 verified cross-run cache hits;185 within-run hits; 242 total hits.815 distinct Train hashes included in run/imported results; imported cache461 entries,57 used. Recovered0, invalid0, timeout0, retries0. Every generation100/100 valid. Five Validation and one GP Test fresh rollouts. All764 fresh GP rollouts passed feasibility and matched independent objective.

| Gen | Best Train J | Mean / median | Unique / duplicate | Hit / new | Generation wall(s) |
|---|---:|---:|---:|---:|---:|
| G0 | 80,939.262 | 15,589,381.449 / 18,826,776.573 | 100 / 0 | 50 / 50 | 1,076.353 |
| G1 | 60,678.700 | 12,080,698.977 / 15,033,946.342 | 98 / 2 | 18 / 82 | 2,081.264 |
| G2 | 60,678.700 | 9,786,752.928 / 3,099,096.393 | 97 / 3 | 19 / 81 | 1,525.178 |
| G3 | 60,678.700 | 8,641,018.455 / 1,842,083.409 | 97 / 3 | 19 / 81 | 1,270.237 |
| G4 | 60,678.700 | 6,152,797.980 / 207,132.393 | 96 / 4 | 20 / 80 | 1,097.205 |
| G5 | 60,678.700 | 5,421,733.210 / 150,008.540 | 95 / 5 | 27 / 73 | 959.127 |
| G6 | 60,678.700 | 4,699,176.081 / 97,374.571 | 96 / 4 | 17 / 83 | 790.072 |
| G7 | 60,678.700 | 3,688,938.864 / 87,261.013 | 98 / 2 | 24 / 76 | 756.190 |
| G8 | 42,994.749 | 2,821,235.925 / 85,900.304 | 94 / 6 | 24 / 76 | 604.966 |
| G9 | 42,994.749 | 3,397,021.662 / 85,900.304 | 95 / 5 | 24 / 76 | 719.228 |

Best J plateaus from G1 to G7, improves29.1% at G8 and holds in G9. Genotype uniqueness stays94–100; no evidence of population-wide collapse. G0 best matches Pop50 G0. The four first distinct G0 trees are prior Gate results, reused, not re-run; each full Train result completed55 orders/91 items, feasibility PASS, independent score match. Historical rollout walls:3.740,33.799,46.119,4.910s; mean22.142s, max46.119s. 

## Runtime and workload

Fresh Train child wall sum10,081.722s, mean13.300, median4.028, nearest-rank P95 39.416, max53.243 (n758). Evaluator wall10,567.811s; wrapper difference486.089s is not split into verifier/audit components. Validation child wall12.564s (n5), GP Test2.483s (n1). Actual child wall for Train+Val+Test10,096.769s; evaluator wall10,583.988s. Generation timer sum10,879.818s overlaps these figures.

Train decisions208,753, END timer sum8,419.462s; mean40.332ms, median7.340ms, P95 50.877ms, max8.113s. Examined20,940,490 candidate pairs; feasibility rejected18,999,213 (90.73%);1,941,277 feasible candidates scored. Insertion profile: policy inclusive7,677.796s; candidate feasibility5,818.798s; forecast682.246s, including nested schedule prediction563.243 and metric accounting114.841; feature extraction166.257; GP scoring30.539 (≈15.7µs/scored candidate); route copy120.199; enumeration residual38.552; grouping67.189; snapshot232.203; route update residual521.814. Timers overlap/nest; do not add. Detailed capacity/LIFO timers were disabled in official runs.

Run size≈10.306GB/10,492 files; Train subtree≈10.273GB; JSONL≈8.855GB, JSON≈1.377GB, `.log`≈73MB. Train stage trace384.61MiB;835,012 START/END/PROGRESS event records. Writer flushes and fsyncs each trace record; largest decision trace≈26.9MB. I/O volume is measured; I/O as dominant wall bottleneck is a hypothesis only.

## Pop10 / Pop50 / Pop100

| Pop | Requests | Fresh Train | Hits | Fresh Train wall / median | Overall elapsed | Best Train J | Val J | GP Test J |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 100 | 64 official +4 prior Gate | 36 | 646.352s /3.149s | unavailable | 69,188.496 | 325,420.644 | 9,765.889 |
| 50 | 500 |393 |107 (11 cross,96 within) |3,995.349s /4.069s |4,357.434s |42,490.962 |24,221.113 |6,793.302 |
| 100 |1,000 |758 |242 (57 cross,185 within) |10,081.722s /4.028s |11,096.426s |42,994.749 |14,190.616 |72.720 |

Pop10 folder's68 Train summaries include4 old Gate rollouts +64 fresh training results; member trace shows36 hits/64 misses. Do not count68 as official fresh training. Pop10 total elapsed missing. Pop50→100 elapsed ratio2.546 and fresh Train wall ratio2.523; hardware/load missing so this is descriptive, not causal. P100 vs P50: Train best1.19% worse, Validation J41.4% lower, Test J98.9% lower. Raw J spans partitions of different sizes and release windows, so does not alone demonstrate overfitting. Test ran after selection was frozen.

Selected GP tree hash `47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef`; first G8 member5;23 nodes/depth5; all five features; Train J42,994.7489; Validation J14,190.6156; Test J72.72. Expression:

```text
(((delta_tardiness_seconds * delta_tardiness_seconds) - (new_order_slack_seconds + min_residual_capacity)) - ((new_order_slack_seconds + (0.783 - (delta_tardiness_seconds + delta_tardiness_seconds))) / (((delta_tardiness_seconds - delta_waiting_seconds) * min_residual_capacity) - delta_distance_km)))
```

Test: distance363.6km, tardiness0, late0, feasibility PASS, independent match. VNSME Test baseline J32.82, distance164.1km, tardiness0, late0, PASS; reused verified, historical wall2,735.328s. GP is39.90 J (121.6%) higher than VNSME. Score formula: `J = total_distance_km / 5 + total_tardiness_seconds × 10000 / 3600`.

## Code flow, complexity and evidence classification

Trainer `run_main` verifies protocol/checkpoint/source and handles each member serially through the cache/evaluator. A cache miss launches one supervised Python child for one rollout. In child, synchronous SimPy decision callback calls insertion policy. It groups observed order items next-fit under capacity15, iterates unadmitted groups, vehicles, pickup/delivery positions, checks feasibility before candidate forecast/feature/GP score, and retains a current best under deterministic `(rank,vehicle,pickup index,delivery index)` tie-break. Candidate iterator is lazy; it does not materialize/sort every candidate. After a group is committed, working plans update before the next group. J is computed only after completion and independently verified/audited outside the candidate loop. No subprocess per decision/candidate.

A mutable suffix with n future visits has up to `(n+1)(n+2)/2` pickup-before-delivery pairs per vehicle if no first visit locked, or `n(n+1)/2` with a locked first visit. Total complexity is workload-dependent: `sum rollouts → decisions → groups → vehicles × O(route_length²) × (fleet-wide feasibility + feasible fleet forecast + features + tree-size S score)`. Observed counts, not a linear-in-orders assumption, are the valid evidence.

Exact code line references: runner `gp_dpdp_100_pop100_runner.py:1746–1822,1861–1885,1923–2005`; rollout/cache `gp_dpdp_100_feasibility.py:591–714`; group/candidate/policy `dpdp_insertion.py:37–67,242–396`; feasibility `dpdp_feasibility.py:56–243`; schedule `dpdp_schedule.py:12–92`; GP scoring `dpdp_gp.py:136–179`; commitment `dpdp_contract.py:90–183`; callback/trace/fsync `run_dpdp_insertion.py:79–93,151–205,243–247,397–448`; objective `verify_dpdp_score.py:83–199`; updater/model loop `src/dvrpsim/utils/updaters.py:7–32`, `src/dvrpsim/model.py:265–329`. Selected literal excerpts follow.

### Member evaluation/checkpoint

```python
1771: for member in range(member_start,POPULATION_SIZE):
1772:     tree=population[member]
1773:     saved=save_tree_artifact(run_dir,generation,member,tree)
1774:     digest=tree_hash(tree)
1775:     cache=exp._load_cache(run_dir,'train',state['protocol_sha256'])['entries']
1776:     entry=cache.get(digest)
1780:     summary=exp.evaluate_cached(run_dir,'train',tree,
1781:         f'official_g{generation}_m{member:02d}_train')
1811: ensure_trace_event(run_dir/'official_training'/'training_trace.jsonl',
1812:     dict(event='TRAIN_MEMBER',**row))
1813: state['generation_member_rows']=rows
1814: state['next_member']=member+1
1819: exp.write_replace(checkpoint,state)
```

### Cache validation

```python
692: def evaluate_cached(run_dir, partition, tree, run_id):
694:     cache = _load_cache(run_dir, partition, protocol['protocol_sha256'])
695:     digest = tree_hash(tree)
696:     entry = cache['entries'].get(digest)
701:         summary = read_json(path)
702:         if (summary.get('tree_sha256') != digest
703:                 or summary.get('protocol_sha256') != protocol['protocol_sha256']
704:                 or summary.get('J') != entry.get('J')
705:                 or summary.get('status') != entry.get('status')):
706:             raise ValueError('cache hit provenance or score mismatch')
707:         return dict(summary, cache_hit=True)
708:     summary = run_rollout(run_dir, policy='gp', partition=partition,
709:                           tree=tree, run_id=run_id)
```

### Candidate generation checks feasibility before expensive work

```python
242: def candidates(snapshot, plans, group, admitted, before, stats, profile_feasibility=True,
244:     """Enumerate every pair of separate pickup/delivery visits in mutable suffix.
246:     Every enumerated candidate is checked BEFORE forecast/scoring or enforcement.
250:     pickup = Visit(group.pickup, pickups=group.items)
251:     delivery = Visit(group.delivery, deliveries=group.items[::-1])
254:     for vehicle in sorted(plans):
255:         old = plans[vehicle].future
256:         for p in range(first, len(old) + 1):
258:             with_pickup = old[:p] + (pickup,) + old[p:]
259:             for d in range(p + 1, len(with_pickup) + 1):
264:                 new = replace(plans[vehicle], future=with_pickup[:d]+(delivery,)+with_pickup[d:])
266:                 report = snapshot.check(candidate_plans, admitted | set(group.items), stats,
269:                 if not report.valid:
270:                     stats['rejected'] += 1
271:                     continue
273:                 forecast = snapshot.forecast(candidate_plans)
275:                 features = candidate_features(snapshot, candidate_plans, forecast,
```

### Bottleneck and missing data

**Measured:** candidate feasibility is the dominant named inner-loop timer; 5,818.8s on20.94M pairs. Forecast next at682.2s; tree scoring30.5s. **Inferred from source:** full fleet route feasibility and forecast per candidate; commitment/guard checks repeat route validation after choice; group scans revisit already-admitted groups. **Hypothesis:** per-event fsync and large JSONL volume may add I/O time; no disk latency exists. **Missing:** CPU/RAM/OS build/load/disk, parent memory, per-capacity/LIFO timing, verifier/audit split, cProfile and reliable Pop10 end-to-end elapsed.

One manual diagnostic is proposed but not run: cProfile one full Train rollout with the slowest existing tree `evolved_g01_m33_9dbeaa48f7f8.json` (observed53.243s), to a new audit subfolder, omitting `--no-feasibility-profile`. cProfile may increase runtime; direct child lacks official Job Object wrapper and independent audit, so its J is not official. Command (run from `D:\LA\dvrpsim`; output must not already exist):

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

The four reused Gate trees (all full Train rollouts, all valid and independent-score matched): M0 hash `9cc61c31f89b7b777ad4c19d2953599c8d07d5973f4ef3f7446e82d76ad89795`, J142,068.267, wall3.740s, 128 decisions/1,402 candidate scores; expression `((delta_tardiness_seconds + delta_distance_km) + (delta_distance_km + delta_tardiness_seconds))`. M1 hash `9527ad489cea774c176ee5076caacd07b5b2acd2a66b1c33cc9ce934d89092f8`, J15,726,485.331, wall33.799s, 425/3,534; expression `(((delta_waiting_seconds - delta_tardiness_seconds) + (new_order_slack_seconds * delta_waiting_seconds)) / ((-0.486 + min_residual_capacity) + (delta_distance_km * delta_tardiness_seconds))`. M2 hash `259210bfa968e0666a7c8493ab1dbe17f6e72bc24f0ea42d75aa9ff20440017b`, J28,246,174.54, wall46.119s, 550/4,815; expression `((((new_order_slack_seconds + delta_waiting_seconds) - (delta_tardiness_seconds - delta_distance_km)) + ((new_order_slack_seconds - min_residual_capacity) - (delta_distance_km - delta_distance_km))) * (((min_residual_capacity * -0.741) / (new_order_slack_seconds / delta_tardiness_seconds)) * ((new_order_slack_seconds * -0.402) - (-1.447 - delta_distance_km))))`. M3 hash `278488f6bf3ccc2074c4c6dbb10178c1eb8acd30fde6419768797a5e10467388`, J1,005,508.516, wall4.910s, 143/1,994; expression `((new_order_slack_seconds / new_order_slack_seconds) - (delta_distance_km + min_residual_capacity))`.

Artifacts: `REPORT.md`, `CODE_EXCERPTS.md`, `TIMING.csv`, `COUNTS.csv`, this file; protocol hash above. All GP run/source/data/split/cache/generation/score/baseline and decision count artifacts required for audit are available, except the host and per-function measurements listed as missing.