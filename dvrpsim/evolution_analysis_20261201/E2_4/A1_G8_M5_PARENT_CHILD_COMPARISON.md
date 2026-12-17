# A1 G7/M74 → G8/M5 · mutation capacity sang tardiness

**[V001](evidence/V001/receipt.json) và [V002](evidence/V002/receipt.json) đều PASS.** Hai lượt xác minh lặp cho cùng J, distance, tardiness, initial locations và byte SHA-256 của full decision trace. Kết quả dưới đây lấy từ evaluator NEW, cùng Validation20, seed 0, fleet reset, contract và tie-breaking đã khóa.

| Vị trí | SHA-256 canonical AST | Depth / nodes | Bằng chứng |
|---|---|---:|---|
| G7/M74 | 53867fdab0422574ddac03d3e905a63961331e27689b303af99f8b25e0a77509 | 5 / 23 | [V001](evidence/V001/receipt.json) · [AST model](trees/models/53867fdab0422574ddac03d3e905a63961331e27689b303af99f8b25e0a77509.json) |
| G8/M5 | 47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef | 5 / 23 | [V002](evidence/V002/receipt.json) · [AST model](trees/models/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef.json) |

Hai AST chỉ khác một terminal tại path 0.0.1. Operator giữ nguyên toàn bộ nút và nhánh còn lại. [SVG tô node thay đổi](trees/A1_MUTATION_AST.svg) · [PNG](trees/A1_MUTATION_AST.png).

G7/M74
~~~text
(((delta_tardiness_seconds * min_residual_capacity) - (new_order_slack_seconds + min_residual_capacity)) - ((new_order_slack_seconds + (0.783 - (delta_tardiness_seconds + delta_tardiness_seconds))) / (((delta_tardiness_seconds - delta_waiting_seconds) * min_residual_capacity) - delta_distance_km)))
~~~

G8/M5
~~~text
(((delta_tardiness_seconds * delta_tardiness_seconds) - (new_order_slack_seconds + min_residual_capacity)) - ((new_order_slack_seconds + (0.783 - (delta_tardiness_seconds + delta_tardiness_seconds))) / (((delta_tardiness_seconds - delta_waiting_seconds) * min_residual_capacity) - delta_distance_km)))
~~~

| Split | Metric | Parent | Child | Delta child − parent |
|---|---|---:|---:|---:|
| train | J | 74.360,41 | 42.994,75 | -31.365,66 |
| train | Distance (km) | 718,7 | 779,3 | 60,6 |
| train | Tardiness (giây) | 26.718 | 15.422 | -11.296 |
| validation | J | 225.859,54 | 14.190,62 | -211.668,92 |
| validation | Distance (km) | 283,8 | 300,3 | 16,5 |
| validation | Tardiness (giây) | 81.289 | 5.087 | -76.202 |

Validation J giảm **93,72%**. Phần distance của J đổi 3,30, phần tardiness đổi -211.672,22. Tardiness là thành phần giải thích mức giảm J. Parent đạt J 225.859,54 · 283,8 km · 81.289 giây trên cùng development split. Chi phí primary gồm rollout và audit: G7/M74 17,8 giây / 173 quyết định và G8/M5 16,6 giây / 146 quyết định.

[Primary parent](evidence/V001/runner/decision_trace.jsonl) · [Primary child](evidence/V002/runner/decision_trace.jsonl) · [Repeat V003](evidence/V003/receipt.json) · [Repeat V004](evidence/V004/receipt.json).

Kết luận giới hạn ở cặp A1 này trên Train55 và development Validation20. Chưa có so sánh Test ghép cặp với cây cha.

## Tardiness theo order

Các chênh lệch lớn nhất dưới đây lấy từ independent score, làm mốc đọc trace ở E2.5.

| Order | Parent (giây) | Child (giây) | Delta |
|---|---:|---:|---:|
| 1644360065 | 25.020 | 0 | -25.020 |
| 1648150066 | 22.005 | 0 | -22.005 |
| 1857550075 | 18.917 | 0 | -18.917 |
| 1737360073 | 12.264 | 0 | -12.264 |
| 1813490074 | 3.083 | 5.087 | 2.004 |
