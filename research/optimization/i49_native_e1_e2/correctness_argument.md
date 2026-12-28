# Correctness argument and parity evidence

## E2-A safety condition

At a factory with capacity `c`, if at most `c` distinct vehicles can visit during the forecast and each vehicle follows one sequential route, visits by different vehicles cannot exceed the number of available ports. A vehicle cannot overlap its own visits because the simulator processes its route sequentially. Therefore no queue caused by port capacity can form at that factory. E2-A only uses the segment calculation when this condition holds at every factory after adding the candidate pickup and delivery visits.

The count includes a vehicle's current visit and all its existing future visits. Repeated visits by the same vehicle count once. A candidate adds a vehicle at a factory only if that vehicle did not already visit it. Pickup and delivery at the same factory add that candidate vehicle at most once. Existing visitors on all other vehicles remain in the count. If any capacity bound fails, route length is below the existing threshold, pickup and delivery are the same factory, or another existing guard fails, the baseline forecast path is used.

This argument is limited to the no-port-queue case. It does not establish a per-vehicle shortcut when a queue exists; E2-B and E2-C remain disabled.

## Differential tests

`parity_tests/parity_summary.csv` compares the exact baseline capture against the E2-A capture build on 18 saved snapshots. It checked candidate order and insertion indexes, feasibility/rejection counts, every captured F4 feature row and S score, winner and group output. Result: 18 PASS, 0 FAIL. Accelerated-bit changes are expected; semantic output did not change.

The additional `parity_tests/e2a_validation/` matrix has ten named edge cases and 64 fixed-seed randomized cases (`20261228`). It covers repeated visits, vehicle/port count below/equal/above, simultaneous arrivals, current service plus waiting, changed insertion order, actual cross-vehicle port contention, same-factory pickup/delivery, and a short route. Candidate order, feasibility, all raw F4 rows, S scores, per-vehicle winner, derived R scores, R ranking and the synthetic selected insertion match exactly: 74 PASS, 0 FAIL. The tested safe repeated-visit cases restored 2,170 accelerated candidate evaluations; real contention and unsupported guards fell back and matched E0.

The fixtures cover P12 groups 667–669 and 720–722; P41 groups 1356–1360; P42 groups 1467–1469; P38 group 611; P15 group 300; and P66/P71 group 1357. The fixture includes the Graph.batch inputs, graph configuration, tree ASTs, and baseline candidate outputs needed for deterministic replay.

The inherited complete-rollout comparisons for P66 and P71, both category A, have the same E0/E2-A decision-signature SHA-256 and recalculated J; both audits passed. A new 35-case-per-build matrix is running from isolated runtime copies. Its per-rollout JSON and progress files are under `benchmark/full_rollout/`; only completed, exactly matching pairs can support a full-rollout parity claim.

## Remaining limits

The fixed and randomized synthetic routes are at most 35 stops and do not exhaust every FCFS tie arrangement, coalescing shape or very long route. Whole-rollout parity is still required for the new matrix. The proof is a sufficient-condition argument for the current single-route-per-vehicle simulator and its shared factory-port coupling, not an exhaustive proof of every native implementation path.
