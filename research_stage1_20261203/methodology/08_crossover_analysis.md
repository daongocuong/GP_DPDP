> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# 8. Cơ chế và mức độ lai ghép thực tế

A1–C2 dùng Pop100, 10 generation đánh giá G0–G9, 9 transition, tournament 3, elitism 1, \(p_c=0.8\), \(p_m=0.3\), GP seed 42 và simulator seed 0. Trên mỗi slot không elite, hai phép thử Bernoulli danh nghĩa tạo \(0.8(1-0.3)=0.56\) chỉ crossover, \((1-0.8)0.3=0.06\) chỉ mutation, \(0.8(0.3)=0.24\) cả hai và \(0.2(0.7)=0.14\) reproduction. Draw mutation thực tế được lấy sau thao tác crossover và các retry, nên thay cap làm RNG trajectory có thể phân kỳ dù probability giữ nguyên.

E2.3 đã đối chiếu 54 transitions, 5.400 offspring positions, hash AST và RNG after; 54 elite, 5.346 non-elite gồm 2.947 crossover-only, 312 mutation-only, 1.354 cả hai và 733 reproduction. Crossover gọi 4.301 lần (80,45% non-elite), 4.060 đổi hash ngay sau crossover (94,40% calls), 241 giữ hash, 328 attempt bị từ chối trên 4.629 lượt thử và 0 fallback. Mutation gọi 1.666 lần, 1.612 đổi hash, 54 giữ hash, 0 fallback. Một lời gọi success có một accepted attempt, kể cả trường hợp cây giống đầu vào. Các rejected attempts là lần thử nội bộ, không phải run invalid. Tách effect riêng qua trung gian đối với genotype; intermediate rollout J thường không có.

Crossover 0,8 là tần suất đặt cao trên các slot non-elite. Cấu hình hiện tại và single GP seed không xác định 0,8 tối ưu hoặc có lợi hơn các mức khác. Changed genotype không kéo theo changed behavior hay improved J. Test25 đã quan sát, cần giữ riêng khỏi quyết định cấu hình về sau.

Nguồn `dvrpsim/evolution_analysis_20261201/RUN_INVENTORY.csv`, `E2_2/GENERATION_METRICS.csv`, `E2_3/OPERATOR_EFFECTIVENESS.csv`, `E2_3/REPLAY_TRANSITIONS.csv` và `E2_3/lineage_graphs/ANCESTOR_DAGS.json`.

| Run | Operator | Calls | Accepted | Changed | Unchanged | Attempts | Reject | Reject depth | Reject nodes | Fallback |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | crossover | 719 | 719 | 677 | 42 | 841 | 122 | 122 | 0 | 0 |
| A1 | mutation | 267 | 267 | 259 | 8 | 267 | 0 | 0 | 0 | 0 |
| A2 | crossover | 712 | 712 | 666 | 46 | 827 | 115 | 115 | 0 | 0 |
| A2 | mutation | 244 | 244 | 237 | 7 | 244 | 0 | 0 | 0 | 0 |
| C1 | crossover | 726 | 726 | 694 | 32 | 746 | 20 | 20 | 0 | 0 |
| C1 | mutation | 297 | 297 | 283 | 14 | 297 | 0 | 0 | 0 | 0 |
| C2 | crossover | 709 | 709 | 665 | 44 | 734 | 25 | 25 | 0 | 0 |
| C2 | mutation | 282 | 282 | 276 | 6 | 282 | 0 | 0 | 0 | 0 |
| Total | crossover | 4301 | 4301 | 4060 | 241 | 4629 | 328 | 327 | 1 | 0 |
| Total | mutation | 1666 | 1666 | 1612 | 54 | 1666 | 0 | 0 | 0 | 0 |

| Run | Train đơn | Best G0→G9 | Mean G0→G9 | Median G0→G9 | Unique min | Unique G9 | Mean nodes G0 | Mean nodes G9 | Max nodes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | 55 | 80,939.3 → 42,994.7 | 1.55894e+07 → 3.39702e+06 | 1.88268e+07 → 85,900.3 | 94 | 95 | 14.5 | 22.62 | 39 |
| A2 | 75 | 451,685 → 347,821 | 2.89824e+07 → 5.44188e+06 | 3.61188e+07 → 491,770 | 94 | 95 | 14.5 | 14.68 | 39 |
| C1 | 55 | 80,939.3 → 51,594.6 | 1.55894e+07 → 2.33115e+06 | 1.88268e+07 → 101,230 | 93 | 99 | 14.5 | 33.06 | 67 |
| C2 | 75 | 451,685 → 340,794 | 2.89824e+07 → 6.58173e+06 | 3.61188e+07 → 464,219 | 91 | 95 | 14.5 | 22.08 | 63 |


## Hình minh họa

- [Tỷ lệ sử dụng operator theo 5.346 slot](../figures/evolution/operator_calls.svg) ([PDF](../figures/evolution/operator_calls.pdf), [PNG](../figures/evolution/operator_calls.png)). 54 elite được loại khỏi mẫu số; có 54 elite trong 5.400 slot.
- [Tỷ lệ crossover đổi genotype theo cấu hình](../figures/evolution/crossover_changed.svg) ([PDF](../figures/evolution/crossover_changed.pdf), [PNG](../figures/evolution/crossover_changed.png)). Tổng 4.060/4.301; không đo thay đổi phenotype.
- [Best Train J theo generation](../figures/evolution/best_j.svg) ([PDF](../figures/evolution/best_j.pdf), [PNG](../figures/evolution/best_j.png)). G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse.
- [Mean và median Train J theo generation](../figures/evolution/mean_median_j.svg) ([PDF](../figures/evolution/mean_median_j.pdf), [PNG](../figures/evolution/mean_median_j.png)). G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse.
- [Unique genotype theo generation](../figures/evolution/unique.svg) ([PDF](../figures/evolution/unique.pdf), [PNG](../figures/evolution/unique.png)). G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse.
- [Mean và max depth theo generation](../figures/evolution/depth.svg) ([PDF](../figures/evolution/depth.pdf), [PNG](../figures/evolution/depth.png)). G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse.
- [Mean và max nodes theo generation](../figures/evolution/nodes.svg) ([PDF](../figures/evolution/nodes.pdf), [PNG](../figures/evolution/nodes.png)). G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse.
- [Crossover attempts bị loại theo cấu hình](../figures/evolution/crossover_rejected.svg) ([PDF](../figures/evolution/crossover_rejected.pdf), [PNG](../figures/evolution/crossover_rejected.png)). 328 reject, 0 fallback; 327 depth, 1 node theo replay.
- [DAG đầy đủ của cây tốt nhất A1](../figures/evolution/a1_lineage.svg) ([PDF](../figures/evolution/a1_lineage.pdf), [PNG](../figures/evolution/a1_lineage.png)). Full stored ancestor DAG; vị trí cùng hash vẫn tách theo ID.
