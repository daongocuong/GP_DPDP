# I9, I17 and I33 held-out results, 2026-12-17

Each instance uses its first 75% of orders for training and its last 25% for testing, sorted by release time and then source row order. GP and VNSME use simulator seed 0, matching starting locations within each instance, and the DPDP commitment v3 contract. Lower test J is better.

| Instance | Policy | Test orders | Test J | Distance (km) | Late orders |
| --- | --- | ---: | ---: | ---: | ---: |
| I17 | F4 champions, mean of seeds 42?51 | 75 | 30.5685 | 611.37 | 0 per seed |
| I17 | VNSME, 1 s per dispatch | 75 | 16.08 | 321.6 | 0 |
| I33 | F4 champion, seed 42 | 250 | 40.014 | 2,000.7 | 0 |
| I33 | VNSME, 1 s per dispatch | 250 | 19.116 | 955.8 | 0 |
| I33 | VNSME, default search | 250 | 19.116 | 955.8 | 0 |

I17 uses 20 vehicles and 145 test items. Its F4 test J ranges from 26.69 (seed 49) to 36.0 (seed 43). I33 uses 50 vehicles and 569 test items. Its seed-42 champion was first found in G3 and scored 101.32 on 750 training orders. The training run took 1,795.56 seconds with 16 workers.

All listed runs delivered every test item and passed independent audit. VNSME's default internal search limit is 540 seconds per invocation. On I33 the default run completed in 60.59 seconds end to end, with the same score as the 1-second-budget run. The I17 VNSME result uses the 1-second configuration.

[Per-run scores and input hashes](results.csv)

## Instance 9

The 11 F4 champions cover GP seeds 42–52, population 100 and generations G0–G9. Training used 75 orders (141 items) and testing used 25 orders (34 items) with five vehicles. Each test row matches its training champion by the ordered S and R tree hashes. All train and test rows passed independent audit.

Seed 51 had the lowest Test25 J (47.18). Seed 49 had the lowest Train75 J (134.62) and scored 6,991.4422 on Test25, a result reproduced by the December 17 rerun.

[I9 training and test results for all 11 seeds](instance9_results.csv)

[I9 mutation-rate comparison on Train75](instance9_mutation.md)

[I9 seed 49 top five Train75 pairs and their Test25 scores](instance9_seed49_top5/README.md)
