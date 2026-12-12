> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Phả hệ cây được chọn

DAG nối member ID qua từng generation, giữ cả hai cha của crossover. Cạnh donor ghi riêng mức giữ vật liệu AST sau mutation: RETAINED, PARTLY_RETAINED, INSERTED_THEN_REPLACED hoặc TOURNAMENT_ONLY. Train J, depth, nodes và terminal counts của toàn bộ tổ tiên nằm ở [ANCESTOR_DAGS.json](lineage_graphs/ANCESTOR_DAGS.json). Mức thay đổi J được đo với parent1 cùng run. Mọi ancestor trên đường đi được giữ dù fitness xấu đi.

| Run | G/M được chọn | Tổ tiên gồm cây đích / cạnh | Genotype được chọn | Hình DAG | AST và cha trực tiếp |
|---|---|---:|---|---|---|
| A1 | G8/M5 | 48 / 53 | 47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef | [SVG](lineage_graphs/A1_SELECTED_DAG.svg) · [PNG](lineage_graphs/A1_SELECTED_DAG.png) | [SVG](trees/A1_SELECTED_AST.svg) · [PNG](trees/A1_SELECTED_AST.png) |
| A2 | G9/M91 | 117 / 152 | e9c6b3eccd475c1c604416830dcdd3cc15adf5061d1b62c978814ca0bb18da99 | [SVG](lineage_graphs/A2_SELECTED_DAG.svg) · [PNG](lineage_graphs/A2_SELECTED_DAG.png) | [SVG](trees/A2_SELECTED_AST.svg) · [PNG](trees/A2_SELECTED_AST.png) |
| C1 | G6/M61 | 39 / 46 | a1329b5a2266bf3f9da195d651b9195cb274f99eeb99f463b097c96d055e33d5 | [SVG](lineage_graphs/C1_SELECTED_DAG.svg) · [PNG](lineage_graphs/C1_SELECTED_DAG.png) | [SVG](trees/C1_SELECTED_AST.svg) · [PNG](trees/C1_SELECTED_AST.png) |
| C2 | G7/M75 | 64 / 80 | 0e70bd75e9d508bbeae3d9cfa464f2b5ab284ab3542511cde89480fd1935903e | [SVG](lineage_graphs/C2_SELECTED_DAG.svg) · [PNG](lineage_graphs/C2_SELECTED_DAG.png) | [SVG](trees/C2_SELECTED_AST.svg) · [PNG](trees/C2_SELECTED_AST.png) |

## Event cải thiện và event suy giảm trong mỗi DAG

Delta là J cha 1 trừ J con. Event crossover + mutation có delta ở endpoint của chuỗi. Các event giảm fitness vẫn xuất hiện trong DAG tổ tiên của cây đích, qua một hoặc cả hai vai trò cha. Cạnh donor không còn vật liệu được đánh dấu riêng.

| Run | Event cải thiện lớn nhất · ΔJ | Event suy giảm lớn nhất có hậu duệ là cây được chọn · ΔJ |
|---|---|---|
| A1 | G1/M2 (crossover_only) · 1.476.894,28 | G2/M2 (crossover_only) · -756.690,52 |
| A2 | G1/M61 (crossover_only) · 28.330.502,94 | G1/M75 (crossover_plus_mutation) · -43.073.905,58 |
| C1 | G2/M55 (crossover_plus_mutation) · 10.986.278,38 | G1/M68 (crossover_only) · -1.202.034,97 |
| C2 | G2/M82 (crossover_only) · 35.225.328,51 | G1/M59 (crossover_plus_mutation) · -28.679.196,18 |

## Subtree còn nguyên cấu trúc qua nhiều thế hệ

Mỗi dây truy ngược dùng đường dẫn thực của recipient và donor, cùng hash AST tại mọi bước. Ví dụ dưới đây chọn subtree nhiều node nhất trong nhóm đi xa nhất về trước của từng cây. Phân tích bao gồm các path không thay đổi và các path đổi vị trí qua donor. [Đường dẫn và hash cho mọi subtree của cây được chọn](trees/SELECTED_SUBTREE_PROVENANCE.json).

| Run | Path ở cây được chọn | Công thức subtree | Số transition giữ nguyên | G/M sớm nhất và path |
|---|---|---|---:|---|
| A1 | 0.1 | (new_order_slack_seconds + min_residual_capacity) | 8 | G0/M26:1.0.1 (G0) |
| A2 | 0.1 | ((1.395 + new_order_slack_seconds) + (new_order_slack_seconds / -1.341)) | 9 | G0/M8:0.1 (G0) |
| C1 | 0.0.1.1 | (delta_tardiness_seconds * new_order_slack_seconds) | 6 | G0/M6:1 (G0) |
| C2 | 1.0.1.1.1.0 | (delta_tardiness_seconds + 0.157) | 5 | G2/M54:0.1.0 (GROW_MUTATION) |