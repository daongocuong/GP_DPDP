# I49 Native E1/E2 optimization study

This branch evaluates native `Graph.batch` profiling (E1) and the exact distinct-vehicle port-capacity proof (E2-A) for the FixedM20 I49, seed 42, F4 workload. The training run, its ledger, RNG state, and checkpoint were not used as writable inputs.

## Results at a glance

- E2-A passed exact candidate and group-output differential checks on all 18 saved snapshots.
- Release snapshot benchmark: median speedup is 115.01x for the 15 category-C snapshots, 1.06x for the two category-A snapshots, and 0.94x for the one category-B snapshot. Category labels come from the original G0 ledger export.
- Eight of the nine snapshots taking at least 0.1 s in E0 received a large speedup. P38 group 611 remained about 1.4% slower because its route/port state did not satisfy the proof.
- P41 groups 1357–1360 improved 535.30x–570.50x. The winning candidate, candidate order, F4 values, scores, and group result remained exact.
- The two complete category-A rollouts replayed with identical decision signature, J, and PASS audit. Full rollout measurements include Python and simulator work, so the batch-level improvement does not imply the same whole-rollout speedup.
- All 17 category-C E2-A rollout replays reached the 300-second diagnostic cap. They are recorded as right-censored, with no completed runtime inferred.
- E2-B and E2-C remain disabled and unproven.

See [final_report.md](final_report.md), [bottleneck_analysis.md](bottleneck_analysis.md), [correctness_argument.md](correctness_argument.md), and the CSV files in `benchmark/` and `parity_tests/`.

## Reproduction

Use the commands in [reproduction_commands.ps1](reproduction_commands.ps1) from an isolated Windows workspace. The scripts expect the FixedM20 checkout, Train75 data, Python 3.13.17, and MSVC toolset recorded in `baseline_manifest.json`. Snapshot fixtures contain captured Graph.batch inputs and do not contain the dataset or ledger.

## Scope

E0 is the release build of FixedM20. E1 is a separately built profiling-only binary. E2-A is separately built with exact distinct-vehicle counting. No Test25 rows were read, no training generation was run, and no binary or ledger is committed.
