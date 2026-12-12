# T1 · Từ một leaf đến candidate ranking và route

Cả hai rollout dùng cùng initial locations, input hashes, contract, seed 0 và slot 600 s. Replay khớp byte trace lịch sử. [R001](evidence/R001/verification.json) · [R002](evidence/R002/verification.json).

## Công thức theo đúng thứ tự AST

Parent G7/M74 · 53867fdab0422574ddac03d3e905a63961331e27689b303af99f8b25e0a77509
~~~text
(((delta_tardiness_seconds * min_residual_capacity) - (new_order_slack_seconds + min_residual_capacity)) - ((new_order_slack_seconds + (0.783 - (delta_tardiness_seconds + delta_tardiness_seconds))) / (((delta_tardiness_seconds - delta_waiting_seconds) * min_residual_capacity) - delta_distance_km)))
~~~

Child G8/M5 · 47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef
~~~text
(((delta_tardiness_seconds * delta_tardiness_seconds) - (new_order_slack_seconds + min_residual_capacity)) - ((new_order_slack_seconds + (0.783 - (delta_tardiness_seconds + delta_tardiness_seconds))) / (((delta_tardiness_seconds - delta_waiting_seconds) * min_residual_capacity) - delta_distance_km)))
~~~

Path 0.0.1 là vế phải của phép nhân trong nhánh trái. Phép nhân T×C thành T×T, với T là Δtardiness giây, C là tải dư pallet. Kết quả đi qua hai phép trừ ở path 0 và root. Tử và mẫu của nhánh chia bên phải giữ nguyên. TreeRanker chạy theo AST, kiểm nonfinite, clip trung gian tại ±10¹² và trả tử số nếu |mẫu| ≤ 10⁻⁹. Các score ở dưới lấy trực tiếp từ TreeRanker. [Source](../../../ablation_instance9_e1/e0_isolated/NEW/dpdp_gp.py#L146) · [AST SVG](trees/A1_PARENT_CHILD_AST.svg) · [AST PNG](trees/A1_PARENT_CHILD_AST.png).

## Từ score đến route

Score và full rank đổi sớm nhất lúc 15:10:00, order 1504280060, top-1 tại mốc đó giữ nguyên. Action đầu khác lúc **16:50:00** ở order **1648150066**, group 1 (group thứ 3 được xử lý trong epoch), items 1648150066-7, 1648150066-8, 1648150066-9. Parent chọn V_2:3:4; child chọn V_1:1:2. Cả xe và vị trí chèn khác, publication đổi ở V_1, V_2. Pre-state ở epoch sau khác từ 17:00:00. [Alignment](DECISION_ALIGNMENT.csv) · [Routes trước/sau epoch](FIRST_ACTION_DIVERGENCE.json).

Snapshot ngay trước group phân kỳ có SHA baab4960f613eb77d1d54ca01c6cbc3c9fef9c9b809f29851781dce85e23b6a0 ở cả hai replay. Xét 25, loại 13, thu 12 feasible. Hai cây chấm cùng vectors và tie key (score, vehicle, p, d). Spearman **-0,0699**, Kendall τ-b **0,1212**, **29** inversion. Top 1/3/5/10 overlap lần lượt 0/1, 0/3, 2/5, 8/10. Margin top-2 parent/child là 5.017,50/512,50. Ties, protected division và clipping đều bằng 0 tại mốc. [Snapshot khóa](evidence/T1_FOCAL_STATE.json) · [Ranking SVG](plots/T1_FOCAL_RANKING.svg).

## Hai action trên cùng state

| Candidate | Δkm | Δtardiness s | Δwait s | Slack s | Capacity pallet | GP score parent / child | Hạng parent / child |
|---|---:|---:|---:|---:|---:|---:|---:|
| V_2:3:4 | 0,8 | 6.657,0 | 0,0 | -1.821,0 | 0,0 | -17.096,77 / 44.298.552,23 | 1 / 12 |
| V_1:1:2 | 3,0 | 0,0 | 0,0 | 7.599,0 | 11,2 | -5.076,99 / -5.076,99 | 4 / 1 |

Phương án parent có Δtardiness 6.657 s và capacity 0. T×C bằng 0, trong khi T×T đưa score lên khoảng 44,30 triệu ở child. Phương án child có T=0 và score giữ nguyên. Nhánh chia dùng mẫu lần lượt khoảng −0,8 và −3 ở hai phương án, nằm ngoài nhánh bảo vệ. Dấu và độ lớn cuối vẫn phụ thuộc biểu thức đầy đủ.

Forecast fleet của phương án parent là 64,6 km / 6.657 s. Phương án child là 66,8 km / 0 s. Đổi action tăng forecast distance 2,2 km và giảm forecast tardiness 6.657 s. Đây là forecast tại state chung, trước các quyết định tiếp theo. [Counterfactual CSV](COUNTERFACTUAL_RESULTS.csv).

## Continuation sau một action

| Policy giữ sau mốc | Baseline → can thiệp | Final J trước → sau (Δ) | Δ km | Δ tardiness s |
|---|---|---:|---:|---:|
| parent | V001 → [I001](evidence/I001/verification.json) | 225.859,54 → 136.200,10 (-89.659,43) | -5,5 | -32.277 |
| child | V002 → [I002](evidence/I002/verification.json) | 14.190,62 → 32.680,38 (18.489,77) | -9,5 | 6.657 |

Cùng prefix và group snapshot, candidate thay thế khả thi, marker cho đúng một lần ép action. Hai hiệu ứng có điều kiện theo policy continuation riêng, nên không cộng để quy kết toàn bộ chênh lệch parent/child. [Trade-off SVG](plots/T1_DISTANCE_TARDINESS_TRADEOFF.svg).

## Tardiness thực tế

| Metric | Parent | Child |
|---|---:|---:|
| Số order trễ | 5 | 1 |
| Tổng tardiness s | 81.289 | 5.087 |
| Median trên 20 order s | 0 | 0 |
| Max s | 25.020 | 5.087 |

4 đơn chuyển sang đúng hạn; 0 đơn chuyển sang trễ. Scorer tính giờ đến giao muộn nhất trong các item của order, trước queue/service. Giờ pickup và delivery handling được ghi riêng theo item. Dock wait là request→start, service là start→finish; tổng per-order chỉ đếm mỗi visit mang hàng một lần. Các visit có thể phục vụ nhiều order, tránh cộng các tổng per-order thành tổng fleet.

| Order | Parent s | Child s | Δ s | Xe parent → child |
|---|---:|---:|---:|---|
| 1644360065 | 25.020 | 0 | -25.020 | V_2 → V_2 |
| 1648150066 | 22.005 | 0 | -22.005 | V_2 → V_1/V_2 |
| 1857550075 | 18.917 | 0 | -18.917 | V_2 → V_2 |
| 1737360073 | 12.264 | 0 | -12.264 | V_2 → V_1 |
| 1813490074 | 3.083 | 5.087 | 2.004 | V_2 → V_3 |

Last actual arrival của 1648150066 đổi từ 26:55:00 sang 18:41:36 so với deadline 20:48:15. Hai trace T1 có dock waiting bằng 0 tại các visit ghi được. Có 6 epoch cùng thời gian với action sequence khác sau mốc. Các khác biệt sau mốc có thể đi cùng trạng thái route khác và dùng bảng alignment để truy vết. [Order CSV](ORDER_TARDINESS_COMPARISON.csv) · [Route CSV](ROUTE_BEHAVIOR_COMPARISON.csv) · [Deadline SVG](plots/T1_ORDERS_TARDINESS_AND_DEADLINES.svg) · [Timeline SVG](plots/T1_ROUTE_TIMELINE.svg).

### Action quan sát sau mốc

| Giờ | Trùng epoch state | Parent công bố | Child công bố |
|---|---|---|---|
| 17:00:00 | Không | 1652540067/0 → V_1:1:2 | 1652540067/0 → V_4:1:2 |
| 17:10:00 | Không | 1706120068/0 → V_4:0:1; 1709580069/0 → V_4:0:1 | 1706120068/0 → V_4:1:2; 1709580069/0 → V_4:1:4 |
| 17:20:00 | Không | 1713590070/0 → V_3:1:2; 1715270071/0 → V_4:1:2 | 1713590070/0 → V_3:1:2; 1715270071/0 → V_5:2:3 |
| 17:40:00 | Không | 1736390072/0 → V_5:1:2; 1737360073/0 → V_2:1:2 | 1736390072/0 → V_5:1:4; 1737360073/0 → V_1:3:4 |
| 18:20:00 | Không | 1813490074/0 → V_2:1:2 | 1813490074/0 → V_3:3:4 |
| 19:00:00 | Không | 1857550075/0 → V_2:2:9 | 1857550075/0 → V_2:2:3 |

Các dòng mô tả action đã xảy ra trên trajectory của từng policy. So sánh ranking dùng một snapshot nguồn tại một thời điểm.

## Feature scale và sensitivity

| Feature | Min | Median | Max | Đơn vị |
|---|---:|---:|---:|---|
| delta_distance_km | 0,8 | 2,3 | 3,3 | km |
| delta_tardiness_seconds | 0,0 | 2.068,5 | 6.657,0 | seconds |
| delta_waiting_seconds | 0,0 | 0,0 | 0,0 | vehicle-seconds |
| new_order_slack_seconds | -4.233,0 | 3.903,0 | 8.055,0 | seconds |
| min_residual_capacity | 0,0 | 9,8 | 12,0 | pallet-equivalent |

Score đổi ở 6/12 candidate. Khi T=0, riêng thay leaf này không đổi score. Sensitivity tổng hợp dùng baseline feature vector thật rồi đổi nhân tạo từng feature hoặc đúng node 0.0.1. Bảng có giá trị ancestor, kết quả clip/protected và score. Các vector perturbation là synthetic. [Feature distribution](FEATURE_DISTRIBUTION.csv) · [Sensitivity](FEATURE_SENSITIVITY.csv) · [Ranking theo thời gian](plots/T1_RANK_DIVERGENCE_TIMELINE.svg).
