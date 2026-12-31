# I49 F4_BLOCKING seed 42 training

This directory contains the reproducible launcher and audit/import scripts for the isolated full-seed run requested on `training/i49-f4-blocking-seed42`. The training snapshot and its SQLite ledger live outside the repository at `D:\LA\gp_runs\I49_F4_BLOCKING_seed42_M20`; the historical training ledger is not opened or modified.

## Configuration

- I49, GP seed 42, simulator seed 0, Train75 (2,250 orders, 4,796 items), 100 vehicles.
- F4, population 100, generations G0–G9, 12 Windows workers.
- F4 r04 evolution settings: depth-matched initialization/crossover, 80% crossover, 20% mixed mutation (feature/constant/subtree = 30/20/50), elitism 2, tournament 3, maximum tree depth 8 and 511 nodes per tree.
- F4_BLOCKING release build; exact-distinct, gap-check, occupancy and blocking enabled; segment-repair, incremental, profile and capture disabled.
- 7,200-second rollout guard. A 180-second CPU cooldown is recorded after each generation checkpoint.
- No Test25 scoring or selection.

## Prepare and start

Run from PowerShell:

```powershell
& 'D:\LA\opt49_f4_blocking\research\training\i49_f4_blocking_seed42\prepare_run.ps1'
& 'D:\LA\opt49_f4_blocking\research\training\i49_f4_blocking_seed42\run_training.ps1' -Mode auto -Background
```

Preparation verifies the pinned FixedM20 source file hashes, Train75 payload hash, native manifest, and both native binary digests. The launcher performs a simulator-free 12-worker preflight, imports only prior F4_BLOCKING results whose ordered S/R tree hashes and full-rollout audit match newly generated G0 trees, then starts a fresh train or exact resume. It records output in `launcher.log` and `launcher_state.json` under the run directory.

Check progress with:

```powershell
& 'D:\LA\opt49_f4_blocking\research\training\i49_f4_blocking_seed42\status.ps1'
Get-Content 'D:\LA\gp_runs\I49_F4_BLOCKING_seed42_M20\progress.csv' -Tail 5
Get-Content 'D:\LA\gp_runs\I49_F4_BLOCKING_seed42_M20\cooldown_events.jsonl' -Tail 4
```

`-Mode auto` resumes an existing `F4_seed42` checkpoint. Completed rollout fitnesses are committed to the new SQLite ledger as each rollout finishes; the population and RNG checkpoint is committed after every generation, before the cooldown. If the process is interrupted during a cooldown, resume completes that pending 180-second cooldown before continuing.

## Reused results

`import_replays.py` checks the pinned F4_BLOCKING result-integrity report, source result rows, native hashes, Train75 hash, initial vehicle locations, ordered S/R tree hashes, independent audit, J accounting and decision signature. Matching results are re-keyed into the new evaluation context in the new ledger. No row is written to the historical SQLite ledger. Old 83 G0 successes are not imported because 80 of them lack individual full-rollout parity evidence under F4_BLOCKING. Unmatched G0 trees are evaluated by the new training run.

## Outputs and completion

The run-local SQLite ledger stores compacted S/R ASTs, population positions, checkpoints and audited evaluations. CSV/JSON exports, `final_report.md`, winner/top-five trees, integrity summaries, runtime samples and cooldown events are written beside it. `FULL_SEED_PASS` is only reported when the G0–G9 generation checkpoint, all 1,000 population positions and final audits pass. Until then, status remains running or incomplete.

The committed `training_config.json` describes the requested design. The generated `training_setup_manifest.json`, preflight evidence and runtime outputs record the actual snapshot, source/build hashes and results.
