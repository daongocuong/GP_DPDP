# FAST2-D

FAST2-D starts from the tested FAST2-C implementation. The experiment has
three independently switchable changes.

| Switch | Change |
| --- | --- |
| `GP2T_FAST2D_ENCODING` | Reuses factory index, visit quantities and original order IDs for unchanged visits within one snapshot. Each batch still builds its own local order indexes. |
| `GP2T_FAST2D_FEASIBILITY` | Computes load after unloading and load with the new group once per route position. The inner loop keeps the original LIFO and capacity check order. |
| `GP2T_FAST2D_S` | Marks finite, in-range postfix constants once per native batch. Constants that need numeric checks still follow the original code. |

The full profile runs the four historical tree pairs on I49 and I57 with
cProfile and the existing native phase timers. It has no decision prefix
limit. The fixed 600-second timeout also applies to instrumented runs.
Compare phase totals as inclusive measurements. The native timers add overhead
in the candidate loop. A timed-out profile is only partial evidence.

`run_benchmark.ps1` runs A and C with the verified FAST2-C stage and D
with a fresh build. Each arm replays the 16 historical fixtures using a pool
of 16 workers and the 600-second timeout. It compares A/C, A/D and C/D using
the FAST2-C parity checks. It also runs three single-change comparisons on
I49/G1_P87 and I57/G1_P87 against a control compiled from the same D source
with the three switches disabled. Report the median reduction against both
A and C. A timeout leaves parity unverified for that case.

The first completed profile, I49/G0_P7, recorded 29.997 s for Python S
encoding, 0.411 s for native S scoring, 0.104 s for delivery feasibility
and 76.962 s for full FCFS. These instrumented timings support measuring
the encoding change and show why S arithmetic alone cannot deliver a
large improvement on this fixture.

The instrumented replay covered three complete rollouts. Five hit the
600-second cutoff. The partial I57/G1_P87 measured 116,709,718 S evaluations,
172.714 s inside native S, 90.210 s inside delivery feasibility (including
15.378 s of segment prefix advancement), and 55.127 s encoding S inputs.
Transfer and binding outside the timed native batch accounted for about
2.504 s. The instrumented costs identify where to investigate but overstate
hot-loop costs in the normal benchmark. This profile does not establish
totals for the full I57/G1_P87 rollout.

`resume_profile.ps1` repeats those five timed-out profiles in a separate
stage with an 1,800-second profiling budget. The A/C/D benchmark retains
600 seconds for every rollout. The extended profile is queued after the
benchmark to avoid CPU contention.

The A/C/D benchmark and the 20% target are pending. The switches are experimental.
