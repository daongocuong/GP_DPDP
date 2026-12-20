# FAST2-B run sheet

## Scope

This branch carries a research-only native R-tree evaluator. It compiles the S and R trees to immutable C++ postfix programs with cached role schemas and layouts. The native R program computes each routing score. Existing candidate order, per-candidate feature map, Python comparison key, tie-breaking, route mutation, and simulator remain as in FAST2-A. The C++ evaluator preserves binary64 operation order, protected division at `1e-9`, finite checks, and `1e12` saturation.

The target is at least 20% lower median rollout runtime, equivalent to a median speedup of at least `1.25x`. This is a proposed threshold. There is no FAST2-B runtime measurement yet.

## Manual Windows command

Run from the root of the `fast2-b` worktree:

```powershell
.\research\results\fast2_b\run_fast2b.ps1
```

The script builds the current branch's native extension, validates exact score bits and counters against Python for all four saved S/R pairs, and then replays the same 16 FAST2-A cases in FAST2-A control and FAST2-B modes. Both runs use 16 workers, a 600-second case limit, empty fitness cache, and equal parity-trace instrumentation. It writes raw results and `summary.json` below `runs/<timestamp>/` and updates `last_run.txt`.

The 20% goal is only met on completed cases when median rollout speedup is at least `1.25x`; it is fully verified only if all 16 complete and semantic parity passes. Any parity mismatch exits nonzero. Timeout cases remain unverified.

## Preflight completed

The extension built with CPython 3.13.17, MSVC 19.44.35230 / toolset 14.44.35207, `/fp:strict`, and no fast-math. C++ and Python returned identical double bits for 4,105 feature vectors on each role tree across all four saved pairs. Protected-division and saturation counts also matched.

An I17/G0_P7 integration smoke passed audit in both modes. The batch, R-score trace, candidate/evaluation diagnostics, and decision result matched. FAST2-B reported 4,540 native R calls for 4,540 routing evaluations and cached two compiled tree programs in that worker. The smoke timing is not used to assess the 20% goal.

No 16-case FAST2-B run exists yet. The user should run `run_fast2b.ps1`; its output will be analyzed before any GitHub push.

## Publication state

The branch is local and has not been pushed. Analyze the user's manual run first. Push only after the results are reviewed and parity is confirmed. Do not merge `main`.
