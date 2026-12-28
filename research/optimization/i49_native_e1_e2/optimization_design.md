# Optimization design

## E0 baseline

E0 is the FixedM20 `f4batch` source and its Cython companion built with the same CPython ABI, MSVC toolchain, `/O2`, `/fp:strict`, and C++17 settings as the execution environment. Fast-math is disabled. The unmodified baseline source and original runtime binary hashes are recorded in `baseline_manifest.json`; fresh E0 build hashes are in the build manifests under `profiling/builds/`.

## E1 profiling

The `F4_PROFILE` build adds timers and counters inside `f4batch.cpp` and `segments.inc`. It separates candidate checks, route construction/coalescing, `unchanged_others`, route `record`, route and feature scans, segment setup/evaluation, full simulation, heap operations, port selection, scoring, and winner selection. It records conservative independence outcomes, actual port waits, reuse outcomes, route-copy volume, and scan counts.

The `unchanged_others_s` timer is inclusive of nested route `record` time. `unchanged_others_exclusive_s` subtracts the nested record timer. These values must not be added together. `simulation_residual_s` excludes the instrumented heap/port and record counters. Timer boundaries overlap in the normal call tree; use the exclusive field or the raw non-overlapping call graph, not a sum of every column.

## E2-A exact distinct-vehicle counting

The old sufficient condition counts every existing visiting vehicle by factory and then unconditionally adds one pickup and one delivery visitor. That upper bound rejects the segment path when a candidate's vehicle already visits either factory and when pickup and delivery share a factory.

E2-A records, per vehicle, every factory in its current visit and future route only when at least one route can reach the existing 24-stop segment threshold and pickup/delivery are at different factories. Before scoring an eligible insertion, it counts a new pickup-factory visit only if that vehicle does not already visit the factory. It does the same for delivery, counting a shared pickup/delivery factory only once. It then checks each factory's exact distinct-vehicle count after this candidate against its port capacity. Existing visits on other vehicles remain counted. Short routes, same-factory insertions, `force_full`, and other ineligible inputs avoid the new per-vehicle table and retain the existing fallback behavior.

This is a proof-gated shortcut, not an assumption that a factory is independent. If the exact upper bound does not pass, the generic path remains in force. The candidate space, candidate ordering, evaluator features, scores, objective, selection, and tie-breaking are unchanged.

## E2-B and E2-C

Per-vehicle independence was not enabled. A changed candidate route can affect shared port schedules and downstream arrival times on other vehicles, which can change global distance/tardiness aggregates and features. A local proof for only the candidate vehicle is insufficient.

Temporal independence was not enabled. A sound test needs post-insertion arrival/service intervals, existing occupancy, FCFS order, simultaneous events, and propagation after a queue. The current study has not established an interval test that proves those conditions for every candidate. Any uncertain candidate must continue through the existing general forecast.
