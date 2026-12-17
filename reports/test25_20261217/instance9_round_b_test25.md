# Instance 9 Round B Test25 results

All 20 Train75 champions were evaluated once on the last 25 original orders (34 items), sorted by release time with source row order as the tie-breaker. Evaluations used five vehicles, the common seed-0 initial locations, and DPDP commitment v3. The champion for each configuration was fixed by Train75 before testing.

Every rollout delivered all 34 items and passed independent audit. The F4 0.30 runs reproduced the two previously published Test25 scores exactly.

| Feature set | Mutation probability | Seed 51 J | Seed 52 J | Median test J | Late orders, seeds 51 / 52 |
| --- | ---: | ---: | ---: | ---: | ---: |
| F4 | 0.05 | 71.02 | 62.98 | 67.00 | 0 / 0 |
| F4 | 0.10 | 62.72 | 48.92 | 55.82 | 0 / 0 |
| F4 | 0.15 | 71.02 | 59.86 | 65.44 | 0 / 0 |
| F4 | 0.20 | 61.74 | 62.70 | 62.22 | 0 / 0 |
| F4 | 0.30 | 47.18 | 64.94 | 56.06 | 0 / 0 |
| F7 | 0.05 | 58.36 | 54.06 | 56.21 | 0 / 0 |
| F7 | 0.10 | 5,172.94 | 47.12 | 2,610.03 | 2 / 0 |
| F7 | 0.15 | 18,912.31 | 49.36 | 9,480.84 | 4 / 0 |
| F7 | 0.20 | 52.58 | 53.44 | 53.01 | 0 / 0 |
| F7 | 0.30 | 2,723.38 | 47.12 | 1,385.25 | 1 / 0 |

For F4, mutation 0.10 had the lowest median Test25 J (55.82) across these two seeds.

For F7, mutation 0.20 had the lowest median Test25 J (53.01) across these two seeds.

[Per-run scores, distances, tardiness, and hashes](instance9_round_b_test25.csv)
