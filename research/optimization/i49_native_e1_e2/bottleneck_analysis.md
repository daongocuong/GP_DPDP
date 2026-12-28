# Bottleneck analysis

## E1 profile evidence

On P41 group 1357, E0 evaluates 1,324,430 candidate arrangements, with 82,389 feasible. E1 reports 82,389 reuse attempts and successes, no reuse failures, one full simulation call, zero actual port-wait events, and zero accelerated candidates. The conservative global visitor count exceeds capacity at one factory, disabling the segment path for candidate routes even though this snapshot records no actual port wait.

In the final instrumented sample, `unchanged_others_s` is 60.786 s inclusive, including 3.794 s in nested route-record calls. Its exclusive time is 56.992 s. Route/feature work accounts for the remaining measured work; full simulation is 0.00081 s, segment evaluation is 0, and heap/port counters are each below 0.0001 s. The exclusive `unchanged_others` check is the largest measured cost by a wide margin. The loop scans roughly 108.8 million unchanged-route nodes and copies about 108.7 million route nodes across candidate checks.

Instrumentation overhead is material. The instrumented P41 sample took 62.46 s, versus the E0 release median of 40.56 s (about 54.0% longer). On P38, E1 took 2.27 s versus the 1.53 s E0 median (about 48% longer). Per-node profile counter updates contribute overhead. Use the E1 counters to locate work, and use release builds for performance claims.

On P38 group 611, `unchanged_others` is 2.037 s inclusive (1.812 s exclusive), full simulation is 0.047 s, and 24,675 candidates are feasible. There are 156 `unchanged_others` failures/full simulation fallbacks and no actual port-wait events in the captured group. E2-A does not restore acceleration there because the exact capacity condition does not pass for the candidate routes. This is evidence that E2-A is selective and not a blanket bypass.

## Candidate fast-path recovery

Across 18 release snapshots, E0 accelerates 171,113 feasible candidate evaluations and E2-A accelerates 556,598. E2-A restores 385,485 additional accelerated candidate evaluations with unchanged feasible counts. In the slow affected groups, recovery is concentrated in P12 group 668/721/722, P41 groups 1357–1360, and P42 group 1468. E2-A adds no acceleration to P38 group 611 or the small P15/P66/P71 cases. The exact per-vehicle table is now skipped entirely when no route can reach the existing segment threshold.

## Interpretation limits

The profiling counters are nested. `unchanged_others` includes `record`; `record` includes distance-related updates. Candidate and feature scans can revisit the same arrays. Do not add these counters to estimate total runtime. The profile identifies the dominant loop and unnecessary full route work; it does not claim a cycle-perfect decomposition of all Python/native or memory costs.
