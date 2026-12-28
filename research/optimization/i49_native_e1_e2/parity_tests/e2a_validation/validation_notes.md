# E2-A validation notes

## Safety condition

For a factory `f`, let `B_f` be the number of distinct vehicles whose current (still active or waiting) visit or future route visits `f`. A single vehicle executes one sequential route, so it cannot occupy two ports at once and cannot overlap its own visits. If `B_f` is at most the port capacity `c_f`, no two visiting vehicles can be forced to queue at `f`, even when they arrive simultaneously.

For a candidate assigned to vehicle `v`, the candidate changes the count only at its pickup and delivery factories. The exact addition is zero where `v` already has a current or future visit; otherwise it is one. If pickup and delivery share a factory, the visitor is counted once, while the existing same-factory guard still disables segments. E2-A permits the segment forecast only when the post-insertion distinct-vehicle count is at most capacity at every factory and all existing route-length and internal segment guards pass. All uncertain cases go through the general FCFS forecast.

Under this condition there is no port-capacity queue in either the existing forecast or the candidate forecast. The modified vehicle's travel and service time may change, but no other vehicle's service can be delayed or shifted by a port conflict. This is a sufficient condition for the unchanged-route reuse assumed by segments in the current simulator model. It does not claim correctness when a queue exists, and it does not depend on arrival order or a tie tolerance.

## Differential suite

`differential_cases.json` contains ten named edge cases and 64 randomized cases generated with seed `20261228`. The E0 and E2-A capture builds receive identical Graph.batch arguments and the same fixed S/R trees. `native_results_E0.json.gz` and `native_results_E2A.json.gz` retain candidate records and group outputs; `differential_summary.csv` is the compact audit trail.

The suite covers repeated factory visits, vehicles below/equal/above port capacity, simultaneous arrivals, current service and waiting, route insertion that changes factory order, actual baseline port waiting, same-factory pickup/delivery, and a short-route fallback. It compares candidate order and insertion indices, feasibility counts, exact F4 rows, S scores (also self-checked against the GP expression evaluator), per-vehicle finalists, R scores, R ranking, and the selected synthetic insertion. Result: **74/74 PASS, 0 mismatch**. The named restored-path cases account for 2,170 candidate evaluations that E0 did not accelerate and E2-A did accelerate. Contended cases remain on the general forecast and still match E0 exactly.

The synthetic R-score/ranking check derives the registered F4 R inputs for each per-vehicle S finalist from the forecast result. Whole-rollout differential tests independently verify the actual policy ranking and insertion decision via decision-signature SHA-256, plus delivery completion time, distance, tardiness, J and independent audit.

This is targeted differential evidence, not exhaustive enumeration of all routes and times. The mathematical condition above supplies the sufficient-condition argument; parity remains limited to the inputs tested by the fixed and randomized suite and the completed rollout matrix.
