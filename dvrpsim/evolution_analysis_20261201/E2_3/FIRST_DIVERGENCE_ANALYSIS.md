> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# First divergence · Replay đã đối chiếu

Path dùng chỉ số nhánh từ root, 0 là trái, 1 là phải. Rank index của tournament bắt đầu từ 0. Ghi rank index riêng với member ID vì stable sort có thể đưa cùng index tới cá thể khác khi đổi Train split. SHA RNG theo call và bit draws trong [log nén](OPERATOR_ATTEMPTS.jsonl.gz). AST và subtree tham chiếu bằng SHA trong [kho AST](trees/AST.sqlite). [Cửa sổ sự kiện và ranked lists](trees/FOCAL_REPLAY_CASES.json).

Cùng G0 và RNG sau G0. Stable sort dùng Decimal Train J, số nodes và canonical AST. Lấy mẫu có hoàn lại theo chỉ số trong ranked list. Phần tử đầu đổi từ G0/M26 sang G0/M8, nên G1/M0 là elite khác hash dù chưa có lần gọi RNG.

| Run | G1 member | Rank indices tournament P1 / P2 | Sampled G0 member IDs P1 / P2 | Winner P1 / P2 | Event |
|---|---|---|---|---|---|
| A1 | M0 | — | — | M26 | elite |
| A2 | M0 | — | — | M8 | elite |
| A1 | M1 | [19, 68, 41] / [81, 97, 83] | [96, 35, 70] / [23, 97, 79] | M96 / M23 | crossover |
| A2 | M1 | [19, 68, 41] / [81, 97, 83] | [19, 75, 70] / [66, 97, 81] | M19 / M66 | crossover, mutation |
| A1 | M2 | [55, 93, 30] / [11, 55, 14] | [15, 95, 80] / [4, 15, 71] | M80 / M4 | crossover |
| A2 | M2 | [39, 85, 94] / [22, 15, 1] | [1, 31, 24] / [30, 3, 54] | M1 / M54 | crossover |

Ở M1, cùng hai chuỗi chỉ số [19, 68, 41] và [81, 97, 83], nhưng winner đổi từ M96/M23 sang M19/M66. Crossover draw giống nhau (0,3907315029683497). RNG còn khớp sau chọn recipient. Lần lệch state đầu là **lời gọi RNG thứ 9 của M1**, khi chọn donor path. Donor Train55 có 17 path, dùng getrandbits(5), bỏ kết quả 20 rồi nhận 2. Donor Train75 có 7 path, dùng getrandbits(3), nhận 5 ngay. Cả hai nhận crossover candidate lần đầu. Mutation draw sau đó dẫn đến gọi mutation ở Train75 và bỏ qua ở Train55. M2 lấy mẫu và draw từ hai RNG state đã lệch. Cơ chế gồm đổi thứ hạng trước, rồi đổi mức tiêu thụ RNG tại tìm subtree.

## Depth cap · Train55

Tại **G1/M5**, hai crossover trả cùng AST (31 nodes, depth 4) và cùng RNG. Mutation chọn cùng path **1.0.1.0**. Source đặt Grow depth là min(2, depth cap − độ dài path). Path dài 4 cho depth 1 ở A và 2 ở B. Hai candidate mutation đầu đều hợp lệ. Điểm lệch bắt đầu **bên trong sinh subtree mutation**, ở lần gọi RNG 15 của event: random_tree:189 choice, bits [[3, 4]] và random_tree:191 choice, bits [[3, 4], [3, 2]]. Tournament kế tiếp lệch ở M6. [SVG trước/sau từng operator](plots/DEPTH_TRAIN55.svg) · [PNG](plots/DEPTH_TRAIN55.png).

| Run | Operator | Attempt | Recipient | Donor | Grow depth | Nodes / depth | Validate | Candidate SHA-256 |
|---|---|---:|---|---|---:|---:|---|---|
| A1 | crossover | 1 | 0.0.1.1 | 1.0.0 | — | 31 / 4 | ACCEPT | 985b42dbfc68d3846fed2f792299cf516279fa5b60ecf85db39aae32e9abb872 |
| A1 | mutate | 1 | 1.0.1.0 | — | 1 | 33 / 5 | ACCEPT | cbc8670f4b27f1151bfc646ef1092206fb39733d555194e871f33a5f74d5d1b4 |

Subtree mới A là **(min_residual_capacity + new_order_slack_seconds)**, B là **((min_residual_capacity * delta_tardiness_seconds) + min_residual_capacity)**.

## Depth cap · Train75

Tại **G1/M37**, hai crossover trả cùng AST (33 nodes, depth 5) và cùng RNG. Mutation chọn cùng path **0.0.0.0**. Source đặt Grow depth là min(2, depth cap − độ dài path). Path dài 4 cho depth 1 ở A và 2 ở B. Hai candidate mutation đầu đều hợp lệ. Điểm lệch bắt đầu **bên trong sinh subtree mutation**, ở lần gọi RNG 18 của event: — và random_tree:188 random, draw 0.96910182510568521. Tournament kế tiếp lệch ở M38. [SVG trước/sau từng operator](plots/DEPTH_TRAIN75.svg) · [PNG](plots/DEPTH_TRAIN75.png).

| Run | Operator | Attempt | Recipient | Donor | Grow depth | Nodes / depth | Validate | Candidate SHA-256 |
|---|---|---:|---|---|---:|---:|---|---|
| A2 | crossover | 1 | 0.0.1.1 | 0 | — | 33 / 5 | ACCEPT | 415aebbf3e2eacd37a2544dfd018d9ba1f6a663d101dd31840d927de1e18c466 |
| A2 | mutate | 1 | 0.0.0.0 | — | 1 | 35 / 5 | ACCEPT | 31f281874c79bf1bdde2615004d99b06981065bc7148aa8dc2ffa851e90e891e |

Subtree mới A là **(delta_distance_km + new_order_slack_seconds)**, B là **((new_order_slack_seconds + 1.538) + (new_order_slack_seconds / new_order_slack_seconds))**.


| Run | Operator | Attempt | Recipient | Donor | Grow depth | Nodes / depth | Validate | Candidate SHA-256 |
|---|---|---:|---|---|---:|---:|---|---|
| C1 | crossover | 1 | 1.0.1.1 | 0 | — | 67 / 8 | ACCEPT | c4afbceab043821144a9b69ddd8a361bd7a4446f4e324fd69a5f05450a6dd3a0 |
| C1 | mutate | 1 | 1.1.0.1 | — | 2 | 67 / 8 | ACCEPT | c4afbceab043821144a9b69ddd8a361bd7a4446f4e324fd69a5f05450a6dd3a0 |

|---|---|---|---|---|
| M94 | M94 / M42 · M94 / M42 | 0.617241131 / 0.617241131 | 0.372795329 / 0.076536144 | Có |
| M95 | M51 / M81 · M63 / M67 | 0.637814483 / 0.078764866 | 0.337772741 / 0.022383475 | Không |
| M96 | M67 / M78 · M3 / M59 | 0.422529909 / 0.274786754 | 0.652895434 / 0.671439641 | Không |
| M97 | M62 / M17 · M59 / M0 | 0.793644795 / 0.678208249 | 0.854243649 / 0.782050575 | Không |
| M98 | M92 / M3 · M91 / M58 | 0.374236387 / 0.267053280 | 0.746869793 / 0.224824771 | Không |
| M99 | M59 / M40 · M73 / M48 | 0.501563085 / 0.634772663 | 0.272679403 / 0.012567225 | Không |