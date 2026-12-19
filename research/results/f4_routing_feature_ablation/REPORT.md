# F4 routing feature ablation

20 paired instance–seed cases per arm across I03, I06, I09 and I10, with GP seeds 42–46 and simulator seed 0. R13 reuses the verified r04 Train75 champions. R7 and R8 retrain from scratch. All 60 frozen champions were scored on the same chronological Test25 splits and passed audit.

| Arm | Train J mean / median / sample SD / worst | Test J mean / median / sample SD / worst | Train / test late orders | Train / test zero-delay runs | Train / test mean km | Mean train s | Mean S / R nodes |
|---|---|---|---|---|---|---|---|
| R13 | 29257.32 / 121.92 / 53668.14 / 166687.61 | 5933.64 / 107.69 / 11406.31 / 44405.10 | 63 / 18 | 11 / 10 | 586.62 / 244.57 | 76.64 | 10.6 / 15.4 |
| R7 | 25992.62 / 113.53 / 46220.33 / 118180.82 | 17011.14 / 10384.24 / 23908.45 / 73883.33 | 47 / 31 | 14 / 9 | 562.42 / 244.57 | 80.65 | 12.3 / 13.2 |
| R8 | 28076.94 / 114.62 / 51422.49 / 157703.62 | 12326.31 / 53.10 / 36060.00 / 159916.74 | 78 / 18 | 15 / 13 | 579.86 / 241.98 | 77.81 | 7.0 / 15.9 |

**R13 to R7.** R7 improved Train J in 13/20 pairs but Test J in only 9/20. Mean paired Test J rose by 11077.50 and all five I03 seeds worsened. Mean Test25 distance stayed around 244.57 km while late orders rose from 18 to 31. The extra penalty comes predominantly from lateness.

**R7 to R8.** R8 improved Test J in 11/20 pairs, with mean delta −4684.82 and median delta −2.22. I09 reached zero delay in 5/5 seeds. I03 seed 43 incurred 57555 seconds of delay across four orders, producing J 159916.74 and about 65% of aggregate R8 Test J. R8 has the lowest Test J median and the most zero-delay runs. R13 has the lowest Test J mean, spread and worst case in this sample.

**VNSME.** At the existing I10 configuration of one second of internal search per dispatch, audited Test25 J was 36.02, 24.36, 29.56 and 48.40 for I03, I06, I09 and I10 respectively, all with zero late orders. GP beat the matched Test25 score in 0/20 R13, 1/20 R7 and 1/20 R8 runs. Train75 VNSME J was 62.54, 80.68, 7201.73 and 111408.98 respectively. These comparisons use matched payload and initial-location hashes.

**Feature timing and scaling.** For each vehicle, Routing reads the retained feature vector of the Sequencing winner. Minimum old slack is the minimum signed due-time minus latest forecast delivery among already admitted unfinished orders, excluding the order being inserted. It uses the candidate plan and decision snapshot, with zero for an empty set. The native evaluator divides by 600 once and fixed-unit scaling preserves the resulting slots. Distance deltas divide by 10, second-valued deltas and new-order slack by 600, residual capacity by vehicle capacity, and assigned unfinished order count by 10. Remaining work and extension are already in 600-second slots. R8 champion Routing trees referenced old slack in 5/20 runs, with 6 nodes total. Across 20000 Routing population positions, 6843 trees contained the terminal. Different terminal sets can change the evolutionary trajectory even when the final tree omits a terminal.

S retains 13 terminals. GP uses Ramped Half-and-Half at depths 2–4, population 100, G0–G9, depth cap 8, tournament 3, elitism 2, crossover 80% and mixed mutation 10%. Train duration is descriptive because R13 timings come from historical executions.

See [per-seed scores](seeds.csv), [instance summaries](summary.csv), [paired comparisons](paired.csv), [terminal frequencies](features.csv), and [run evidence](evidence.zip).
