# Instance 9 F4 seed 49 top five Train75 pairs

These are the five distinct S/R pairs ranked on Train75 across generations G0–G9. Their pair hashes match the December 17 NEWCODE training rerun. Test25 evaluated the same ordered trees on the last 25 original orders (34 items), using simulator seed 0. All five rollouts delivered all items and passed independent audit.

| Train rank | First generation | S/R nodes | Train J | Test J | Late orders on test |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 (champion) | 4 | 1 / 29 | 134.62 | 6,991.4422 | 5 |
| 2 | 8 | 1 / 31 | 134.62 | 6,991.4422 | 5 |
| 3 | 8 | 1 / 31 | 134.62 | 57.54 | 0 |
| 4 | 8 | 1 / 35 | 134.62 | 6,991.4422 | 5 |
| 5 | 8 | 7 / 43 | 140.58 | 51.66 | 0 |

Rank 5 had the lowest Test25 J among the five pairs. Rank 3 tied the champion on Train75 and delivered every test order on time.

- [Train75 results and full S/R tree expressions](top5_train.csv)
- [S/R abstract syntax trees and tree hashes](top5_asts.json)
- [Test25 scores, distances, and tardiness](top5_test.csv)
