# Training progress snapshot

**State: RUNNING — full seed not complete.** This file is a timestamped snapshot; the live ledger, logs and progress CSV remain in `D:\LA\gp_runs\I49_F4_BLOCKING_seed42_M20` on the Windows machine.

## Start and preflight

- Training started: `2026-12-31T03:31:33Z`.
- Branch: `training/i49-f4-blocking-seed42`; setup code commit: `e783ec2`.
- Simulator-free preflight: **PASS**; 12 distinct spawn workers loaded the pinned F4_BLOCKING release binaries.
- Train75: 2,250 orders / 4,796 items / 100 vehicles; payload SHA-256 `4e44efad92718d080146e4464695c8b5999f3905b82911e8c4e633ba0d0baefc`.
- Exact prior replay import: **20/20 matched and re-keyed** into the new ledger after tree, build, data, audit and J checks. The old training ledger was not opened or modified; no other historical fitness was imported.

## Latest sample (`2026-12-31T03:37:30Z`)

| Measure | Value |
|---|---:|
| Generation | G0 |
| Reused G0 evaluations | 20 |
| New G0 rollouts PASS | 13 / 80 |
| New G0 rollouts still pending | 67 |
| Training rollout failures/timeouts | 0 |
| Requested workers | 12 |
| Machine / Python CPU sample | 89.85% / 74.39% |
| Process-tree peak RAM so far | 1,197.07 MB |
| Current checkpoint | G0 population and RNG state, `next_generation=0` |
| SQLite integrity at read-only sample | `ok` |

The active rollout stage has not finished G0 yet. The next population/RNG checkpoint is written after G0 completes and before its 180-second cooldown. No generation fitness summary or full-seed ETA is available yet.

## Run controls

- Rollout wall-time guard: 7,200 seconds for I49.
- CPU cooldown: 180 seconds after each completed generation; cooldown events are appended to the run-local JSONL log.
- Resume command: `run_training.ps1 -Mode auto -Background`.
- Status command: `status.ps1`.
- `FULL_SEED_PASS` has not been claimed.
