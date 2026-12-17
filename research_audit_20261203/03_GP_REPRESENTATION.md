> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Biểu diễn cá thể GP

Một cá thể là một `Node` root, cả cây trả một scalar. `@dataclass(frozen=True) Node(op:str,value:object,args:tuple)`. Lá serialize `{"feature":name}` hoặc `{"const":value}`; nút toán tử `{"op":sym,"args":[left,right]}`, thứ tự nhánh có ý nghĩa. `save_tree:109–117` ghi JSON `dpdp-gp-tree-v1` có AST, expression, SHA-256 của JSON canonical ASCII với keys sorted/separators compact, primitives, feature name/unit, policy số, limits, nodes, depth và training metadata. `load_tree:121–135` đối chiếu schema, ngữ nghĩa feature/operator, shape và hash. `NEW/dpdp_gp.py:13–17,29–135`.

Function Set chính xác `{+, -, *, /}`; tất cả arity 2. Phép chia là protected division, tử nếu |mẫu|≤1e−9. Tất cả feature và phép toán hữu hạn qua clip ±1e12, nonfinite invalid. Terminal Set dữ liệu chính xác `{delta_distance_km, delta_tardiness_seconds, delta_waiting_seconds, new_order_slack_seconds, min_residual_capacity}`. Thêm lá const hữu hạn int/float, cấm bool, |const|≤1e12, không children. ERC ngẫu nhiên khi đến một lá: 80% chọn đều feature, 20% `round(uniform(-2,2),3)`; không tối ưu const riêng. `NEW/dpdp_gp.py:54–81,138–191`; `NEW/dpdp_insertion.py:18–22`.

Initial population Pop100 dùng ramped Full/Grow luân phiên theo vòng target depths 2,3,4, baseline G0 đã khóa 50 Full/50 Grow. Full có đủ nhánh đến target, Grow có xác suất dừng 0,35 khi còn budget. `NEW/gp_dpdp_100_feasibility.py:122–154 initial_population` điều phối lịch, thử tối đa 100 lần để đạt đúng target depth và fallback sang Full; `NEW/gp_dpdp_100_pop100_train75_runner.py:466–505 save_g0` ghi duplicate nếu có, không ép uniqueness. G0 chiến dịch thực tế có 100 hash khác nhau; `NEW/dpdp_gp.py:186–191 random_tree`. Helper thư viện `initial_population:243–250` cho workflow nhỏ có hai cây seed tay rồi xen Full/Grow, không phải G0 đã ghim w16.

- **Cá thể** là AST/hash và metadata. **Priority rule** là ánh xạ số học cố định mà AST triển khai trên vector của candidate.
- **Một quyết định điều phối** là gán nhóm vào xe và chèn P/D ở một epoch từ snapshot xác định, hoặc để group pending khi không có candidate khả thi.
- **Lời giải tuyến đường hoàn chỉnh** là toàn bộ kế hoạch/chuỗi thực hiện thu được khi chạy policy trong simulator. AST mã hóa heuristic xây dựng lời giải, mỗi split/state có thể cho route khác.

## Ba cây đã được đánh giá

Trong biểu thức và sơ đồ, D=delta_distance_km, T=delta_tardiness_seconds, W=delta_waiting_seconds, S=new_order_slack_seconds, C=min_residual_capacity. Chỉ số member từ 0. Ghi Validation20 chỉ khi thấy receipt ghim NEW đúng hash; dấu — là chưa có điểm phù hợp. Test J thuộc run ghi trong mỗi mục.

### Tốt nhất G0 theo Train55

- Run A1, G0/M26, ID rollout Train official_g0_m26_train.
- SHA-256 a53fb4f861e6649c55fb46e42c6467a352b4270695b4c10b1e31cdb444033656. Depth 4, nodes 31. Terminal D=1, T=2, W=2, S=4, C=6, const=1. Function +=5, -=5, *=2, /=3.
- Train J **80939.26222222222222222222222**, Validation J **1078332.877777777777777777778 (V005, NEW Validation20)**, Test J **—**.
- Nguồn model và Train receipt: `ablation_instance9_matrix_parallel/runs/w16/A1/trees/g0_m26.json` và `ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/a53fb4f861e6649c55fb46e42c6467a352b4270695b4c10b1e31cdb444033656/rollout_summary.json`.

```json
{"args":[{"args":[{"args":[{"args":[{"const":1.797},{"feature":"delta_tardiness_seconds"}],"op":"-"},{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"-"},{"args":[{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"/"},{"args":[{"feature":"min_residual_capacity"},{"feature":"delta_distance_km"}],"op":"/"}],"op":"-"}],"op":"+"},{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"min_residual_capacity"}],"op":"*"},{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"-"},{"args":[{"args":[{"feature":"delta_waiting_seconds"},{"feature":"new_order_slack_seconds"}],"op":"*"},{"args":[{"feature":"delta_waiting_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"/"}],"op":"-"}],"op":"+"}
```

Biểu thức với phép chia bảo vệ và clip tại từng bước: `((((1.797 - T) - (S + C)) + ((S / C) - (C / D))) + (((T * C) - (S + C)) - ((W * S) / (W + C))))`.

```mermaid
flowchart TD
    n0["+"]
    n1["+"]
    n2["-"]
    n3["-"]
    n4["1.797"]
    n5["T"]
    n6["+"]
    n7["S"]
    n8["C"]
    n9["-"]
    n10["/"]
    n11["S"]
    n12["C"]
    n13["/"]
    n14["C"]
    n15["D"]
    n16["-"]
    n17["-"]
    n18["*"]
    n19["T"]
    n20["C"]
    n21["+"]
    n22["S"]
    n23["C"]
    n24["/"]
    n25["*"]
    n26["W"]
    n27["S"]
    n28["+"]
    n29["W"]
    n30["C"]
    n0 -->|L| n1
    n1 -->|L| n2
    n2 -->|L| n3
    n3 -->|L| n4
    n3 -->|R| n5
    n2 -->|R| n6
    n6 -->|L| n7
    n6 -->|R| n8
    n1 -->|R| n9
    n9 -->|L| n10
    n10 -->|L| n11
    n10 -->|R| n12
    n9 -->|R| n13
    n13 -->|L| n14
    n13 -->|R| n15
    n0 -->|R| n16
    n16 -->|L| n17
    n17 -->|L| n18
    n18 -->|L| n19
    n18 -->|R| n20
    n17 -->|R| n21
    n21 -->|L| n22
    n21 -->|R| n23
    n16 -->|R| n24
    n24 -->|L| n25
    n25 -->|L| n26
    n25 -->|R| n27
    n24 -->|R| n28
    n28 -->|L| n29
    n28 -->|R| n30
```

### Tốt nhất sau tiến hóa trong A1

- Run A1, G8/M5, ID rollout Train official_g8_m05_train.
- SHA-256 47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef. Depth 5, nodes 23. Terminal D=1, T=5, W=1, S=2, C=2, const=1. Function +=3, -=5, *=2, /=1.
- Train J **42994.74888888888888888888889**, Validation J **14190.61555555555555555555556 (V002, NEW Validation20)**, Test J **72.72**.
- Nguồn model và Train receipt: `ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g08_m05_47747697604f.json` và `ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef/rollout_summary.json`.

```json
{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"delta_tardiness_seconds"}],"op":"*"},{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"-"},{"args":[{"args":[{"feature":"new_order_slack_seconds"},{"args":[{"const":0.783},{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"delta_tardiness_seconds"}],"op":"+"}],"op":"-"}],"op":"+"},{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"delta_waiting_seconds"}],"op":"-"},{"feature":"min_residual_capacity"}],"op":"*"},{"feature":"delta_distance_km"}],"op":"-"}],"op":"/"}],"op":"-"}
```

Biểu thức với phép chia bảo vệ và clip tại từng bước: `(((T * T) - (S + C)) - ((S + (0.783 - (T + T))) / (((T - W) * C) - D)))`.

```mermaid
flowchart TD
    n0["-"]
    n1["-"]
    n2["*"]
    n3["T"]
    n4["T"]
    n5["+"]
    n6["S"]
    n7["C"]
    n8["/"]
    n9["+"]
    n10["S"]
    n11["-"]
    n12["0.783"]
    n13["+"]
    n14["T"]
    n15["T"]
    n16["-"]
    n17["*"]
    n18["-"]
    n19["T"]
    n20["W"]
    n21["C"]
    n22["D"]
    n0 -->|L| n1
    n1 -->|L| n2
    n2 -->|L| n3
    n2 -->|R| n4
    n1 -->|R| n5
    n5 -->|L| n6
    n5 -->|R| n7
    n0 -->|R| n8
    n8 -->|L| n9
    n9 -->|L| n10
    n9 -->|R| n11
    n11 -->|L| n12
    n11 -->|R| n13
    n13 -->|L| n14
    n13 -->|R| n15
    n8 -->|R| n16
    n16 -->|L| n17
    n17 -->|L| n18
    n18 -->|L| n19
    n18 -->|R| n20
    n17 -->|R| n21
    n16 -->|R| n22
```

```json
{"args":[{"feature":"delta_tardiness_seconds"},{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"args":[{"feature":"delta_distance_km"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"+"},{"args":[{"feature":"delta_distance_km"},{"args":[{"feature":"delta_distance_km"},{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"const":0.157}],"op":"+"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"/"}],"op":"-"}],"op":"-"},{"feature":"new_order_slack_seconds"}],"op":"/"}],"op":"+"}
```

Biểu thức với phép chia bảo vệ và clip tại từng bước: `(T + (((T + (D + C)) - (D - (D / ((T + 0.157) + C)))) / S))`.

```mermaid
flowchart TD
    n0["+"]
    n1["T"]
    n2["/"]
    n3["-"]
    n4["+"]
    n5["T"]
    n6["+"]
    n7["D"]
    n8["C"]
    n9["-"]
    n10["D"]
    n11["/"]
    n12["D"]
    n13["+"]
    n14["+"]
    n15["T"]
    n16["0.157"]
    n17["C"]
    n18["S"]
    n0 -->|L| n1
    n0 -->|R| n2
    n2 -->|L| n3
    n3 -->|L| n4
    n4 -->|L| n5
    n4 -->|R| n6
    n6 -->|L| n7
    n6 -->|R| n8
    n3 -->|R| n9
    n9 -->|L| n10
    n9 -->|R| n11
    n11 -->|L| n12
    n11 -->|R| n13
    n13 -->|L| n14
    n14 -->|L| n15
    n14 -->|R| n16
    n13 -->|R| n17
    n2 -->|R| n18
```

## Terminal Set thực tế và phân bố

| Tên terminal | Công thức | Đơn vị | Miền và trạng thái |
|---|---|---|---|
| delta_distance_km | D_after−D_before | km | Có thể âm, 0 hoặc dương; không bound cố định qua mọi instance; ví dụ một giá trị âm rất nhỏ do float candidate/toàn fleet, dynamic; Q cũ và thử, ma trận OD |
| delta_tardiness_seconds | Σ_o max(0, latest_after(o)−due_o)−Σ_o max(0, latest_before(o)−due_o) | giây | Âm/0/dương theo sai khác lịch; không cap cố định trước TreeRanker candidate/toàn fleet, dynamic; admitted set, lịch và deadline |
| delta_waiting_seconds | Σ(start−arrival)_after−Σ(start−arrival)_before | xe·giây | Âm/0/dương theo dock queue; không cap cố định trước TreeRanker candidate/toàn fleet, dynamic; port, arrivals, service |
| new_order_slack_seconds | due_g−max arrival delivery của các item admitted thuộc order g, gồm group mới | giây | Âm khi muộn, 0 khi đúng hạn; upper bound phụ thuộc due/snapshot candidate/đơn, dynamic, due tĩnh, completion động |
| min_residual_capacity | min_k(Q_v−Σ_i quantity_i trên stack_k) | pallet chuẩn | [0,Q_v] về toán học trên feasible; floating-point có thể sai số gần 0 candidate/xe, dynamic; initial/current/future stack và capacity |

Cả năm được tính sau feasibility. D/T/W là difference trước và sau trên toàn đội; S theo đơn; C theo xe được thử. Có thêm const/ERC là lá, không phải feature thứ sáu. Số xe, ID xe, index chèn, giờ hệ thống, ID đơn không là terminal. Evaluator dùng raw float có clip và reject nonfinite, không normalize. Nguồn `ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py:18–22,174–226,245–250` và `ablation_instance9_e1/e0_isolated/NEW/dpdp_gp.py:13–17,146–182`.

Thống kê từ **R001/V001 Validation20**, một policy và một rollout chẩn đoán, không lặp dữ liệu qua các case/đối chiếu. 21 group có 561 candidates examined, 292 feasible có đủ features và 269 rejected không sinh feature. SD mẫu số N. Percentile tuyến tính tại (N−1)p, số 0 so chính xác, đo NaN/Inf riêng. Đơn vị và source đầy đủ trong CSV giao kèm. Nguồn `dvrpsim/evolution_analysis_20261201/E2_5/evidence/R001/captured_candidates.jsonl.gz`.

| Terminal | Min | Max | Mean | Median | SD | P1 | P5 | P95 | P99 | Zero | NaN | Inf |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D | -7.105427358e-15 | 82.8 | 17.61952055 | 14.55 | 21.2566427 | 0 | 0.21 | 75.5 | 82.109 | 3.42% | 0.00% | 0.00% |
| T | 0 | 47315 | 6256.493151 | 2179 | 9356.703081 | 0 | 0 | 25442 | 41931.83 | 41.78% | 0.00% | 0.00% |
| W | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 100.00% | 0.00% | 0.00% |
| S | -20681 | 11981 | 1605.537671 | 3719 | 6908.501975 | -18929.96 | -10576.5 | 10077.9 | 11581.48 | 0.34% | 0.00% | 0.00% |
| C | 0 | 14.75 | 9.178938356 | 13 | 5.993064762 | 0 | 0 | 14.5 | 14.75 | 28.42% | 0.00% | 0.00% |

Spearman average rank cho ties theo pairs hữu hạn. Waiting hằng 0 trong mẫu nên tương quan không xác định; fixture E0 riêng có waiting dương, do đó kết quả R001 không đủ để loại terminal khỏi search.

| Spearman | D | T | W | S | C |
|---|---|---|---|---|---|
| D | 1.0000 | 0.4164 | — | -0.3589 | -0.0916 |
| T | 0.4164 | 1.0000 | — | -0.7328 | -0.6413 |
| W | — | — | — | — | — |
| S | -0.3589 | -0.7328 | — | 1.0000 | 0.6317 |
| C | -0.0916 | -0.6413 | — | 0.6317 | 1.0000 |
