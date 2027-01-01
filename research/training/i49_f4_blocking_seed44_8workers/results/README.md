# I49 F4_BLOCKING, GP seed 44, 8 workers

**PARTIAL** at 2027-01-01T23:42:20.735002+00:00. Training process at capture: running. Full training audit: not run.

I49 Train75 (2,250 original orders), simulator seed 0, population 100, target G0–G9. Crossover 80%, mixed mutation 20% (30/20/50), timeout 7,200 seconds, cooldown 180 seconds. Test25 was not scored or used for selection.

| Generation | Positions with fitness | Total positions |
| --- | ---: | ---: |
| G0 | 100 | 100 |
| G1 | 98 | 100 |

- Checkpoint points to G1.
- SQLite integrity check returned `ok`.
- The ledger records 5 timeout attempts. G0 best Train J: 4418374.502777777777777777778.
- G1 position 38 has no fitness after 3 timeout attempt(s) recorded.
- G1 position 86 has no fitness after 2 timeout attempt(s) recorded.

The ZIP contains a consistent SQLite backup, the checkpoint exported from it, fitness and rollout CSVs, configuration, preflight and progress reports, and worker logs. A worker log may end with `START` when its rollout did not return before the capture.

[Seed 42 reference](https://github.com/daongocuong/GP_DPDP/commit/f9d2efd9e3e24a282ce53f24d50c13d8220ca2d9)
