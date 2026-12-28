# Recommendations

1. Keep E2-A as an opt-in research build until the remaining edge cases and category-C rollout outcomes are understood. The proof is specific to the no-queue condition and the differential suite is finite.
2. Integrate only the exact per-vehicle distinct count guard. Keep the existing fallback, route-length threshold, same-factory guard, numeric policy, candidate enumeration, and tie-breaking unchanged.
3. Do not enable E2-B or E2-C on this evidence. For any future temporal or per-vehicle shortcut, first construct a proof that covers FCFS, simultaneous arrivals, locked/current visits, and downstream effects on every global F4 field; otherwise use full forecast.
4. Before using E2-A in training, run the complete candidate/group parity suite and full rollout parity on representative long cases in the actual training binary. The 17 category-C replays all hit the 300-second diagnostic cap, so this study does not establish completed end-to-end speedup for them. Verify native-build hashes at process startup.
5. Keep a release fallback switch and log exact-capacity eligibility counts so later workloads can reveal whether the shortcut is active and where it declines.

All 17 original category-C trees were replayed end-to-end with E2-A under a 300-second external diagnostic cap, using up to 12 workers and no retry. All 17 were right-censored at the cap; none completed within the observation window. This does not establish whether they would complete before the original 3,600-second training limit. Snapshot-level speedup is large for several expensive batches, while the two completed category-A rollout parity checks remained exact.

The dominant measured E1 work is the exclusive `unchanged_others` route scan/copy loop. A follow-up E3 study should test incremental forecast reuse against this evidence, first with exact snapshot replay and full semantic parity. E3 was not implemented here.
