# E0 vs E2-A full rollout benchmark

This directory contains the resumable comparison requested for the E2-A training-readiness decision. It uses the same I49 seed 42 G0 S/R tree pairs under both native builds on Train75 prefixes for I17, I41, I49 and I57. No training, RNG evolution, ledger access, checkpoint write, or Test25 use occurs.

## Matrix

- I17: positions 12, 41, 86, 87, 0 (5 rollouts per build).
- I41, I49, I57: positions 12, 38, 41, 42, 86, 17, 54, 87, 28, 0 (10 per build).
- E0 and E2-A run in separate phases, at most 16 rollout processes at once.
- There is no wall-clock rollout timeout. The simulator event horizon remains the 365-day guard used by the established runner.
- The population is deliberately stratified by historical I49 G0 groups A/B/C. These are controlled cross-instance replays, not new GP populations for each instance.

## Reproduction and resume

Run `reproduction_commands.ps1`. Completed JSON records are atomic and retained per variant, instance and position. Restarting the scheduler skips PASS rows, adopts live child processes, and queues missing or incomplete work. Progress and child logs are stored under each variant folder.

`full_rollout_config.json` records split hashes, tree positions, native binary hashes and measurement fields. `full_rollout_results.csv` and `full_rollout_summary.json` are generated once both phases finish; `full_rollout_report.md` states the parity and performance outcome. A missing pair is INCOMPLETE and is excluded from speedup calculations.

## Runtime and parity

Each result JSON retains the evaluator runtime, total child wall time, CPU time, peak working set, per-rollout Graph.batch/forecast counts, segment ratio, simulator finish time, distance, tardiness, J, audit result and decision-signature SHA-256. Exact whole-rollout parity requires matching completion time, distance, tardiness, late-order count, J, audit and decision signature.

The edge differential suite is in `../../parity_tests/e2a_validation/`. It separately tests candidate enumeration, feasibility, F4 rows, S/R scores, ranking, insertion, port contention and fallbacks.
