# FAST2-D benchmark findings

The fresh 16-worker comparison at a 600 s limit completed 15 cases in each
arm. All completed pairs passed exact semantic parity and independent audit.
The median rollout time reduction was 4.22% versus A and 0.68% versus C.
I57/G1_P87 timed out in all three arms, so parity for that case remains
unverified in this comparison. The 20% runtime goal was not met.

## Why the reduction is modest

C itself reduced median rollout time by 3.45% versus A in the fresh run.
Use C/D to measure the incremental change because D also inherits C's R
evaluator. D reduced S encoding time by 16–24% on the completed I41/I49/I57
fixtures. Across all 15 completed fixtures, C spent a median 6.52% of rollout
time encoding S inputs. Even eliminating that entire phase would give about
1.07× speedup for a rollout with that share. On I57/G0_P3 the share was
14.80%, and its measured 22.53% encoding reduction represents about 3.33% of
baseline time before other phases are considered. Observed rollout reduction
was 1.52%. Independent ablations are required to attribute the remaining
change to native S, feasibility or run conditions.

## I57/G1_P87 repeatability

| Arm | Wall seconds | CPU seconds | S evaluations |
| --- | ---: | ---: | ---: |
| Historical A | 389.95 | 387.17 | 297,980,512 |
| Historical C | 384.30 | 381.45 | 297,980,512 |
| Fresh A, timeout | 600.28 | 595.53 | 226,140,890 |
| Fresh C, timeout | 600.17 | 595.75 | 233,165,997 |
| Fresh D, timeout | 600.23 | 594.80 | 247,775,118 |

All 16 fresh A and C inputs match their historical tree and partition hashes.
Recorded evaluator and native binary hashes also match for each A/C arm.
The 15 completed cases match their historical evaluation counts. Timeout
counts represent partial progress and do not imply changed candidate
semantics. Fresh C performed about 391k S evaluations per CPU second versus
781k over the historical completed rollout. These rates cover different
portions of the workload, so they do not isolate a CPU frequency effect.

Fresh A/C/D median dispatch waits were 0.133/0.137/0.136 s. Their median
system CPU utilization was 38.65%/36.65%/35.60%, versus 32.70%/31.80%
for historical A/C. The heavy workers used over 99% of one logical CPU
during these runs. Queue time and time descheduled therefore explain little
of the difference. The logs contain no historical frequency, temperature,
power limit or CPU placement data. Windows reported 2,500 MHz and two
processor-performance samples of 99.5% and 93.1% during the ablation period.
Those snapshots cannot establish frequency or throttling during either
comparison. Contention and frequency remain unverified explanations.

D was rebuilt with MSVC strict floating point. Its native S source changed
intentionally. Native R and forecast binary hashes also differ after the
rebuild, so the combined A/C/D result alone cannot isolate the three changes.
The ablation uses one D build with all switches off for its control.

## Where to measure next

The first detailed profile completed 3/8 rollouts within 600 s. Its partial
I57/G1_P87 sample spent 172.71 s in S evaluation, 90.21 s in delivery
feasibility including 15.38 s of segment advancement, and 55.13 s in input
encoding. These inclusive, instrumented times are unsuitable for a full
rollout Amdahl estimate. The sampled follow-up keeps the same cutoff and
reports a disjoint reconstruction of the native batch plus an explicit
residual for enumeration and bookkeeping.

I57/G0_P7 completed the instrumented rollout and spent about 229.85 s
in full FCFS, versus 55.72 s in encoding and 0.82 s in tree evaluation.
The 229.85 s is roughly 47% of the 492.58 s instrumented wall time.
If a comparable uninstrumented share is verified, halving that phase would
reduce time by about 23% on that fixture. A 20% overall reduction generally
requires a phase share of at least 40% when that phase can be halved.
Investigate repeated FCFS forecast work on fallback-heavy fixtures and
repeated distance/slack work on segment-heavy G1_P87 after the sampled
breakdown. No FAST2-E implementation was started.

## Distinct opportunity for FAST2-E

NEW10 already uses compact native forecast/accounting and caches route
encoding within a snapshot. Native Graph already computes a baseline FCFS
schedule per group, reuses other vehicles when its overlap check permits,
and uses prefix/suffix slack and ordered incremental distance on its segment
path. A reuses static inputs and Graph. B tried native role evaluation and
ranking, C batches R, and D tests visit encoding reuse, capacity/LIFO inputs
by route position and constant handling in S.

The distinct opportunity is the full FCFS fallback when vehicles interact.
The sampled diagnostic records how many baseline events precede the first
changed enqueue. An exact checkpoint must preserve port availability and tie
order, pending heap keys and serials, vehicle tails, per-order latest
deliveries and the binary64 waiting accumulator. Resume the original FCFS
event loop from the checkpoint and use full forecast when no checkpoint can
be established. Prefix coverage estimates opportunity. It cannot establish
20% rollout savings without measuring checkpoint overhead and actual phase
share.

## Completed ablations

On I49/G1_P87, the common build with all switches off took 388.858 s.
Enabling only encoding took 376.343 s (3.22% reduction), only feasibility
378.572 s (2.65%), and only native S 366.146 s (5.84%). All three matched
candidate counts, score traces, decisions and independent audit. These are
single measurements and should not be added together. On I57/G1_P87,
the control and all three variants hit 600 s, leaving final parity and
rollout speedup unverified. The sampled profiling backend built successfully
and the four I57 profiles are running.
