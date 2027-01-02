# Root cause analysis: I49 seed 44 F4_BLOCKING timeouts

## Evidence from the exact SQLite identities

- P38 `da19829566f90727fd4c943939e79d4df0df7d3830c124737abcf4070eb89142` / pair `ad6ecdb59dd14d959f5834d28a4460207be84a490dae7756af0a12eade7ea244`: prior attempts failed with `TimeoutError` at 8715.5s, 7205.9s, and 7212.5s. A no-hard-timeout diagnostic completed in 15457.894s (4.29h), evaluated 111,115,730 candidate sequences, ran 228,300 route evaluations, and passed independent audit.
- P86 `c89f9dd2e3b067bec9be263fc53e77bff7f596ceaa5c6098bc35cb454c442ad1` / pair `d4bf7b2f94124baa7efd90978ded8543f5f76a8dc7cd6eddefd0e61590f7ce20`: prior attempts failed at 12685.8s, 7201.2s, and 7202.4s. Its no-hard-timeout diagnostic completed in 8700.388s (2.42h), evaluated 109,212,417 candidate sequences, ran 228,300 route evaluations, and passed independent audit.
- The old policy was a 7,200 second hard wall timeout. Both valid, audited rollouts exceeded it; the timeout killed still-working evaluations. There was no timeout fitness or retry with the same condition after recovery.

## Exact ASTs extracted from SQLite

P38 and P86 use these exact stored trees (prefix form):

- P38 S: `(+ (+ delta_waiting_seconds 0.375) (- (/ 0.764 1.962) buffer_loss_slots))`
- P38 R: `(- new_pickup_load_fraction delta_waiting_seconds)`
- P86 S: `(* (* min_residual_capacity old_late_order_count) (+ max_old_push_slots min_residual_capacity))`
- P86 R: `(* (* (/ (- route_remaining_distance_km delta_waiting_seconds) (/ current_load_fraction -0.46)) (- (/ min_residual_capacity delta_tardiness_seconds) (* -0.228 min_residual_capacity))) (/ (/ (+ new_order_slack_seconds route_stop_count) (- 1.559 min_residual_capacity)) (- (/ delta_tardiness_seconds 0.518) (+ min_residual_capacity delta_waiting_seconds))))`

The evaluation and pair hashes are listed above; the exact tree hashes are in `audit_summary.json`.

## Runtime cause

The primary measured cost is the persisted feature extraction wrapper stage: P38 spent 15414.414s of 15457.894s (99.72%), and P86 spent 8651.421s of 8700.388s (99.44%). This wrapper includes route encoding and native `graph.batch` feature work; the local profiler does not split those sub-operations reliably. Historical G0 unique rollouts spent 88.16% of summed rollout time in that stage; historical pre-recovery G1 unique rollouts spent 93.07%.

The high-end candidate workload is large: P38 generated 111,115,730 sequencing candidates and P86 109,212,417. Historical G1 unique rollout median was 1,772,743, so these were about 62.7x and 61.6x that median. They still completed all 106 decisions over 63,600 simulation seconds.

Route concentration magnifies insertion work. P38 last route snapshot: 100 xe; mean/p95/max stops 35.57/52/572; max unfinished orders 282; busiest vehicles included V_1 (572 stops, 282 unfinished orders), V_100 (453, 229), and V_10 (417, 212). P86: 100 xe; mean/p95/max stops 31.7/58/789; max unfinished orders 403; V_96 had 789 stops and 403 unfinished orders. Candidate group snapshots sometimes stayed unchanged for 60-90 seconds while the worker consumed about one core; then group/candidate counters advanced. One worker thread was Running while the other waited, and RSS stayed around 82-86 MB. This is a slow native batch / candidate group, not evidence of a deadlock or simulator loop.

## What telemetry can and cannot establish

- Exact `candidate_count`, sequencing/routing evaluation counts, feature extraction seconds, wall time, route workload snapshots, and native binary hashes are retained.
- The native binary exposes `native_batch_active` snapshots but does not expose per-candidate accelerated/fallback counts or fallback reasons. The binary source matching its build hash was not present locally, so no fallback percentage or cause is inferred.
- Candidate generation, feasibility, forecast, and S/R tree evaluation are not separately accumulated in the persisted rollout diagnostics. `candidate_source_wall_seconds` in progress JSON is a snapshot value, not a run total. These timings are marked unavailable in `runtime_breakdown.csv`.

## Conclusion

The observed failure is a too-short hard wall timeout applied to exceptionally expensive but progressing rollouts. Route concentration and a 109-111 million candidate search account for the real cost; the feature extraction wrapper accounts for nearly all measured wall time. No evidence supports an infinite loop, deadlock, or fallback as the root cause. The safe recovery was to remove the hard timeout, monitor progress externally, let both exact-key rollouts finish, and accept their fitness only after the normal independent audit passed.

