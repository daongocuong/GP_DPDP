# Current validation status

This status summarizes the Windows evidence used when consolidating the optimized NEW10 research implementation. It does not claim full scientific validation or readiness for every Huawei instance.

## Confirmed

- Windows x64 native builds passed with CPython 3.13.17, MSVC 19.44.35230, C++17, `/fp:strict`, and fast-math disabled.
- The native C++/Cython modules were imported and their hashes were recorded in the evaluation evidence.
- Ten fresh I17 evaluations matched the reference decisions and objective components.
- Hold differential checks and V3 normalized replay passed for the tested representative case; the evidence documents its locked-ETA scope.
- Compact GP lifecycle and checkpoint/resume completed with SQLite integrity checks.
- The 16-worker large-instance batch used the unchanged 600-second rollout limit.

## Outstanding limits

- Large-instance result: I41 6/6, I49 5/5, I57 4/5; total 15/16. I57/G1_P87 timed out at 600.819 seconds.
- The compact lifecycle exported an empty `genetic_operator_stats.csv` despite operator provenance in its ledger.
- The large-instance batch did not exercise the complete production `run_eval_batch` coordinator and GP ledger path.
- The evidence covers declared cases, not all 64 instances or long-duration training.
- Feature sets other than F4 are not covered by the optimized Windows path in this consolidation.

Detailed reports, raw logs, source fingerprints, and benchmark tables remain in the local workspace under `reports/benchmarks/new10_windows_release/`. Generated training output is not duplicated into the Git repository.
