# FAST2-B

FAST2-B is a research implementation on the local `fast2-b` branch. It adds an immutable native postfix program for the F4 R tree and reuses compiled schema/layout programs by tree hash inside each worker. FAST2-A static table and Graph reuse remain enabled. The existing insertion order and `(score, vehicle, pickup_index, delivery_index)` tie key stay in the policy. No GP training runs.

The C++ evaluator uses `double`, `/fp:strict`, the same operation order, protected division threshold `1e-9`, nonfinite rejection, and saturation at `1e12`. The 20% speedup threshold is a proposed goal (`1.25x` median rollout speedup), not a measured result.

## Windows manual run

From the `fast2-b` worktree root, run:

```powershell
.\research\results\fast2_b\run_fast2b.ps1
```

To pass the pinned bundle and Python explicitly:

```powershell
.\research\results\fast2_b\run_fast2b.ps1 `
  -Bundle 'D:\la\reports\benchmarks\new10_windows_release\work\bench' `
  -Python 'D:\la\environments\gp_dpdp\Scripts\python.exe'
```

The script rebuilds and verifies the native extension, stages a disposable evaluator, runs bit-exact native/Python R-tree preflight across all four saved tree pairs, then runs FAST2-A control and FAST2-B on the same 16 saved cases with 16 workers and the existing 600-second limit. Both replay runs enable the same trace instrumentation. Fitness cache is not read. The script does not train GP or push to GitHub.

Before offering this command, I built the extension and ran one I17/G0_P7 integration smoke in both modes. Audit passed, result/rank/batch traces matched, and FAST2-B recorded 4,540 native R evaluations for 4,540 routing evaluations. This is a correctness smoke only; it is not a speed measurement.

`last_run.txt` records the output folder. `summary.json` reports semantic parity and rollout/wall speedups. A mismatch makes the script exit nonzero and leaves the detailed per-case outputs for diagnosis. Timeout cases are marked `UNVERIFIED`.

The [native bit-exact preflight](native_tree_preflight.json) and [I17 integration smoke summary](preflight2_smoke_summary.json) are saved as implementation checks. They do not establish full-run speedup.

## Current status

The native implementation and manual command are prepared. The 16-case benchmark has not been run for FAST2-B. Wait for the manual run before interpreting speedup, claiming the 20% goal, or publishing the branch.
