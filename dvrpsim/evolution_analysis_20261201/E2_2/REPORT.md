> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# GP–DPDP E2.2 — Quỹ đạo tiến hóa và phân kỳ quần thể

Ngày 01/12/2026 (Asia/Bangkok) · Instance 9 · GP seed 42 · simulator seed 0.

## Kết luận

| # | Câu hỏi | Trạng thái | Kết quả |
|---:|---|---|---|
| 01 | Thứ hạng khi Train55 → Train75 | **VERIFIED** | Spearman 0,9904, Kendall τ-b 0,9407. Top 1 đổi M26 → M8. |
| 07 | Terminal và primitive được giữ | **VERIFIED** | Mọi terminal và primitive vẫn xuất hiện ở G9 trong từng run. Tỷ lệ thay đổi theo run. |
| 08 | Nguồn gốc selected genotype | **VERIFIED** | Đều vắng mặt ở G0. A1 xuất hiện qua mutation-only, năm run còn lại qua crossover-only. |
| 09 | Train tốt lên nhưng ngoài Train giảm theo G | **BLOCKED** | Best Train J đều cải thiện. Mỗi run chỉ có Test25 của cây được chọn và thiếu Validation theo generation. |

Bằng chứng và giới hạn theo câu hỏi nằm trong [ma trận giả thuyết](HYPOTHESIS_EVIDENCE_MATRIX.csv).

## G0 — cùng genotype, hai Train split

Spearman **0,9904**, Kendall **τ-b 0,9407**. 55 cây tăng hạng, 25 giảm hạng và 20 giữ hạng. Top 1/5/10/20 trùng **0 / 4 / 8 / 19** cây. G0/M26 từ hạng 1 xuống 12, còn G0/M8 lên đầu Train75. Các run cùng split khớp G0 J và thành phần điểm theo từng cây. [Scatter rank](plots/P01_G0_RANK_CORRELATION.svg) · [Rank shift](plots/P02_G0_RANK_SHIFT.svg) · [Dữ liệu theo cây](G0_RANK_COMPARISON.csv).

Fitness rank dùng competition rank theo Decimal J. Spearman dùng average ranks cho ties, Kendall dùng τ-b. Top-K lấy K hash theo khóa của source (J, nodes, canonical AST). Shift dương là tăng hạng. Khi bằng shift, xếp member ID tăng dần trong danh sách top 10.

| Phân bố G0 | Train55 min / Q1 / median / Q3 / max | Train75 min / Q1 / median / Q3 / max |
|---|---|---|
| Distance (km) | 246,1 / 718,5 / 830,4 / 868,2 / 899,1 | 317,1 / 945,0 / 1.109,5 / 1.159,6 / 1.203,0 |
| Tardiness (giây) | 29.087,0 / 1.124.073,2 / 6.777.579,0 / 8.385.541,0 / 10.648.820,0 | 162.534,0 / 1.963.485,8 / 13.002.699,5 / 15.697.315,0 / 19.475.188,0 |

| Phương pháp | Depth | n | Median rank Train55 | Median rank Train75 | Median shift |
|---|---:|---:|---:|---:|---:|
| Full | 2 | 17 | 59,0 | 58,0 | 1,0 |
| Full | 3 | 16 | 54,5 | 52,5 | 1,0 |
| Full | 4 | 17 | 38,0 | 36,0 | 1,0 |
| Grow | 2 | 17 | 53,0 | 52,0 | 1,0 |
| Grow | 3 | 17 | 52,0 | 57,0 | 0,0 |
| Grow | 4 | 16 | 57,0 | 56,0 | 0,5 |

| # | Tăng hạng, Train55 → Train75 | Giảm hạng, Train55 → Train75 |
|---:|---|---|
| 1 | M22 (Full d3) · 65 → 55 | M31 (Grow d3) · 70 → 86 |
| 2 | M32 (Full d4) · 71 → 64 | M67 (Grow d3) · 53 → 67 |
| 3 | M6 (Full d2) · 44 → 38 | M93 (Grow d2) · 53 → 67 |
| 4 | M92 (Full d4) · 43 → 37 | M26 (Full d4) · 1 → 12 |
| 5 | M99 (Grow d2) · 44 → 38 | M50 (Full d4) · 13 → 24 |
| 6 | M44 (Full d4) · 58 → 53 | M43 (Grow d3) · 33 → 43 |
| 7 | M83 (Grow d4) · 34 → 29 | M85 (Grow d3) · 32 → 41 |
| 8 | M2 (Full d4) · 93 → 89 | M91 (Grow d3) · 52 → 57 |
| 9 | M15 (Grow d2) · 56 → 52 | M29 (Grow d4) · 41 → 45 |
| 10 | M74 (Full d4) · 37 → 33 | M86 (Full d4) · 40 → 44 |

Hai Train split có số đơn khác nhau. So sánh thứ hạng trên cùng cây cho biết fitness order thay đổi ra sao. Độ chênh raw J giữa hai split không đo mức cải thiện của thuật toán.

## Quỹ đạo quần thể G0–G9

| Run | Best G0 | Best cuối | Cải thiện best-so-far | Genotype riêng G9 / thấp nhất | Mean depth G0 → G9 | Mean nodes G0 → G9 | Max nodes toàn run |
|---|---:|---:|---:|---:|---:|---:|---:|
| A1 | 80.939,26 | 42.994,75 | 46,88% | 95 / 94 | 2,99 → 4,45 | 14,50 → 22,62 | 39 |
| A2 | 451.684,87 | 347.821,17 | 22,99% | 95 / 94 | 2,99 → 3,74 | 14,50 → 14,68 | 39 |
| C1 | 80.939,26 | 51.594,56 | 36,26% | 99 / 93 | 2,99 → 6,07 | 14,50 → 33,06 | 67 |
| C2 | 451.684,87 | 340.793,57 | 24,55% | 95 / 91 | 2,99 → 5,20 | 14,50 → 22,08 | 63 |

Cải thiện là (best G0 − best-so-far) / best G0 trong cùng split. Các phân vị nội suy tuyến tính tại (n−1)p. SD dùng quần thể 100 vị trí. Cột unique_* dùng một đại diện mỗi hash. new_vs_previous đếm hash vắng ở G trước, never_seen_before xét toàn bộ lịch sử. [Metrics](GENERATION_METRICS.csv) · [Best history](BEST_TREE_HISTORY.csv).

| Event | Số event | Hash cuối khác parent1 | Hash cuối bằng parent1 |
|---|---:|---:|---:|
| elite | 54 | 0 | 54 |
| reproduction | 733 | 0 | 733 |
| crossover_only | 2947 | 2788 | 159 |
| mutation_only | 312 | 298 | 14 |
| crossover_and_mutation | 1354 | 1349 | 5 |

Khi chỉ một operator được gọi, hash cuối khác parent1 xác nhận thay đổi genotype ròng do operator đó. Hash bằng nhau có thể do fallback hoặc do phép thay cho ra cùng cấu trúc. Với cả hai operator, tác động riêng là **REPLAY_REQUIRED**. [Thống kê operator](OPERATOR_STATISTICS.csv).

### Terminal và primitive

| Terminal | Định nghĩa theo source | Tỷ lệ member G0 | Tỷ lệ member G9, min–max theo run |
|---|---|---:|---:|
| delta_distance_km | Quãng đường dự kiến còn lại của mọi xe sau chèn trừ trước chèn, km. | 72% | 46–91% |
| delta_tardiness_seconds | Tổng tardiness dự báo theo đơn gốc sau chèn trừ trước chèn, giây. Dùng thời điểm đến giao muộn nhất và phần dương so với hạn. | 66% | 86–97% |
| delta_waiting_seconds | Thay đổi tổng thời gian chờ dự báo của mọi xe, vehicle-seconds. | 66% | 61–93% |
| new_order_slack_seconds | Hạn giao đơn mới trừ thời điểm đến giao muộn nhất dự báo của các item đã nhận trong đơn, giây. | 72% | 56–95% |
| min_residual_capacity | Dung lượng còn lại nhỏ nhất của xe được chọn qua trạng thái hiện tại và các bước dỡ/nạp trên tuyến, đơn vị pallet chuẩn. | 78% | 61–94% |
| const | Hằng số thực hữu hạn tại node lá. Đếm chung theo loại, giữ từng giá trị nguyên gốc trong AST. | 68% | 52–96% |

Bốn phép toán +, −, ×, ÷ dùng thứ tự hai nhánh AST. Protected division trả tử số nếu |mẫu số| ≤ 1e−9. Evaluator chặn trị tuyệt đối tại 10¹² và từ chối giá trị nonfinite. Tỷ lệ terminal là phần member có ít nhất một node loại đó. Share primitive dùng tổng node primitive làm mẫu số.

| Primitive | Share G0 | Share G9, min–max theo run |
|---|---:|---:|
| + | 23,3% | 22,3–39,3% |
| − | 27,3% | 25,4–45,9% |
| × | 25,5% | 12,0–16,8% |
| ÷ | 24,0% | 12,1–25,3% |

Mọi feature và primitive hiện diện trong quần thể G9 của mỗi run. Tần suất cấu trúc chưa cho biết terminal nào quyết định hành động. [FEATURE_UNITS](../../../ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py#L18) · [extract_features](../../../ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py#L245) · [TreeRanker](../../../ablation_instance9_e1/e0_isolated/NEW/dpdp_gp.py#L138).

## Phân kỳ theo cặp

| Cặp | Lệch hash đầu | Lệch parent hash đầu | Lệch tournament winner đầu | Số vị trí khác hash, G0 → G9 |
|---|---|---|---|---|
| A1/A2 | G1/M0 | G1/M0 | G1/M1 | 0, 99, 100, 100, 100, 100, 100, 100, 100, 100 |

Jaccard dùng giao/hợp trên hash duy nhất. Top-K dùng thứ hạng riêng của mỗi split. Total variation của histogram depth/nodes là nửa tổng chênh lệch tỷ lệ tuyệt đối. Wasserstein là trung bình độ lệch giữa hai vector đã sắp. Chênh lệch có dấu dùng B trừ A. Hai event tính khác nếu một trường chỉ hiện diện ở một bên. JSON lưu log theo event, cửa sổ trước/sau điểm lệch, AST/fitness cha con và RNG theo transition. [Bảng cặp](PAIRWISE_DIVERGENCE.csv) · [Bằng chứng phân kỳ](FIRST_DIVERGENCE_EVENTS.json).

Elite G1/M0 dùng G0/M26 ở Train55 và G0/M8 ở Train75. Tournament đầu tiên khác ở G1/M1, cả sample hash và winner. Cùng RNG đầu G1 có thể cho hash khác khi cùng chỉ số được ánh xạ lên ranked list đã đổi theo fitness. Mutation draw khác từ M1 và crossover draw khác từ M2. Mỗi cặp khác 99/100 vị trí tại G1 và 100/100 từ G2 trở đi.

| Cặp và vị trí | Cha 1 / Cha 2 | Crossover draw | Mutation draw | Child depth/nodes A → B |
|---|---|---:|---:|---|

Cả hai operator được gọi tại điểm lệch. Con depth 6 vượt cap A. Source áp cap trong validate crossover và trong validate/độ sâu cây Grow của mutation. Log không ghi AST trung gian nên cơ chế chính xác cần replay. Ngay member sau, cả tournament và draws đã lệch. G1 khác lần lượt 95 và 62 vị trí, sau đó khác phần lớn vị trí. [Source crossover và mutation](../../../ablation_instance9_e1/e0_isolated/NEW/dpdp_gp.py#L218).

## Cây được chọn và hiệu quả ngoài Train

| Run | Lần đầu | Event | Depth/nodes | Distance (km) | Tardiness (giây) |
|---|---|---|---:|---:|---:|
| A1 | G8/M5 | mutation_only | 5/23 | 779,3 | 15.422,0 |
| A2 | G9/M91 | crossover_only | 5/27 | 897,5 | 125.151,0 |
| C1 | G6/M61 | crossover_only | 5/31 | 820,0 | 18.515,0 |
| C2 | G7/M75 | crossover_only | 7/19 | 912,3 | 122.620,0 |

## Hình và khả năng tái lập

- P01 G0 RANK CORRELATION · [PNG](plots/P01_G0_RANK_CORRELATION.png) · [SVG](plots/P01_G0_RANK_CORRELATION.svg)
- P02 G0 RANK SHIFT · [PNG](plots/P02_G0_RANK_SHIFT.png) · [SVG](plots/P02_G0_RANK_SHIFT.svg)
- P03 BEST FITNESS EVOLUTION · [PNG](plots/P03_BEST_FITNESS_EVOLUTION.png) · [SVG](plots/P03_BEST_FITNESS_EVOLUTION.svg)
- P04 MEDIAN FITNESS EVOLUTION · [PNG](plots/P04_MEDIAN_FITNESS_EVOLUTION.png) · [SVG](plots/P04_MEDIAN_FITNESS_EVOLUTION.svg)
- P05 FITNESS BOXPLOT · [PNG](plots/P05_FITNESS_BOXPLOT.png) · [SVG](plots/P05_FITNESS_BOXPLOT.svg)
- P06 TREE DEPTH EVOLUTION · [PNG](plots/P06_TREE_DEPTH_EVOLUTION.png) · [SVG](plots/P06_TREE_DEPTH_EVOLUTION.svg)
- P07 TREE NODES EVOLUTION · [PNG](plots/P07_TREE_NODES_EVOLUTION.png) · [SVG](plots/P07_TREE_NODES_EVOLUTION.svg)
- P08 POPULATION DIVERSITY · [PNG](plots/P08_POPULATION_DIVERSITY.png) · [SVG](plots/P08_POPULATION_DIVERSITY.svg)
- P09 TERMINAL FREQUENCY · [PNG](plots/P09_TERMINAL_FREQUENCY.png) · [SVG](plots/P09_TERMINAL_FREQUENCY.svg)
- P10 PRIMITIVE FREQUENCY · [PNG](plots/P10_PRIMITIVE_FREQUENCY.png) · [SVG](plots/P10_PRIMITIVE_FREQUENCY.svg)
- P11 PAIRWISE POSITION OVERLAP · [PNG](plots/P11_PAIRWISE_POSITION_OVERLAP.png) · [SVG](plots/P11_PAIRWISE_POSITION_OVERLAP.svg)
- P12 PAIRWISE GENOTYPE SIMILARITY · [PNG](plots/P12_PAIRWISE_GENOTYPE_SIMILARITY.png) · [SVG](plots/P12_PAIRWISE_GENOTYPE_SIMILARITY.svg)
- P13 FIRST DIVERGENCE · [PNG](plots/P13_FIRST_DIVERGENCE.png) · [SVG](plots/P13_FIRST_DIVERGENCE.svg)
- P14 DISTANCE TARDINESS EVOLUTION · [PNG](plots/P14_DISTANCE_TARDINESS_EVOLUTION.png) · [SVG](plots/P14_DISTANCE_TARDINESS_EVOLUTION.svg)
- P15 SELECTED TREES · [PNG](plots/P15_SELECTED_TREES.png) · [SVG](plots/P15_SELECTED_TREES.svg)

Mã và hướng dẫn tái lập ở [analysis_scripts](analysis_scripts/README.md). [Kế hoạch E2.3](E2_3_REPLAY_PLAN.md) mô tả các kiểm tra tiếp theo. E2.2 dừng sau phân tích artifact đã lưu.
