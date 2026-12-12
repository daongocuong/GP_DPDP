> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Cây được chọn theo Best Train

AST giữ nguyên thứ tự nhánh, primitive và hằng số. Cây trùng cấu trúc được vẽ chung. [SVG](plots/P15_SELECTED_TREES.svg) · [PNG](plots/P15_SELECTED_TREES.png) · [Best history](BEST_TREE_HISTORY.csv).

## A1 · G8/M5

Hash **47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef**. Depth **5**, nodes **23**. Train J **42994.74888888888888888888889**, distance **779.3 km**, tardiness **15422.0 giây**. [Quyết định chọn cây](../../../ablation_instance9_matrix_parallel/runs/w16/A1/official_training/selection_decision.json) · [Receipt Train](../../../ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef/rollout_summary.json) · [AST](trees/A1_selected_AST.json).

~~~text
(((delta_tardiness_seconds * delta_tardiness_seconds) - (new_order_slack_seconds + min_residual_capacity)) - ((new_order_slack_seconds + (0.783 - (delta_tardiness_seconds + delta_tardiness_seconds))) / (((delta_tardiness_seconds - delta_waiting_seconds) * min_residual_capacity) - delta_distance_km)))
~~~

| Loại | Số lần xuất hiện |
|---|---|
| Terminal | delta_distance_km × 1, delta_tardiness_seconds × 5, delta_waiting_seconds × 1, new_order_slack_seconds × 2, min_residual_capacity × 2, const × 1 |
| Primitive | + × 3, − × 5, × × 2, ÷ × 1 |

| Vị trí | Event | Cha 1 | Cha 2 |
|---|---|---|---|
| G8/M5 | mutation_only | G7/M74 · 53867fdab042 | — |
| G9/M0 | elite | G8/M5 · 47747697604f | — |

Các dòng trên là toàn bộ vị trí có selected genotype và các cạnh cha trực tiếp. Bảng best history chứa hash đầy đủ và đường dẫn dữ liệu.

## A2 · G9/M91

Hash **e9c6b3eccd475c1c604416830dcdd3cc15adf5061d1b62c978814ca0bb18da99**. Depth **5**, nodes **27**. Train J **347821.1666666666666666666667**, distance **897.5 km**, tardiness **125151.0 giây**. [Quyết định chọn cây](../../../ablation_instance9_matrix_parallel/runs/w16/A2/official_training/selection_decision.json) · [Receipt Train](../../../ablation_instance9_matrix_parallel/runs/w16/A2/rollouts/train/e9c6b3eccd475c1c604416830dcdd3cc15adf5061d1b62c978814ca0bb18da99/rollout_summary.json) · [AST](trees/A2_selected_AST.json).

~~~text
(((delta_tardiness_seconds - delta_distance_km) - ((1.395 + new_order_slack_seconds) + (new_order_slack_seconds / -1.341))) - ((delta_waiting_seconds / (min_residual_capacity * min_residual_capacity)) + (((new_order_slack_seconds - delta_tardiness_seconds) - delta_tardiness_seconds) + (min_residual_capacity - delta_tardiness_seconds))))
~~~

| Loại | Số lần xuất hiện |
|---|---|
| Terminal | delta_distance_km × 1, delta_tardiness_seconds × 4, delta_waiting_seconds × 1, new_order_slack_seconds × 3, min_residual_capacity × 3, const × 2 |
| Primitive | + × 4, − × 6, × × 1, ÷ × 2 |

| Vị trí | Event | Cha 1 | Cha 2 |
|---|---|---|---|
| G9/M91 | crossover_only | G8/M82 · 6ff3d857659d | G8/M47 · cf6242cacd9b |

Các dòng trên là toàn bộ vị trí có selected genotype và các cạnh cha trực tiếp. Bảng best history chứa hash đầy đủ và đường dẫn dữ liệu.

~~~text
(((new_order_slack_seconds / ((delta_distance_km - delta_waiting_seconds) - (delta_tardiness_seconds * new_order_slack_seconds))) - (((delta_distance_km * delta_distance_km) + new_order_slack_seconds) + (new_order_slack_seconds / -1.341))) - (((-1.102 + new_order_slack_seconds) / (delta_tardiness_seconds * min_residual_capacity)) + (delta_waiting_seconds - delta_tardiness_seconds)))
~~~

| Loại | Số lần xuất hiện |
|---|---|
| Terminal | delta_distance_km × 3, delta_tardiness_seconds × 3, delta_waiting_seconds × 2, new_order_slack_seconds × 5, min_residual_capacity × 1, const × 2 |
| Primitive | + × 4, − × 5, × × 3, ÷ × 3 |

| Vị trí | Event | Cha 1 | Cha 2 |
|---|---|---|---|
| G6/M61 | crossover_only | G5/M84 · 5da3d59d586d | G5/M34 · 653ce3b07501 |
| G7/M0 | elite | G6/M61 · a1329b5a2266 | — |
| G8/M0 | elite | G7/M0 · a1329b5a2266 | — |
| G8/M53 | reproduction | G7/M0 · a1329b5a2266 | — |
| G9/M0 | elite | G8/M0 · a1329b5a2266 | — |

Các dòng trên là toàn bộ vị trí có selected genotype và các cạnh cha trực tiếp. Bảng best history chứa hash đầy đủ và đường dẫn dữ liệu.

~~~text
(delta_tardiness_seconds + (((delta_tardiness_seconds + (delta_distance_km + min_residual_capacity)) - (delta_distance_km - (delta_distance_km / ((delta_tardiness_seconds + 0.157) + min_residual_capacity)))) / new_order_slack_seconds))
~~~

| Loại | Số lần xuất hiện |
|---|---|
| Terminal | delta_distance_km × 3, delta_tardiness_seconds × 3, delta_waiting_seconds × 0, new_order_slack_seconds × 1, min_residual_capacity × 2, const × 1 |
| Primitive | + × 5, − × 2, × × 0, ÷ × 2 |

| Vị trí | Event | Cha 1 | Cha 2 |
|---|---|---|---|
| G7/M75 | crossover_only | G6/M40 · b6b528c6b1dd | G6/M51 · 813881feb6f8 |
| G8/M0 | elite | G7/M75 · 0e70bd75e9d5 | — |
| G8/M52 | reproduction | G7/M75 · 0e70bd75e9d5 | — |
| G9/M0 | elite | G8/M0 · 0e70bd75e9d5 | — |
| G9/M85 | reproduction | REPLAY_REQUIRED · 0e70bd75e9d5 · ứng viên G8/M0, G8/M52 | — |

Các dòng trên là toàn bộ vị trí có selected genotype và các cạnh cha trực tiếp. Bảng best history chứa hash đầy đủ và đường dẫn dữ liệu.

## C1 · G6/M61

Hash **a1329b5a2266bf3f9da195d651b9195cb274f99eeb99f463b097c96d055e33d5**. Depth **5**, nodes **31**. Train J **51594.55555555555555555555556**, distance **820.0 km**, tardiness **18515.0 giây**. [Quyết định chọn cây](../../../ablation_instance9_matrix_parallel/runs/w16/C1/official_training/selection_decision.json) · [Receipt Train](../../../ablation_instance9_matrix_parallel/runs/w16/C1/rollouts/train/a1329b5a2266bf3f9da195d651b9195cb274f99eeb99f463b097c96d055e33d5/rollout_summary.json) · [AST](trees/C1_selected_AST.json).

~~~text
(((new_order_slack_seconds / ((delta_distance_km - delta_waiting_seconds) - (delta_tardiness_seconds * new_order_slack_seconds))) - (((delta_distance_km * delta_distance_km) + new_order_slack_seconds) + (new_order_slack_seconds / -1.341))) - (((-1.102 + new_order_slack_seconds) / (delta_tardiness_seconds * min_residual_capacity)) + (delta_waiting_seconds - delta_tardiness_seconds)))
~~~

| Loại | Số lần xuất hiện |
|---|---|
| Terminal | delta_distance_km × 3, delta_tardiness_seconds × 3, delta_waiting_seconds × 2, new_order_slack_seconds × 5, min_residual_capacity × 1, const × 2 |
| Primitive | + × 4, − × 5, × × 3, ÷ × 3 |

| Vị trí | Event | Cha 1 | Cha 2 |
|---|---|---|---|
| G6/M61 | crossover_only | G5/M84 · 5da3d59d586d | G5/M34 · 653ce3b07501 |
| G7/M0 | elite | G6/M61 · a1329b5a2266 | — |
| G8/M0 | elite | G7/M0 · a1329b5a2266 | — |
| G8/M53 | reproduction | G7/M0 · a1329b5a2266 | — |
| G9/M0 | elite | G8/M0 · a1329b5a2266 | — |

Các dòng trên là toàn bộ vị trí có selected genotype và các cạnh cha trực tiếp. Bảng best history chứa hash đầy đủ và đường dẫn dữ liệu.

## C2 · G7/M75

Hash **0e70bd75e9d508bbeae3d9cfa464f2b5ab284ab3542511cde89480fd1935903e**. Depth **7**, nodes **19**. Train J **340793.5711111111111111111111**, distance **912.3 km**, tardiness **122620.0 giây**. [Quyết định chọn cây](../../../dvrpsim/gp_runs/dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05/official_training/selection_decision.json) · [Receipt Train](../../../dvrpsim/gp_runs/dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05/rollouts/train/0e70bd75e9d508bbeae3d9cfa464f2b5ab284ab3542511cde89480fd1935903e/rollout_summary.json) · [AST](trees/C2_selected_AST.json).

~~~text
(delta_tardiness_seconds + (((delta_tardiness_seconds + (delta_distance_km + min_residual_capacity)) - (delta_distance_km - (delta_distance_km / ((delta_tardiness_seconds + 0.157) + min_residual_capacity)))) / new_order_slack_seconds))
~~~

| Loại | Số lần xuất hiện |
|---|---|
| Terminal | delta_distance_km × 3, delta_tardiness_seconds × 3, delta_waiting_seconds × 0, new_order_slack_seconds × 1, min_residual_capacity × 2, const × 1 |
| Primitive | + × 5, − × 2, × × 0, ÷ × 2 |

| Vị trí | Event | Cha 1 | Cha 2 |
|---|---|---|---|
| G7/M75 | crossover_only | G6/M40 · b6b528c6b1dd | G6/M51 · 813881feb6f8 |
| G8/M0 | elite | G7/M75 · 0e70bd75e9d5 | — |
| G8/M52 | reproduction | G7/M75 · 0e70bd75e9d5 | — |
| G9/M0 | elite | G8/M0 · 0e70bd75e9d5 | — |
| G9/M85 | reproduction | REPLAY_REQUIRED · 0e70bd75e9d5 · ứng viên G8/M0, G8/M52 | — |

Các dòng trên là toàn bộ vị trí có selected genotype và các cạnh cha trực tiếp. Bảng best history chứa hash đầy đủ và đường dẫn dữ liệu.

