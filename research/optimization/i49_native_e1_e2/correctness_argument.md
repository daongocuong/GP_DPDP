# Correctness argument and parity evidence

## E2-A safety condition

At a factory with capacity `c`, if at most `c` distinct vehicles can visit during the forecast and each vehicle follows one sequential route, visits by different vehicles cannot exceed the number of available ports. A vehicle cannot overlap its own visits because the simulator processes its route sequentially. Therefore no queue caused by port capacity can form at that factory. E2-A only uses the segment calculation when this condition holds at every factory after adding the candidate pickup and delivery visits.

The count includes a vehicle's current visit and all its existing future visits. Repeated visits by the same vehicle count once. A candidate adds a vehicle at a factory only if that vehicle did not already visit it. Pickup and delivery at the same factory add that candidate vehicle at most once. Existing visitors on all other vehicles remain in the count. If any capacity bound fails, route length is below the existing threshold, pickup and delivery are the same factory, or another existing guard fails, the baseline forecast path is used.

This argument is limited to the no-port-queue case. It does not establish a per-vehicle shortcut when a queue exists; E2-B and E2-C remain disabled.

## Differential tests

`parity_tests/parity_summary.csv` compares the exact baseline capture against the E2-A capture build on 18 saved snapshots. It checked candidate order and insertion indexes, feasibility/rejection counts, every captured F4 feature row and S score, winner and group output. Result: 18 PASS, 0 FAIL. Accelerated-bit changes are expected; semantic output did not change.

The fixtures cover P12 groups 667–669 and 720–722; P41 groups 1356–1360; P42 groups 1467–1469; P38 group 611; P15 group 300; and P66/P71 group 1357. The fixture includes the Graph.batch inputs, graph configuration, tree ASTs, and baseline candidate outputs needed for deterministic replay.

Full-rollout comparisons were run for P66 and P71, both category A. Each E0 and E2-A rollout has the same saved decision-signature SHA-256 and recalculated J; both audits passed. The historical ledger signature also matches. No full-rollout parity claim is made for category-C individuals because the E0 rollout did not complete. Their captured groups were compared exactly instead.

## Uncovered cases

The 18 snapshots exercise short and long routes, capacity-bound cases, baseline fast-path cases, and cases where E2-A restores acceleration. These captured groups have distinct pickup and delivery factories; they do not directly exercise the same-factory guard. They also do not form a controlled matrix for simultaneous arrivals, locked/current service, >1,000-stop routes, coalescing changes, ties, or a deliberately induced cross-vehicle port queue. Those targeted edge cases remain unverified. Candidate-level differential evidence is exact on the captured cases; broader proof follows from the capacity argument above, not from exhaustive sample coverage.
