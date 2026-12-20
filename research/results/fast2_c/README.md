# FAST2-C

FAST2-C adds worker-local batched evaluation for the R tree. The manual run
script profiles I49/I57, then benchmarks the same 16 saved S/R pairs used by
FAST2-A with a 16-process pool and a 600-second per-case timeout.

Run from the FAST2-C worktree in Windows PowerShell:

```powershell
Set-Location D:\la\fast2-c-work
.\research\results\fast2_c\run_fast2c.ps1
```

The script builds the FAST2-A native backend and the FAST2-C R evaluator,
checks exact R score bits and numeric-policy counters, profiles the first 20
decisions of four saved pairs on each of I49 and I57, and then runs A control
and C over I17/I41/I49/I57. It does not train GP or use a fitness cache. It
does not merge or push a branch.

Each run is stored under `research/results/fast2_c/runs/<timestamp>` and
contains native and profile preflights, per-case outputs, CPU samples, parity
traces, and `summary.json`. Stop on any `MISMATCH`. A case that times out is
reported as unverified; it does not count toward verified parity or speedup.

The current synthetic array preflight shows exact score-bit parity and a
median 4.18x R-evaluation microbenchmark speedup. That measurement does not
establish rollout speedup. The proposed 20% end-to-end runtime reduction is
still unverified until the manual 16-case benchmark completes.
