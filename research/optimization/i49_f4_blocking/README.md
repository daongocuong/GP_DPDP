# I49 seed 42 F4_BLOCKING evaluation

This branch evaluates F4_BLOCKING on saved GP trees only. It does not evolve a population or open the training ledger/checkpoint.

## Fixed inputs

- Base: `ab10cebcbdbffd18003408173f8f51dc36bb5dd9`.
- The F4_BLOCKING patch used for this run is copied under `source_diff/`, with its SHA-256 recorded under `builds/`.
- Twenty unique ordered pairs: the 17 G0 positions recorded as failed at 3,600 seconds, plus P17, P54, and P86. P42 is first; P12, P38, and P41 were already in the 17.
- The original ledger eval key and the deterministic replay eval key are stored separately in `priority_cases.csv`.
- Train75, instance 49, GP seed 42, simulator seed 0, 12 concurrent worker processes, and a 7,200 second external timeout per rollout.

## Build and parity

`builds/F4_BLOCKING_capture.json` records the MSVC capture build used only for snapshot differential checking. `builds/F4_BLOCKING_release.json` records the release binary used for timing; PROFILE and CAPTURE are both off.

The replay gate compares the saved E2-A snapshot baseline with F4_BLOCKING for result tuple, candidate order/identity, feasibility, feature values, and candidate score. The `used_segments` field is an execution-path marker and is reported separately; it is expected to change when the optimization is active.

## Reproduction

From the repository root in the pinned Python environment:

```powershell
cmd /d /c research\optimization\i49_f4_blocking\scripts\build_native_windows.cmd capture
python -B research\optimization\i49_f4_blocking\scripts\run_snapshot_parity.py --native-dir D:\LA\opt49_f4_blocking\dvrpsim
cmd /d /c research\optimization\i49_f4_blocking\scripts\build_native_windows.cmd release
python -B research\optimization\i49_f4_blocking\scripts\write_build_manifest.py --mode release --runtime D:\LA\opt49_f4_blocking\dvrpsim --output research\optimization\i49_f4_blocking\builds\F4_BLOCKING_release.json
python -B research\optimization\i49_f4_blocking\scripts\preflight_runtime.py --runtime D:\LA\opt49_f4_blocking\dvrpsim --source-root D:\LA\GP-DPDP\GP-DPDP_F4_FixedM20\dvrpsim --data-root D:\LA\datasets\huawei-xingtian\benchmark --output research\optimization\i49_f4_blocking\builds\preflight.json
.\research\optimization\i49_f4_blocking\reproduction_commands.ps1
```

The PowerShell driver starts the cooldown monitor after the scheduler publishes active progress. It runs the scheduler with a maximum of 12 workers and a 7,200 second per-rollout wall timeout, then checks saved outputs, compares available historical results, and writes the summary. Each completed result is atomically written under `benchmark/F4_BLOCKING/results/`; per-case logs and last completed batch progress are beside it. Existing PASS rows are skipped when resuming. Incomplete cases are not retried unless `--retry-incomplete` is explicitly supplied.

## Files

- `priority_cases.csv`, `priority_cases.json`: verified selection and tree hashes.
- `builds/`: compiler, ABI, macro, binary and input manifests.
- `parity_tests/`: snapshot-level parity results.
- `benchmark/F4_BLOCKING/`: rollout results, scheduler progress, and worker logs.
- `benchmark/rollout_results.csv`, `benchmark/summary.json`: per-rollout metrics, observed and cooldown-adjusted runtime summaries.
- `benchmark/rollout_parity.csv`, `benchmark/rollout_parity_summary.json`: comparisons with saved completed E0/E2-A rollouts. Matching outputs are compared by tree identity, J, distance, tardiness, late-order count, audit, and decision signature.
- `benchmark/result_integrity.json`: result-to-manifest integrity audit.
- `benchmark/F4_BLOCKING/cooldown_events.jsonl`: actual suspend/resume times and worker PIDs.
- `final_report.md`: current conclusion and per-case table.
- `reproduction_commands.ps1`: launches the 12-worker scheduler with the 30-minute/3-minute cooldown monitor, then verifies and summarizes completed outputs.

## Cross-instance extension (I41/I57)

After the I49 slow-case set completed, the same F4_BLOCKING release build replayed the requested saved trees on I41 and I57. All eight cases completed and passed integrity and independent audit checks. The scheduler limit was 12; with eight total cases, no more than eight rollout workers could be active.

- Detailed report: `benchmark/cross_instance/final_report.md`.
- Per-rollout metrics: `benchmark/cross_instance/rollout_results.csv` and `results/I*.json`.
- Exact E0/E2-A comparison: `benchmark/cross_instance/historical_parity.csv`; all eight available completed E0 references match semantically. E2-A references for these cases are incomplete or absent.
- Scheduler and CPU cooldown history: `progress.json`, `progress/*.json`, `logs/*.log`, and `cooldown_events.jsonl`. Two 180-second cooldowns were recorded, with no resume errors.
- `result_integrity.json` validates case/tree hashes, Train75 partitions, native binary hashes, objective values, audit status, and worker/timeout settings.
- Rebuild the report artifacts without running rollouts: `python -B research/optimization/i49_f4_blocking/scripts/summarize_cross_instance.py --experiment-dir research/optimization/i49_f4_blocking --historical-root D:\LA\opt49\research\optimization\i49_native_e1_e2\benchmark\full_rollout`.

The requested future full-seed I49 configuration is recorded in `target_training_config.json` and rendered in `final_report.md`. It is a target specification, not a training run; checkpoint-per-individual behavior is not validated by these replay benchmarks.

Historical E0 runtime ratios are contextual only. The old benchmark used a 16-worker pool and concurrent load; no official full-rollout speedup is claimed. The targeted cases are not a representative sample for estimating a full seed or Pop100 x Gen10.

## Completed run notes

- All 20 selected rollouts completed and passed their independent audit. The 7,200 second timeout was never reached.
- The benchmark ran with a maximum of 12 worker processes. One 180 second cooldown occurred at about 30 minutes; 7 active worker processes were suspended and resumed without a restart.
- Observed wall runtimes include the cooldown for the affected positions. The summary also reports active runtime with the 180 second interval removed.
- Seven complete historical E0/E2-A references matched exactly for the same trees and settings. Six old references were incomplete and 27 had no saved completed result. Historical runtime ratios are contextual because the earlier pool limit was 16.
- The 20 cases were deliberately selected from slow/timeout cases and are not a representative sample for estimating full-seed runtime.

No dataset, `.pyd`, ledger, or checkpoint is part of this directory.
