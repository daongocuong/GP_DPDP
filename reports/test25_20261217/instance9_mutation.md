# Instance 9 mutation-rate comparison

The comparison used Train75 (75 orders, 141 items), GP seeds 51 and 52, simulator seed 0, population 100, and generations G0–G9.

Round A (`GP2T_FEATURE_MUT_DEPTH_I9_T75_r06`) trained F0–F7 at mutation probability 0.30. Round B (`GP2T_FEATURE_MUT_DEPTH_I9_T75_B_r01`) reused the four audited F4/F7 runs at 0.30 and trained 16 new configurations at 0.05, 0.10, 0.15, and 0.20. All 20 configurations passed the technical audit.

| Mutation probability | F4 median train J | F7 median train J |
| ---: | ---: | ---: |
| 0.05 | 4,975.88 | 856.11 |
| 0.10 | 2,545.46 | **144.79** |
| 0.15 | 1,905.09 | 150.82 |
| 0.20 | 2,393.01 | 352.99 |
| 0.30 | **138.36** | **144.79** |

F4 ranked 0.30 first (seed 51 J = 139.12, seed 52 J = 137.60) and 0.15 second. F7 gave identical scores at 0.10 and 0.30. The ranking placed 0.10 first because its champions averaged 13 nodes versus 31 at 0.30.

Round B ranked the settings on Train75. Its selection lock retained F4 at 0.30 and 0.15, and F7 at 0.10 and 0.30, as candidates for Round C. The [separate Test25 evaluation](instance9_round_b_test25.md) reports the held-out scores for all 20 Train75 champions.

[Full rankings and per-seed scores](instance9_mutation_rankings.csv)
