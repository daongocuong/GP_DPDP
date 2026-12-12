> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Mức độ crossover, mutation và đa dạng

Tất cả A1–C2 dùng Pop100, 10 thế hệ **được đánh giá** G0–G9, 9 transitions, tournament 3 có hoàn lại, 1 elite, GP seed 42 và simulator seed 0. Probabilities lần lượt crossover 0,8 và mutation 0,3. Cả hai có thể áp dụng trong một slot; copy thuần có xác suất danh nghĩa (1−0,8)(1−0,3)=0,14 trên slot không elite; 0,56 chỉ crossover, 0,24 cả hai, 0,06 chỉ mutation. RNG mutation được lấy sau những draw/attempt của crossover. `NEW/gp_dpdp_100_pop100_runner.py:609–667 breed_with_trace` và các `experiment_config.json`.

E2.3 replay thuần breeding đã có sẵn, không tiến hành lại trong audit này. 54 transitions có 100 offspring hashes và AST khớp mỗi transition, RNG after khớp toàn bộ. Trong 5.400 vị trí con, 54 elite và 733 reproduction, 2.947 crossover-only, 312 mutation-only, 1.354 combined. Vì vậy crossover gọi ở 4.301/5.346 slot không elite (80,45%), mutation gọi ở 1.666/5.346 (31,16%). 4.060/4.301 (94,40%) lời gọi crossover trả genotype khác đầu vào ngay sau crossover, tương ứng 75,94% slot có variation. Tổng change cuối so với parent1 là 2.788 crossover-only + 298 mutation-only + 1.349 combined = 4.435 vị trí; trường hợp combined không gán toàn bộ hiệu ứng cuối cho riêng operator. Crossover thử 4.629 lần, 328 bị loại (327 depth, 1 nodes theo classification replay), đủ 4.301 có lần accepted, 241 accepted giữ hash. Mutation có 1.612 lần accepted thực sự đổi hash, 54 không đổi. Fallback cả hai = 0 trong replay đã lưu. `dvrpsim/evolution_analysis_20261201/E2_3/OPERATOR_EFFECTIVENESS.csv`, `REPLAY_TRANSITIONS.csv`; E2.2 `OPERATOR_STATISTICS.csv`.

Tốc độ cải thiện dưới đây là ΔJ theo generation, lấy raw J trên cùng split. Mean có thể tăng khi best giảm. Max/mean nodes tăng mạnh ở một số run, phù hợp dấu hiệu bloat nhưng chưa tách các subtree trung tính. Duplicate position là `100−unique hash`; cache hit tính cả lặp lại qua generation, có mẫu số 1.000 requests. Một run/seed và một mức p không xác lập crossover cao hay thấp là tốt. Thiết kế tiếp theo giữ cùng G0/dataset/evaluator và đổi crossover theo các mức đăng ký trước, với lặp seed, ngân sách và metric cùng định nghĩa.

## Thống kê run và operator

| Run | Train/Val/Test đơn | Depth / cap nodes | G đầu của winner | Best Train G0 | Best Train G0–G9 | Test J | Test km | Test trễ s | Cache hit / 1000 | Mode |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 55/0/25 | 5/63 | G8/M5 | 80,939.26 | 42,994.75 | 72.72 | 363.6 | 0 | 185 | NEW |
| A2 | 75/0/25 | 5/63 | G9/M91 | 451,684.87 | 347,821.17 | 7,049.96 | 402.6 | 2509.0 | 208 | NEW |
| C1 | 55/0/25 | 8/unlimited | G6/M61 | 80,939.26 | 51,594.56 | 4,057.90 | 400.6 | 1432.0 | 176 | NEW |
| C2 | 75/0/25 | 8/unlimited | G7/M75 | 451,684.87 | 340,793.57 | 14,151.76 | 369.9 | 5068.0 | 225 | HISTORICAL_REUSE |

| Run | Operator | Yêu cầu | Có thử hợp lệ | Hợp lệ đổi hash | Hash giữ nguyên | Lượt thử | Lượt bị loại | Lỗi depth | Lỗi nodes | Fallback | Đổi hash / yêu cầu |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | crossover | 719 | 719 | 677 | 42 | 841 | 122 | 122 | 0 | 0 | 94.16% |
| A1 | mutation | 267 | 267 | 259 | 8 | 267 | 0 | 0 | 0 | 0 | 97.00% |
| A2 | crossover | 712 | 712 | 666 | 46 | 827 | 115 | 115 | 0 | 0 | 93.54% |
| A2 | mutation | 244 | 244 | 237 | 7 | 244 | 0 | 0 | 0 | 0 | 97.13% |
| C1 | crossover | 726 | 726 | 694 | 32 | 746 | 20 | 20 | 0 | 0 | 95.59% |
| C1 | mutation | 297 | 297 | 283 | 14 | 297 | 0 | 0 | 0 | 0 | 95.29% |
| C2 | crossover | 709 | 709 | 665 | 44 | 734 | 25 | 25 | 0 | 0 | 93.79% |
| C2 | mutation | 282 | 282 | 276 | 6 | 282 | 0 | 0 | 0 | 0 | 97.87% |
| Tất cả | crossover | 4301 | 4301 | 4060 | 241 | 4629 | 328 | 327 | 1 | 0 | 94.40% |
| Tất cả | mutation | 1666 | 1666 | 1612 | 54 | 1666 | 0 | 0 | 0 | 0 | 96.76% |

| Run | Unique thấp nhất | Unique G9 | Mean nodes G0 | Mean nodes G9 | Mean J G0 | Mean J G9 |
|---|---|---|---|---|---|---|
| A1 | 94 | 95 | 14.50 | 22.62 | 15,589,381.45 | 3,397,021.66 |
| A2 | 94 | 95 | 14.50 | 14.68 | 28,982,443.52 | 5,441,881.82 |
| C1 | 93 | 99 | 14.50 | 33.06 | 15,589,381.45 | 2,331,154.22 |
| C2 | 91 | 95 | 14.50 | 22.08 | 28,982,443.52 | 6,581,729.68 |

## Chi tiết theo generation

| Run | G | Hash riêng / 100 | Trùng vị trí | Mean depth | Mean nodes | Best Train J | Mean Train J | Δ best so G trước | Δ mean so G trước |
|---|---|---|---|---|---|---|---|---|---|
| A1 | 0 | 100 | 0 | 2.99 | 14.50 | 80,939.26 | 15,589,381.45 | — | — |
| A1 | 1 | 98 | 2 | 3.40 | 16.68 | 60,678.70 | 12,080,698.98 | -20,260.56 | -3,508,682.47 |
| A1 | 2 | 97 | 3 | 3.91 | 19.54 | 60,678.70 | 9,786,752.93 | 0.00 | -2,293,946.05 |
| A1 | 3 | 97 | 3 | 3.82 | 20.38 | 60,678.70 | 8,641,018.45 | 0.00 | -1,145,734.47 |
| A1 | 4 | 96 | 4 | 4.15 | 22.04 | 60,678.70 | 6,152,797.98 | 0.00 | -2,488,220.48 |
| A1 | 5 | 95 | 5 | 4.26 | 23.48 | 60,678.70 | 5,421,733.21 | 0.00 | -731,064.77 |
| A1 | 6 | 96 | 4 | 4.41 | 24.26 | 60,678.70 | 4,699,176.08 | 0.00 | -722,557.13 |
| A1 | 7 | 98 | 2 | 4.29 | 22.74 | 60,678.70 | 3,688,938.86 | 0.00 | -1,010,237.22 |
| A1 | 8 | 94 | 6 | 4.48 | 23.90 | 42,994.75 | 2,821,235.93 | -17,683.95 | -867,702.94 |
| A1 | 9 | 95 | 5 | 4.45 | 22.62 | 42,994.75 | 3,397,021.66 | 0.00 | 575,785.74 |
| A2 | 0 | 100 | 0 | 2.99 | 14.50 | 451,684.87 | 28,982,443.52 | — | — |
| A2 | 1 | 98 | 2 | 3.19 | 15.08 | 451,684.87 | 20,698,497.06 | 0.00 | -8,283,946.46 |
| A2 | 2 | 95 | 5 | 3.59 | 17.68 | 376,019.92 | 17,843,973.41 | -75,664.96 | -2,854,523.65 |
| A2 | 3 | 99 | 1 | 3.90 | 19.12 | 376,019.92 | 13,488,220.67 | 0.00 | -4,355,752.74 |
| A2 | 4 | 94 | 6 | 3.83 | 18.12 | 376,019.92 | 10,953,842.48 | 0.00 | -2,534,378.19 |
| A2 | 5 | 94 | 6 | 4.14 | 19.24 | 351,479.48 | 9,213,287.44 | -24,540.44 | -1,740,555.04 |
| A2 | 6 | 97 | 3 | 3.90 | 16.70 | 351,479.48 | 8,740,136.20 | 0.00 | -473,151.24 |
| A2 | 7 | 96 | 4 | 3.99 | 16.62 | 351,479.48 | 10,562,265.90 | 0.00 | 1,822,129.69 |
| A2 | 8 | 97 | 3 | 4.09 | 16.46 | 351,479.48 | 5,964,873.64 | 0.00 | -4,597,392.25 |
| A2 | 9 | 95 | 5 | 3.74 | 14.68 | 347,821.17 | 5,441,881.82 | -3,658.31 | -522,991.83 |
| C1 | 0 | 100 | 0 | 2.99 | 14.50 | 80,939.26 | 15,589,381.45 | — | — |
| C1 | 1 | 94 | 6 | 3.45 | 17.36 | 80,939.26 | 11,934,546.23 | 0.00 | -3,654,835.22 |
| C1 | 2 | 94 | 6 | 3.69 | 18.88 | 60,678.70 | 11,725,996.40 | -20,260.56 | -208,549.82 |
| C1 | 3 | 98 | 2 | 4.10 | 21.34 | 60,362.28 | 8,360,522.71 | -316.42 | -3,365,473.70 |
| C1 | 4 | 95 | 5 | 4.79 | 25.92 | 60,362.28 | 6,875,710.24 | 0.00 | -1,484,812.47 |
| C1 | 5 | 93 | 7 | 4.91 | 26.84 | 58,544.55 | 4,719,878.08 | -1,817.73 | -2,155,832.16 |
| C1 | 6 | 93 | 7 | 5.22 | 28.76 | 51,594.56 | 3,691,419.74 | -6,950.00 | -1,028,458.34 |
| C1 | 7 | 96 | 4 | 5.62 | 30.52 | 51,594.56 | 3,839,744.06 | 0.00 | 148,324.32 |
| C1 | 8 | 97 | 3 | 5.88 | 32.18 | 51,594.56 | 3,135,505.78 | 0.00 | -704,238.27 |
| C1 | 9 | 99 | 1 | 6.07 | 33.06 | 51,594.56 | 2,331,154.22 | 0.00 | -804,351.56 |
| C2 | 0 | 100 | 0 | 2.99 | 14.50 | 451,684.87 | 28,982,443.52 | — | — |
| C2 | 1 | 96 | 4 | 3.27 | 15.14 | 451,684.87 | 20,684,560.81 | 0.00 | -8,297,882.71 |
| C2 | 2 | 92 | 8 | 3.56 | 16.38 | 451,684.87 | 17,573,557.36 | 0.00 | -3,111,003.45 |
| C2 | 3 | 95 | 5 | 3.67 | 16.82 | 413,791.77 | 14,741,143.97 | -37,893.10 | -2,832,413.39 |
| C2 | 4 | 95 | 5 | 4.06 | 16.82 | 406,286.69 | 11,488,981.76 | -7,505.08 | -3,252,162.21 |
| C2 | 5 | 95 | 5 | 4.20 | 15.98 | 357,659.98 | 13,398,172.21 | -48,626.72 | 1,909,190.46 |
| C2 | 6 | 94 | 6 | 4.31 | 16.72 | 357,659.98 | 12,361,057.94 | 0.00 | -1,037,114.27 |
| C2 | 7 | 91 | 9 | 4.94 | 19.28 | 340,793.57 | 7,196,787.65 | -16,866.40 | -5,164,270.29 |
| C2 | 8 | 95 | 5 | 5.31 | 21.38 | 340,793.57 | 6,590,543.40 | 0.00 | -606,244.25 |
| C2 | 9 | 95 | 5 | 5.20 | 22.08 | 340,793.57 | 6,581,729.68 | 0.00 | -8,813.72 |