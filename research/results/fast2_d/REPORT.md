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

The A/C/D benchmark and the 20% target are pending. The switches are experimental.
