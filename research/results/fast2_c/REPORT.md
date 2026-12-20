# FAST2-C experiment plan and current evidence

## Branch and scope

The worktree is on `fast2-c`, based on FAST2-A commit
`8fe5d30db42e799687edf515138a3bf6fbb4ce68`. FAST2-B remains in its separate
worktree as an experiment record. FAST2-C does not merge FAST2-B, modify main,
or run GP training.

The experiment changes R ranking only. Candidate construction, S ranking,
feasibility, candidate order, feature extraction, tie keys, and simulator state
remain in the existing evaluator. The R ranker is compiled to an immutable
postfix program and reuses its schema/program binding across candidate batches
inside the worker. Each worker packs its own contiguous binary64 buffer. No
mutable simulator object is shared.

The R evaluator is selected through a disposable source overlay after checking
the pinned `dpdp_insertion.py` SHA-256. The overlay replaces the scalar R
scoring loop with batches of at most 128 rows, then compares the returned
scores with the existing `(score, vehicle, pickup index, delivery index)` key
in original candidate order. The normal FAST2-A control imports the pinned
source policy and does not load this overlay. Each C worker builds the
verified overlay in its own per-process subdirectory, so evaluator files are
not shared as writable state between workers.

## Why test R batching

The saved FAST2-A profile covers 24-decision prefixes, not full rollouts. On
I49/G1_P87, the Python R ranker took 3.889 seconds for 34,200 evaluations and
R feature scaling took 0.816 seconds. On I57/G1_P87, the Python R ranker took
5.062 seconds for 45,700 evaluations and scaling took 1.036 seconds. Tie-key
work was 0.013 and 0.017 seconds respectively. This makes R evaluation a
measurable target while leaving ranking comparisons a small part of the
profile.

I57 still has substantial S/feasibility work in that prefix: native S used
6.610 seconds, delivery feasibility 3.403 seconds, and segment forecast plus
feature work 2.897 seconds. FAST2-C does not change those paths. The profile
timers overlap in places and include instrumentation overhead, so they should
not be added as disjoint totals.

## Exactness preflight

`profile_batch_preflight.json` records five saved R trees with 4,105 numeric
vectors per tree (20,525 total), including boundary values around protected
division and saturation. The C++ array evaluator matched Python score bits,
protected-division counts, and saturation counts for every vector. Its
synthetic row-batch microbenchmark had a median 4.180x speedup and a range of
3.254x to 5.668x, including Python dictionary-to-array packing. These vectors
are synthetic; the microbenchmark is not an end-to-end result.

The tested CPython 3.13 native R module hash is
`a33a6e60f7e5d7028e0d0179cdc958f543e26302cc6724840cfe3c502a75b7de`. The
generated insertion overlay used by the smoke run has SHA-256
`6d1036a308ce37bceebb2ce6bc4f381cfa2c198e0460e41cce4f49cef589d455`.

`preflight_semantic_parity.json` records a two-decision I49/G1_P87 smoke run.
Candidate count (7,670), S evaluations (7,670), and R evaluations (3,400)
matched. The Python R score trace, canonical S Graph input trace, and S Graph
result trace matched. FAST2-C issued 34 R batches covering all 3,400 R scores,
with zero fallback groups. Protected-division and saturation counters also
matched. This is prefix evidence only; it does not include a completed
decision signature, final distance/tardiness/J, or independent audit.

## Manual profile and benchmark

`run_fast2c.ps1` profiles A and C separately on I49/I57 and all four saved
pairs (`G1_P87`, `G0_P3`, `G0_P97`, `G0_P7`). It records feature extraction,
R feature projection/scaling, Python R path or array packing, native R time,
binding overhead, tie-key selection, S encoding and evaluation, forecast and
feasibility counters. It then benchmarks the 16 saved pairs across
I17/I41/I49/I57 with 16 worker processes, an empty/unloaded fitness cache, and
the original 600-second timeout. The replay includes parity traces and
independent audit results. CPU and worker CPU samples are written alongside
each A/C benchmark output directory.

The prefix profiles share the same timing overlay: A runs its scalar path and
C runs its batch path. Full-run A control uses the original pinned scalar
policy, while full-run C uses the batch overlay. Profile timings include
instrumentation; rollout timing is kept in the separate benchmark stage.

The final summary checks candidate and S/R counts, features/terminal values,
exact ranking traces, protected-division and saturation counters, canonical S
Graph inputs/results, tie-broken decision signatures, initial locations,
distance, tardiness, J, audit PASS, and that every R score used the batch path.
Timeout cases remain unverified. The summary reports runtime reduction and
whether the proposed 20% median goal was met on completed cases and across all
16 cases.

No full FAST2-C rollout benchmark has been run yet. The end-to-end speedup and
the proposed 20% goal therefore remain unproven. The Windows command and
artifact layout are documented in [README.md](README.md).
