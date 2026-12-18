# Instance 9 F4 mutation comparison

Each mutation rate (10%, 15%, 20%, 25%) used GP seeds 42–51, a population of 100, generations G0–G9, and 12 training workers. Each policy is the champion selected using only the first 75 chronologically ordered original orders.

All 40 champions completed the same standalone evaluation on the final 25 original orders (34 items), preserving release times and deadlines. The simulator used seed 0, five vehicles, and 600-second dispatch intervals. Scores use J = km / 5 + delay_seconds × 10000 / 3600. All rollouts passed the audit and score check.

- `test25_results.csv` records each champion, test score, delivery metrics and input hashes.
- `summary.csv` reports mean, median, sample standard deviation and extremes for each mutation rate. Late orders are summed across the ten rollouts at each rate.

Training batch stamps: 20261218_061044714 for 10%, 15% and 20%, and 20261218_074414500 for 25%.
