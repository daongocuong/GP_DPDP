> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# User-operated campaign — 16 configured workers

The C1 pilot committed16 requests in two separate trainer processes (8+8).
Both used workers=16. Each bounded batch had only8 requests available, so
this pilot does not claim16 simultaneous busy evaluations were exercised.
All16 fitness receipts passed feasibility/independent scoring/provenance.
Cursor0→8→16; post-G0 RNG preserved. No full Training was started.

```powershell
Set-Location D:\LA\ablation_instance9_matrix_parallel
.\run_full_ablation_16workers.ps1
# One chosen run, including its final selection and Test:
.\run_full_ablation_16workers.ps1 -RunId C1
# Progress, worker PIDs/count, elapsed checkpoint time, ETA, RAM, disk:
.\check_ablation_progress.ps1
# Or inspect individual fields:
$p = (.\check_ablation_progress.ps1 | Out-String | ConvertFrom-Json)
$p.actual_spawn_worker_count
$p.actual_spawn_workers
$p.runs | Format-Table run,phase,generation,members,workers,elapsed_checkpoint_seconds,estimated_remaining_seconds
# Resume all remaining work after interruption:
.\resume_full_ablation_16workers.ps1
# Regenerate results without running simulation:
.\summarize_ablation.ps1
```

The supervisor starts bounded16-request invocations, using the same checkpoint
and16 workers each time. This provides resource checks between chunks without
changing evolution or discarding pilot fitness. Completed runs are verified
and skipped. Only a completed, valid Training/selection/Test advances to the
next run. J quality is never a gate. Heartbeat is written every3seconds;
trainer output is in campaign16_logs. Status counts spawn worker leaf PIDs;
resource tracker and Windows venv redirectors are excluded from worker counts.
An idle pool worker is still an active process; this is not a busy-worker metric.

RAM gate requires5,164,662,784 bytes available, based on the earlier measured
pilot plus reserve. Disk gate requires space for the next bounded batch and
one Test, at three times measured retained bytes per rollout (minimum32MiB),
plus5GiB reserve. The full-run forecast with50% margin is informational;
it is recorded in campaign16_disk_gate.json, not required up front.
The whole matrix may not fit concurrently on D;
the supervisor stops at a valid checkpoint if a gate fails. It never deletes
artifacts or reduces workers. Resume after the resource issue is resolved.

On failure inspect the last log; do not clear cache, reset RNG or modify
protocol checksums. Resume only reclaims campaign locks whose PID is confirmed
absent; live or malformed locks stop execution. A real rollout crash may
require investigation of pending attempts before retry. Existing synthetic
tests and this pilot do not certify every real crash scenario.

ETA uses completed requests/observed elapsed and is only an estimate; evolved
trees may be slower. Training elapsed includes evaluator/checkpoint sessions;
RESOURCE_STATISTICS additionally records wrapper wall time and retained bytes.
C2 timing remains historical and is not a paired runtime comparison.
