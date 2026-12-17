> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# GP–DPDP · Bàn giao độc lập Giai đoạn 1

Phạm vi là phương pháp GP–DPDP Instance 9 và evaluator NEW ghim trong campaign. NEW = `ablation_instance9_e1/e0_isolated/NEW/`. E2_n là thư mục tương ứng dưới `dvrpsim/evolution_analysis_20261201/`. Giai đoạn này đọc source và artifact, tái tính số liệu trên dữ liệu lưu sẵn và dựng hình. Không thực hiện training, simulator rollout, commit hoặc push.

Mô hình, AST, trace và các kết quả cần cho một bài báo hoặc slide xuất hiện trực tiếp dưới đây. Các đường dẫn định danh provenance.

## Kết luận khoa học

## Phạm vi chưa đủ bằng chứng

## Giai đoạn 2

1. Chốt evaluator, ngân sách và holdout chưa từng quan sát; định nghĩa development Validation riêng cho Train75.
2. Mở panel trace sang case dock contention dương và nhiều instance. Thu reason theo rejected candidate nếu cần phân tích cơ chế loại.
3. Đăng ký trước đối chứng scale: giây/phút/giờ, km/m, \(C/Q_v\) và chuẩn hóa fit trên Train. Báo rank/tie/guard/clip trên cùng state, rồi thiết kế matched retraining nếu được phép.
4. Đối chứng crossover 0/0,4/0,8 và GP–Random Search, ghép theo seed, G0 và budget. Theo dõi phenotype, chi phí/caching và validity ngoài hash changes.


# 1. Khung phương pháp

Nghiên cứu xét dynamic pickup and delivery problem (DPDP) với đơn xuất hiện theo thời gian, đội xe đồng nhất, ràng buộc LIFO và số cổng dock hữu hạn. Mục tiêu là tìm một luật ưu tiên có thể áp dụng lặp lại ở mỗi decision epoch. Genetic Programming (GP) tìm cây biểu thức của luật đó. Bộ sinh candidate và simulator chuyển hệ quả của luật thành tuyến đường thực hiện và giá trị mục tiêu.

**Testing/deployment.** Một AST đã khóa giữ nguyên trong rollout. Trong nghiên cứu, Test25 lấy một J sau khi mọi item được giao và audit PASS. Khi triển khai cơ chế quyết định, chỉ cần layer policy và simulator/executor của decision loop. Việc học và chọn cây diễn ra trước khi truy cập Test. Test25 lưu hiện tại là dữ liệu chẩn đoán đã được quan sát.

Ở mức epoch, hệ thống quan sát trạng thái, xử lý lần lượt các nhóm eligible, chỉ chấm candidate khả thi, công bố kế hoạch, sau đó để simulator thực hiện travel/dock/service. Ở mức generation, fitness từ từng rollout đưa vào selection, elitism, crossover và mutation. Crossover và mutation là hai phép thử lần lượt trên cùng slot; con của crossover trở thành đầu vào của mutation nếu phép thử sau thành công. Ba vòng điều khiển có phạm vi khác nhau gồm nhóm trong epoch, các epoch trong rollout, và các generation của trainer.

Nguồn runtime `NEW/gp_dpdp_100_pop100_train75_runner.py:215–289,697–785,863–1068`, `NEW/gp_dpdp_100_feasibility.py:122–154,205–235,495–563,601–728` và `ablation_instance9_matrix_parallel/SOURCE_RUNTIME_IDENTITY.json`.

**Hình tương ứng**

- [Overall Framework](figures/framework/overall.svg) ([PDF](figures/framework/overall.pdf), [PNG](figures/framework/overall.png)). Instance 9 NEW matrix.
- [Fitness Evaluation Framework](figures/framework/fitness_loop.svg) ([PDF](figures/framework/fitness_loop.pdf), [PNG](figures/framework/fitness_loop.png)). Implementation NEW.
- [GP Evolution Framework](figures/framework/gp_evolution.svg) ([PDF](figures/framework/gp_evolution.pdf), [PNG](figures/framework/gp_evolution.png)). Implementation NEW.
- [Quan hệ GP search space và DPDP solution space](figures/framework/search_spaces.svg) ([PDF](figures/framework/search_spaces.pdf), [PNG](figures/framework/search_spaces.png)). Implementation NEW.

# 2. Biểu diễn cá thể GP

Một cá thể chứa **một** cây biểu thức có thứ tự. Root là một node tại độ sâu 0. Function node có arity 2 và hai con theo thứ tự trái/phải. Terminal feature hoặc constant có arity 0. Subtree tại path \(p=(b_1,\dots,b_k)\) gồm node nhận được khi đi từ root theo \(b_i\in\{0,1\}\) và mọi hậu duệ. Depth đo số cạnh tới lá xa nhất, \(n(T)=1+\sum n(T_i)\). Một leaf có \(d=0,n=1\).

Grammar của không gian cây:
\[
 T ::= X_j \;|\; c \;|\; (T_1+T_2)\;|\;(T_1-T_2)\;|\;(T_1*T_2)\;|\;\operatorname{pdiv}(T_1,T_2),
 \quad X_j\in\{D,T,W,S,C\}.
\]

Lá ERC chọn trong 20% lần cần sinh leaf, bằng `round(uniform(-2,2),3)`. 80% chọn đều một trong năm feature. Constant deserialize hợp lệ có kiểu int/float, loại bool, hữu hạn, trị tuyệt đối không quá \(10^{12}\). Full sinh đủ tới target. Grow có xác suất dừng 0,35 tại node còn budget. Initializer Pop100 thử đến khi depth thực khớp target, tối đa 100 lần rồi fallback Full, ghi method counts và duplicate metadata. Hash SHA-256 tính trên JSON AST canonical, không đánh đồng hai biểu thức tương đương đại số.

Đặt \(K(a)=\operatorname{clip}_{[-10^{12},10^{12}]}(a)\) chỉ trên số hữu hạn, reject nonfinite. \(F_{\ell}(x)=K(\mathrm{float}(x_j))\) hoặc \(K(c)\). Với \(a=F_{T_L}(x), b=F_{T_R}(x)\), đánh giá node theo bảng Function Set ở mục 7. Priority score \(f_T(x)=F_{\mathrm{root}}(x)\), một scalar; càng nhỏ càng ưu tiên. Biểu thức các cây mẫu dưới đây giữ toàn bộ thứ tự AST. Mỗi toán tử trong biểu thức thực hiện clip tại nút của chính nó. `pdiv(a,b)` giữ guard, không khai triển hay hợp nhất các phép cộng/nhân.

Nguồn `NEW/dpdp_gp.py:13–17,29–135,138–191`, `NEW/gp_dpdp_100_feasibility.py:122–154`, `NEW/gp_dpdp_100_pop100_train75_runner.py:466–505`.

### A1 G0/M26

- SHA-256 `a53fb4f861e6649c55fb46e42c6467a352b4270695b4c10b1e31cdb444033656`, depth 4, nodes 31. Tần suất D=1, T=2, W=2, S=4, C=6, const=1, +=5, -=5, *=2, /=3.
- Train J **80939.26222222222222222222222**, Validation20 J **1078332.877777777777777777778** (V005), Test25 J **—**.
- Biểu thức giữ đúng thứ tự AST, với clip từng nút và pdiv có guard: `((((1.797 - T) - (S + C)) + (pdiv(S, C) - pdiv(C, D))) + (((T * C) - (S + C)) - pdiv((W * S), (W + C))))`.
- Nguồn `ablation_instance9_matrix_parallel/runs/w16/A1/trees/g0_m26.json` và `ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/a53fb4f861e6649c55fb46e42c6467a352b4270695b4c10b1e31cdb444033656/rollout_summary.json`.

```json
{"args":[{"args":[{"args":[{"args":[{"const":1.797},{"feature":"delta_tardiness_seconds"}],"op":"-"},{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"-"},{"args":[{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"/"},{"args":[{"feature":"min_residual_capacity"},{"feature":"delta_distance_km"}],"op":"/"}],"op":"-"}],"op":"+"},{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"min_residual_capacity"}],"op":"*"},{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"-"},{"args":[{"args":[{"feature":"delta_waiting_seconds"},{"feature":"new_order_slack_seconds"}],"op":"*"},{"args":[{"feature":"delta_waiting_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"/"}],"op":"-"}],"op":"+"}
```

### A1 G7/M74

- SHA-256 `53867fdab0422574ddac03d3e905a63961331e27689b303af99f8b25e0a77509`, depth 5, nodes 23. Tần suất D=1, T=4, W=1, S=2, C=3, const=1, +=3, -=5, *=2, /=1.
- Train J **74360.40666666666666666666667**, Validation20 J **225859.5377777777777777777778** (V001), Test25 J **—**.
- Biểu thức giữ đúng thứ tự AST, với clip từng nút và pdiv có guard: `(((T * C) - (S + C)) - pdiv((S + (0.783 - (T + T))), (((T - W) * C) - D)))`.
- Nguồn `ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g07_m74_53867fdab042.json` và `ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/53867fdab0422574ddac03d3e905a63961331e27689b303af99f8b25e0a77509/rollout_summary.json`.

```json
{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"min_residual_capacity"}],"op":"*"},{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"-"},{"args":[{"args":[{"feature":"new_order_slack_seconds"},{"args":[{"const":0.783},{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"delta_tardiness_seconds"}],"op":"+"}],"op":"-"}],"op":"+"},{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"delta_waiting_seconds"}],"op":"-"},{"feature":"min_residual_capacity"}],"op":"*"},{"feature":"delta_distance_km"}],"op":"-"}],"op":"/"}],"op":"-"}
```

### A1 G8/M5

- SHA-256 `47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef`, depth 5, nodes 23. Tần suất D=1, T=5, W=1, S=2, C=2, const=1, +=3, -=5, *=2, /=1.
- Train J **42994.74888888888888888888889**, Validation20 J **14190.61555555555555555555556** (V002), Test25 J **72.72**.
- Biểu thức giữ đúng thứ tự AST, với clip từng nút và pdiv có guard: `(((T * T) - (S + C)) - pdiv((S + (0.783 - (T + T))), (((T - W) * C) - D)))`.
- Nguồn `ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g08_m05_47747697604f.json` và `ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef/rollout_summary.json`.

```json
{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"delta_tardiness_seconds"}],"op":"*"},{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"-"},{"args":[{"args":[{"feature":"new_order_slack_seconds"},{"args":[{"const":0.783},{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"delta_tardiness_seconds"}],"op":"+"}],"op":"-"}],"op":"+"},{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"delta_waiting_seconds"}],"op":"-"},{"feature":"min_residual_capacity"}],"op":"*"},{"feature":"delta_distance_km"}],"op":"-"}],"op":"/"}],"op":"-"}
```

```json
{"args":[{"feature":"delta_tardiness_seconds"},{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"args":[{"feature":"delta_distance_km"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"+"},{"args":[{"feature":"delta_distance_km"},{"args":[{"feature":"delta_distance_km"},{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"const":0.157}],"op":"+"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"/"}],"op":"-"}],"op":"-"},{"feature":"new_order_slack_seconds"}],"op":"/"}],"op":"+"}
```


**Hình tương ứng**

# 3. Từ cá thể GP đến lời giải DPDP

| Khái niệm | Đối tượng và miền áp dụng |
|---|---|
| GP individual | AST có metadata và SHA-256, dùng chung qua các epoch của một rollout |
| Priority rule | Hàm vô hướng \(f_T:\mathbb R^5\to\mathbb R\) trên vector feature của một candidate khả thi, với guard số học |
| Dispatching decision | Tại một group trong epoch, chọn một bộ \((v,p,d)\) khả thi hoặc giữ pending nếu tập rỗng. Raw decision áp dụng cuối epoch sau khi xét các nhóm |
| Complete DPDP solution | Chuỗi visit đã thực hiện của cả fleet, thời điểm travel/queue/service và phân công item trên cả rollout |

Snapshot T1 của E2.5 có năm xe capacity 15 pallet và nhóm 1 thuộc đơn `1648150066`. Release 60.495 s (16:48:15), due 74.895 s (20:48:15), decision 60.600 s (16:50). Group có item `-7`, `-8`, `-9`, mỗi item một pallet. Forecast trước chèn là 63,8 km, 0 s tardiness, 0 xe·s dock wait. Candidate census là 25 lý thuyết, 13 rejected, 12 feasible. Trace group cho biết số rejected, không cấp vector score của các ứng viên bị loại hoặc ánh xạ nguyên nhân cho từng khóa rejected. Cây G8/M5 chọn `V_1:1:2` có \((D,T,W,S,C)=(3,0,0,7599,11.25)\) và score −5.076,989. Parent G7/M74 chọn `V_2:3:4` trên cùng state. So sánh này đo một lựa chọn khi giữ nguyên candidate set.

Test25 của A1 là **rollout khác** với T1. Tuyến Test25 dưới đây là chuỗi thực hiện từ `simulation.log`, gồm chuyển động phát sinh và visit có thể ở cùng factory. Khoảng chờ dock là từ arrival đến service start; service là từ service start đến finish. Ký hiệu P/D trong hình tuyến cho số item nạp/dỡ. Tệp data giữ item ID, OD và thời điểm chính xác.

### Snapshot, candidates và route update ở T1

State SHA-256 `baab4960f613eb77d1d54ca01c6cbc3c9fef9c9b809f29851781dce85e23b6a0`. Pickup F05, delivery F01. Chỉ số từ 0, delivery index trong route sau pickup. Đã xác minh trial plan hash của cả 12 ứng viên.

| Xe | Pallet đang mang | Current/destination | Future sequence |
| --- | --- | --- | --- |
| V_1 | 0 | đang đi → F04 ETA 62604 | F04 → F06 |
| V_2 | 1.0 | F03 | F05 → F01 → F01 → F06 |
| V_3 | 5.0 | F02 | F07 → F06 |
| V_4 | 0 | F01 | F06 |
| V_5 | 0.25 | F07 | F05 → F03 |

| Mã T1 | Factory ID |
| --- | --- |
| F01 | 5e2e9efa5ade4984bb18af66028bc0c8 |
| F02 | 9b40bfd6ca1c432498685540652a5a8b |
| F03 | 9f1a09c368584eba9e7f10a53d55caae |
| F04 | b6dd694ae05541dba369a2a759d2c2b9 |
| F05 | dd538f8238a5430b8135b89b8afe2511 |
| F06 | f6faef4b36e743328800b961aced4a2c |
| F07 | ffd0ed8719f54294a452ed3e3b6a986c |

| Candidate | D | T | W | S | C | Score cha | Rank cha | Score con | Rank con |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V_1:1:2 | 3 | 0 | 0 | 7599 | 11.25 | -5076.989 | 4 | -5076.989 | 1 |
| V_4:1:2 | 2.3 | 0 | 0 | 8055 | 12 | -4564.48565 | 5 | -4564.48565 | 2 |
| V_3:1:2 | 3.3 | 0 | 0 | 5667 | 10 | -3959.49 | 6 | -3959.49 | 3 |
| V_1:2:3 | 2.3 | 0 | 0 | 5427 | 12 | -3079.09435 | 7 | -3079.09435 | 4 |
| V_5:2:3 | 2.2 | 0 | 0 | 4215 | 9.75 | -2308.485 | 8 | -2308.485 | 5 |
| V_3:2:3 | 2.3 | 0 | 0 | 3591 | 10 | -2039.35522 | 9 | -2039.35522 | 6 |
| V_2:4:5 | 2.3 | 4137 | 0 | -4137 | 0 | -1258.74652 | 11 | 17113510.3 | 7 |
| V_5:1:2 | 0.8 | 4680 | 0 | 6507 | 9.75 | 39113.3125 | 12 | 21895883.3 | 8 |
| V_2:2:3 | 0.8 | 4836 | 0 | 39 | 0 | -12079.2712 | 2 | 23374816.7 | 9 |
| V_2:0:1 | 0.8 | 4836 | 0 | 2919 | 0 | -11359.2712 | 3 | 23375536.7 | 10 |
| V_2:2:5 | 3.1 | 6549 | 0 | -4233 | 0 | -1357.39258 | 10 | 42888043.6 | 11 |
| V_2:3:4 | 0.8 | 6657 | 0 | -1821 | 0 | -17096.7712 | 1 | 44298552.2 | 12 |

| Winner | Future trước | p | d | Future sau |
| --- | --- | --- | --- | --- |
| V_1:1:2 | F04 → F06 | 1 | 2 | F04 → F05 [P] → F01 [D] → F06 |
| V_2:3:4 | F05 → F01 → F01 → F06 | 3 | 4 | F05 → F01 → F01 → F05 [P] → F01 [D] → F06 |

Pickup theo item 7, 8, 9 và delivery theo 9, 8, 7. Các score và tọa độ terminal làm tròn khi trình bày. Nguồn `dvrpsim\evolution_analysis_20261201\E2_5/evidence/T1_FOCAL_STATE.json`, `dvrpsim\evolution_analysis_20261201\E2_5/evidence/R001/captured_candidates.jsonl.gz` và `dvrpsim\evolution_analysis_20261201\E2_5/COMMON_STATE_CANDIDATE_SCORES.csv.gz`.

### Lời giải thực hiện của A1 Test25

| Xe | km | Chuỗi gồm nhà máy ban đầu |
| --- | --- | --- |
| V_1 | 74.0 | F13 → F15 (P1/D0) → F05 (P0/D1) → F03 (P1/D0) → F03 (P2/D0) → F15 (P0/D2) → F15 (P0/D1) → F15 (P1/D0) → F05 (P0/D1) |
| V_2 | 59.5 | F06 → F07 (P1/D0) → F07 (P1/D0) → F15 (P0/D1) → F10 (P1/D0) → F05 (P0/D1) → F15 (P0/D1) → F02 (P1/D0) → F01 (P0/D1) → F17 (P1/D0) → F09 (P0/D1) → F05 (P1/D0) → F03 (P0/D1) |
| V_3 | 95.2 | F16 → F02 (P1/D0) → F09 (P0/D1) → F12 (P1/D0) → F15 (P0/D1) → F02 (P1/D0) → F02 (P1/D0) → F09 (P0/D1) → F09 (P0/D1) → F02 (P1/D0) → F09 (P0/D1) |
| V_4 | 44.9 | F14 → F15 (P4/D0) → F02 (P1/D0) → F09 (P0/D1) → F10 (P0/D4) → F02 (P1/D0) → F02 (P1/D0) → F09 (P0/D1) → F09 (P0/D1) → F10 (P1/D0) → F04 (P0/D1) |
| V_5 | 90.0 | F11 → F03 (P1/D0) → F05 (P0/D1) → F02 (P1/D0) → F08 (P5/D0) → F05 (P0/D5) → F09 (P0/D1) → F15 (P2/D0) → F10 (P0/D2) → F02 (P1/D0) → F09 (P0/D1) |

Đủ 50 visit. Tổng 363.6 km, 0 giây trễ, J=72.72; tổng chờ dock 0.0 s. P/D là item nạp/dỡ. Hai hệ mã T1 và Test25 độc lập.

| Mã Test25 | Factory ID |
| --- | --- |
| F01 | 206128e3ee9a458d9cfd053cedc0fad6 |
| F02 | 2445d4bd004c457d95957d6ecf77f759 |
| F03 | 32ab2049f3fb437881ff3912470d7840 |
| F04 | 3ad35edbd14b4dae8e5808d0b7e82a1a |
| F05 | 5e2e9efa5ade4984bb18af66028bc0c8 |
| F06 | 7fe14b93f0f04ee7a994ef5b2c1fdb72 |
| F07 | 8479328003a8427ca68b7600f0ac7045 |
| F08 | 9b40bfd6ca1c432498685540652a5a8b |
| F09 | 9f1a09c368584eba9e7f10a53d55caae |
| F10 | b6dd694ae05541dba369a2a759d2c2b9 |
| F11 | becb4f85393540b287e7329758b8d832 |
| F12 | d1f8de642d734931be957336196d996d |
| F13 | e2d5093fbe36431f8986ddb0e1c586be |
| F14 | e47399648fa842b2b8f80094343d8091 |
| F15 | f6faef4b36e743328800b961aced4a2c |
| F16 | fa366fc87a124d32926daa5bb093129f |
| F17 | ffd0ed8719f54294a452ed3e3b6a986c |

Chuỗi event chi tiết theo giây từ đầu ngày mô phỏng:

| Xe | Visit | OD | Departure | Arrival | Service start | Service end | Item nạp | Item dỡ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V_1 | 1 | F13→F15 | 73200.0 | 77628.0 | 77628.0 | 79488.0 | 2011510083-1 | — |
| V_1 | 2 | F15→F05 | 79488.0 | 79764.0 | 79764.0 | 81624.0 | — | 2011510083-1 |
| V_1 | 3 | F05→F03 | 81624.0 | 83712.0 | 83712.0 | 85572.0 | 2138400087-1 | — |
| V_1 | 4 | F03→F03 | 85572.0 | 85572.0 | 85572.0 | 87492.0 | 2243560094-1, 2243560094-2 | — |
| V_1 | 5 | F03→F15 | 87492.0 | 89304.0 | 89304.0 | 91224.0 | — | 2243560094-2, 2243560094-1 |
| V_1 | 6 | F15→F15 | 91224.0 | 91224.0 | 91224.0 | 93084.0 | — | 2138400087-1 |
| V_1 | 7 | F15→F15 | 93084.0 | 93084.0 | 93084.0 | 94944.0 | 2321040096-1 | — |
| V_1 | 8 | F15→F05 | 94944.0 | 95220.0 | 95220.0 | 97080.0 | — | 2321040096-1 |
| V_2 | 1 | F06→F07 | 70200.0 | 71208.0 | 71208.0 | 73068.0 | 1920140076-1 | — |
| V_2 | 2 | F07→F07 | 73068.0 | 73068.0 | 73068.0 | 74988.0 | 1936120078-1 | — |
| V_2 | 3 | F07→F15 | 74988.0 | 76020.0 | 76020.0 | 77940.0 | — | 1936120078-1 |
| V_2 | 4 | F15→F10 | 77940.0 | 78048.0 | 78048.0 | 79908.0 | 2038250084-1 | — |
| V_2 | 5 | F10→F05 | 79908.0 | 80088.0 | 80088.0 | 81948.0 | — | 2038250084-1 |
| V_2 | 6 | F05→F15 | 81948.0 | 82224.0 | 82224.0 | 84084.0 | — | 1920140076-1 |
| V_2 | 7 | F15→F02 | 84084.0 | 84996.0 | 84996.0 | 86916.0 | 2209210091-1 | — |
| V_2 | 8 | F02→F01 | 86916.0 | 87960.0 | 87960.0 | 89880.0 | — | 2209210091-1 |
| V_2 | 9 | F01→F17 | 89880.0 | 90036.0 | 90036.0 | 92076.0 | 2201410090-1 | — |
| V_2 | 10 | F17→F09 | 92076.0 | 92148.0 | 92148.0 | 94188.0 | — | 2201410090-1 |
| V_2 | 11 | F09→F05 | 94188.0 | 94452.0 | 94452.0 | 96372.0 | 2326550098-1 | — |
| V_2 | 12 | F05→F03 | 96372.0 | 98460.0 | 98460.0 | 100380.0 | — | 2326550098-1 |
| V_3 | 1 | F16→F02 | 70800.0 | 71844.0 | 71844.0 | 73704.0 | 1936210079-1 | — |
| V_3 | 2 | F02→F09 | 73704.0 | 74592.0 | 74592.0 | 76452.0 | — | 1936210079-1 |
| V_3 | 3 | F09→F12 | 76452.0 | 79416.0 | 79416.0 | 81276.0 | 2004530082-1 | — |
| V_3 | 4 | F12→F15 | 81276.0 | 84228.0 | 84228.0 | 86088.0 | — | 2004530082-1 |
| V_3 | 5 | F15→F02 | 86088.0 | 87000.0 | 87000.0 | 88920.0 | 2221010092-1 | — |
| V_3 | 6 | F02→F02 | 88920.0 | 88920.0 | 88920.0 | 90780.0 | 2222490093-1 | — |
| V_3 | 7 | F02→F09 | 90780.0 | 91668.0 | 91668.0 | 93528.0 | — | 2222490093-1 |
| V_3 | 8 | F09→F09 | 93528.0 | 93528.0 | 93528.0 | 95448.0 | — | 2221010092-1 |
| V_3 | 9 | F09→F02 | 95448.0 | 96336.0 | 96336.0 | 98256.0 | 2333310099-1 | — |
| V_3 | 10 | F02→F09 | 98256.0 | 99144.0 | 99144.0 | 101064.0 | — | 2333310099-1 |
| V_4 | 1 | F14→F15 | 71400.0 | 72888.0 | 72888.0 | 75528.0 | 1943400080-1, 1943400080-2, 1943400080-3, 1943400080-4 | — |
| V_4 | 2 | F15→F02 | 75528.0 | 76440.0 | 76440.0 | 78360.0 | 2004010081-1 | — |
| V_4 | 3 | F02→F09 | 78360.0 | 79248.0 | 79248.0 | 81168.0 | — | 2004010081-1 |
| V_4 | 4 | F09→F10 | 81168.0 | 81252.0 | 81252.0 | 83892.0 | — | 1943400080-4, 1943400080-3, 1943400080-2, 1943400080-1 |
| V_4 | 5 | F10→F02 | 83892.0 | 84816.0 | 84816.0 | 86856.0 | 2149260088-1 | — |
| V_4 | 6 | F02→F02 | 86856.0 | 86856.0 | 86856.0 | 88776.0 | 2159460089-1 | — |
| V_4 | 7 | F02→F09 | 88776.0 | 89664.0 | 89664.0 | 91584.0 | — | 2159460089-1 |
| V_4 | 8 | F09→F09 | 91584.0 | 91584.0 | 91584.0 | 93624.0 | — | 2149260088-1 |
| V_4 | 9 | F09→F10 | 93624.0 | 93708.0 | 93708.0 | 95748.0 | 2323390097-1 | — |
| V_4 | 10 | F10→F04 | 95748.0 | 95868.0 | 95868.0 | 97908.0 | — | 2323390097-1 |
| V_5 | 1 | F11→F03 | 70200.0 | 72012.0 | 72012.0 | 73872.0 | 1921290077-1 | — |
| V_5 | 2 | F03→F05 | 73872.0 | 75960.0 | 75960.0 | 77820.0 | — | 1921290077-1 |
| V_5 | 3 | F05→F02 | 77820.0 | 78876.0 | 78876.0 | 80736.0 | 2129500085-1 | — |
| V_5 | 4 | F02→F08 | 80736.0 | 82284.0 | 82284.0 | 85164.0 | 2130440086-1, 2130440086-2, 2130440086-3, 2130440086-4, 2130440086-5 | — |
| V_5 | 5 | F08→F05 | 85164.0 | 87240.0 | 87240.0 | 90120.0 | — | 2130440086-5, 2130440086-4, 2130440086-3, 2130440086-2, 2130440086-1 |
| V_5 | 6 | F05→F09 | 90120.0 | 90384.0 | 90384.0 | 92244.0 | — | 2129500085-1 |
| V_5 | 7 | F09→F15 | 92244.0 | 92280.0 | 92280.0 | 94560.0 | 2247110095-1, 2247110095-2 | — |
| V_5 | 8 | F15→F10 | 94560.0 | 94668.0 | 94668.0 | 96948.0 | — | 2247110095-2, 2247110095-1 |
| V_5 | 9 | F10→F02 | 96948.0 | 97872.0 | 97872.0 | 99732.0 | 2358100100-1 | — |
| V_5 | 10 | F02→F09 | 99732.0 | 100620.0 | 100620.0 | 102480.0 | — | 2358100100-1 |

Nguồn `ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/test/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef/runner/simulation.log` và `ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/test/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef/runner/result.json`. Đối chiếu từng leg bằng ma trận OD, item pickup/delivery cùng xe, đúng factory và ngày release/deadline trong input.

**Hình tương ứng**

- [T1: trạng thái đội xe và tuyến tương lai](figures/routing/t1_before.svg) ([PDF](figures/routing/t1_before.pdf), [PNG](figures/routing/t1_before.png)). Dữ liệu thực tế tại t = 60600 s.
- [T1: ba phương án chèn đã kiểm hash](figures/routing/t1_candidates.svg) ([PDF](figures/routing/t1_candidates.pdf), [PNG](figures/routing/t1_candidates.png)). Cùng snapshot; số loại là aggregate.
- [T1: five terminals và scores của cả hai cây](figures/routing/t1_scores.svg) ([PDF](figures/routing/t1_scores.pdf), [PNG](figures/routing/t1_scores.png)). Đã tính lại score và xếp hạng từng candidate.
- [Pair Insertion trên tuyến thật trước và sau](figures/routing/t1_pair_insertion.svg) ([PDF](figures/routing/t1_pair_insertion.pdf), [PNG](figures/routing/t1_pair_insertion.png)). Ví dụ thật V_1 và route hash trùng.
- [Lời giải Test25 thực hiện của 5 xe](figures/routing/a1_test25_routes.svg) ([PDF](figures/routing/a1_test25_routes.pdf), [PNG](figures/routing/a1_test25_routes.png)). Chuỗi OD thực từ log, kể cả visit liên tiếp cùng nhà máy.
- [Timeline travel, chờ dock và service của A1 Test25](figures/routing/a1_test25_timeline.svg) ([PDF](figures/routing/a1_test25_timeline.pdf), [PNG](figures/routing/a1_test25_timeline.png)). Sự kiện thật; khoảng trắng là thời gian rỗi; tổng chờ 0.0 s.

# 4. Routing và sequencing

Gọi \(\mathcal V\) là đội xe theo ID chuỗi, \(\mathcal O_t=\{o:r_o\le t\}\) là các đơn đã release và \(\mathcal G_t\) là danh sách nhóm canonical từ tập này. Một nhóm \(g=(I_g,P_g,D_g,e_g,r_g)\) mang item IDs, pickup/delivery factory, due và release. Trạng thái \(s_t=(t,\mathcal O_t,\mathcal V,Q,A,H)\) gồm future routes \(Q=(Q_v)_v\), admitted items \(A\), và current visit, tải, khóa destination/ETA, dock và mạng OD ký hiệu gộp \(H\). Current visit tồn tại ngoài \(Q_v\).

Các nhóm được sắp theo earliest due date (EDD), hòa theo release rồi original ID. Trong mỗi đơn gốc, item sort theo quantity giảm dần, hòa theo item ID, rồi next-fit theo capacity fleet đồng nhất. Mỗi group đã admitted toàn bộ được bỏ qua; giao của group với \(A\) khác rỗng nhưng chưa đủ là lỗi. Pickup dùng danh sách item gốc của nhóm, delivery đảo ngược danh sách. Mỗi hành động thử hai visit riêng, kể cả khi trùng factory.

Với \(m_v=|Q_v|\), \(s_v=1\) khi có announced destination, ngược lại 0. Miền \(p\in\{s_v,\ldots,m_v\}\) và \(d\in\{p+1,\ldots,m_v+1\}\), chỉ số từ 0, \(d\) đo sau khi chèn pickup. Số vị trí lý thuyết của xe:
\[
 n_v(g)=\sum_{p=s_v}^{m_v}(m_v+1-p)
       =\frac{(m_v-s_v+1)(m_v-s_v+2)}{2}.
\]
Tập khả thi \(\mathcal F_g(s_t)=\{(v,p,d): (v,p,d)\in\bigcup_{v\in\mathcal V}\{v\}\times\mathcal I_v,\;\operatorname{Valid}(\operatorname{Insert}(Q,g,v,p,d),A\cup I_g,H)\}\), với \(\mathcal I_v\) chỉ gồm cặp chỉ số nói trên (phụ thuộc \(p\)). Chọn
\[
 a^*=\operatorname*{arg\,min}_{(v,p,d)\in\mathcal F_g(s_t)}
       \big(f_T(x(v,p,d)),\ \mathrm{ID}(v),\ p,\ d\big).
\]
So lexicographic đúng score float, chuỗi ID và số nguyên. Không có epsilon tie. Mỗi winner cập nhật \(Q,A\) và baseline forecast cho nhóm sau. Tập rỗng defer, không tạo action tự nguyện bỏ đơn.

Routing ở đây gồm gán nhóm vào phương tiện; sequencing gồm vị trí tương đối của pickup/delivery mới trong route. Một score \(f_T\) định hướng đồng thời cả hai. EDD, next-fit, OD, enumeration, LIFO và publication là cố định. Cây không sắp lại thứ tự các visit cũ hoặc chọn factory cho item. Độ phức tạp đếm chỉ số là \(O(\sum_v m_v^2+|\mathcal V|)\) cho mỗi nhóm. Chi phí thực gồm sao chép route, feasibility whole-fleet, forecast heap và đọc cả cây \(O(n(T))\) trên từng feasible candidate. Số cặp không phải độ phức tạp của toàn rollout.

~~~text
route_epoch(model, tree):
  state ← observe(model orders actually released, fleet, current, future, dock)
  plans, admitted ← state.plans, items_in_plans_or_onboard_or_delivered
  require valid(plans, admitted)
  before ← forecast_metrics(plans, admitted)
  for g in EDD_release_ID(next_fit_groups(state.orders)):
    if g ⊆ admitted: continue
    require g ∩ admitted = ∅
    best ← none
    for v in sorted vehicle IDs:
      for p in mutable_pickup_positions(v):
        for d after p in route with pickup:
          trial ← insert_pair(plans, v, p, d, pickup(g), reversed_delivery(g))
          if trial fails at fixed prefix before delivery on v:
            count this failure and account for later d with same failing prefix
            break
          if trial infeasible: continue
          after ← forecast_metrics(trial, admitted ∪ g)
          x ← terminals(before, after, trial, g, v)
          best ← minimum by (tree(x), v, p, d)
    if best exists:
      plans, before, admitted ← best.plan, best.metrics, admitted ∪ g
    else: keep g pending for the next epoch
  require valid(plans, admitted)
  return final future visits and newly accepted item statuses
~~~

Nguồn `NEW/dpdp_insertion.py:37–67,85–204,245–420`, `NEW/dpdp_feasibility.py:98–277` và `NEW/run_dpdp_insertion.py:80–94,153–205`.

**Hình tương ứng**

- [T1: ba phương án chèn đã kiểm hash](figures/routing/t1_candidates.svg) ([PDF](figures/routing/t1_candidates.pdf), [PNG](figures/routing/t1_candidates.png)). Cùng snapshot; số loại là aggregate.
- [Pair Insertion trên tuyến thật trước và sau](figures/routing/t1_pair_insertion.svg) ([PDF](figures/routing/t1_pair_insertion.pdf), [PNG](figures/routing/t1_pair_insertion.png)). Ví dụ thật V_1 và route hash trùng.
- [V_1 giữ destination đã công bố](figures/constraints/locked_destination.svg) ([PDF](figures/constraints/locked_destination.pdf), [PNG](figures/constraints/locked_destination.png)). p=0 minh họa ngoài miền enumeration, không phải candidate reject quan sát.

# 5. Đánh giá lời giải và tính khả thi

Candidate forecast tạo \(\widehat D,\widehat L,\widehat W\) trên plan trước và plan thử cùng snapshot, dùng FCFS dock predictor. Score \(f_T(x)\) chỉ so candidate trong một group. Realized J sử dụng toàn bộ leg và arrival thật sau khi simulator hoàn tất. Fitness của các run A1–C2 là raw Train J của rollout hợp lệ, xếp tăng dần. Tree size và canonical AST phá hòa khi xếp population, không cộng vào J.

Với \(L_v\) là các leg đã thực hiện của xe \(v\), \(k(a,b)\) là khoảng cách od theo km, \(D_{\rm real}=\sum_v\sum_{(a,b)\in L_v}k(a,b)\), leg cùng nhà máy bằng 0. Mẫu số \(N\) là toàn đội trong vehicle CSV, kể cả xe không di chuyển. Với \(o\) là đơn gốc và \(I_o\) là toàn bộ item của đơn:
\[
 C_o=\max_{i\in I_o}t_i^{\mathrm{arrival,delivery}},\qquad
 L_o=\max(0,C_o-e_o),\qquad
 J=\frac{D_{\rm real}}{N}+\frac{10000}{3600}\sum_o L_o.
\]
Đơn vị thành phần khoảng cách là km bình quân; phần trễ nhân 10.000 cho mỗi giờ trễ cộng trên đơn gốc. Arrival lấy thời điểm đến nhà máy giao, trước queue/service. Thời điểm đã giao vẫn phải xuất hiện hợp lệ trong log và tất cả item phải hoàn tất.

| Thành phần | Mô hình và loại |
|---|---|
| Capacity | \(0\le \sum_{i\in\mathrm{stack}_{v,k}} q_i\le Q_v\) kiểm tại initial và sau từng thao tác. Capacity homogenous và dương. Hard |
| Pickup–delivery và same vehicle | Mỗi item được pickup trước delivery, đúng factory và đúng xe, không lặp, route kết thúc hết hàng. Hard |
| LIFO | Với delivery của \(i\), top stack tại thời điểm thao tác phải là \(i\); dỡ trước nạp trong cùng visit. Hard |
| Dock | Số xe đang giữ cổng tại factory \(f\) không vượt \(b_f\). Forecast xếp arrival và cổng rảnh bằng heap. Thời gian chờ \(\max(0,start-arrival)\). Hard resource |
| Service | \(service=1800+240\sum_{i\in drop}q_i+240\sum_{i\in pick}q_i\) s mỗi visit. Cổng giữ trong toàn bộ service. Hard timing |
| Travel | \(\mathrm{arrival}_{k+1}=\mathrm{departure}_{k}+\tau(f_k,f_{k+1})\) với OD time ở giây. Cùng factory bằng 0. Hard timing |
| Release | Policy chỉ thấy item sau release; builder dựng provider event, quyết định theo slot 600 giây. Hard |
| Commitment | Current visit không sửa; destination/ETA giữ khi đã công bố và phần việc physical committed phải còn trên plan. Hard |
| Delivery deadline | \(e_o\) dùng tính tardiness, cho phép giao trễ và cộng vào J. Soft |

Không đưa earliest-start/service windows tổng quát của lớp Visit/Vehicle vào constraints mặc định của benchmark này. Builder case DPDP không gán các bound đó cho nhóm. Independent scoring đọc lại log và input để kiểm OD, pickup/delivery, completion và J. Independent feasibility audit đọc plan/commitments và trace. Cả completeness, audit, counts và score match phải PASS. Numeric/feasibility lỗi, timeout hoặc thiếu item dẫn tới J null và loại khỏi parent/selection pool; không chèn một J penalty giả. Cache dùng hash AST trong namespace split/protocol/evaluator có kiểm provenance. Duplicate slots vẫn tồn tại trong population, cache không phải replicate. Parallel monitoring retry là nhánh lỗi thủ tục riêng.

Nguồn `NEW/verify_dpdp_score.py:83–201`, `NEW/dpdp_feasibility.py:119–277`, `NEW/dpdp_schedule.py:12–87`, `NEW/dpdp_contract.py:44–158`, `NEW/run_dpdp_insertion.py:398–454`, `NEW/gp_dpdp_100_feasibility.py:495–563,601–728`.

**Hình tương ứng**

- [Capacity theo stack từng bước](figures/constraints/capacity.svg) ([PDF](figures/constraints/capacity.pdf), [PNG](figures/constraints/capacity.png)). Minh họa lý thuyết, không đo.
- [LIFO khi nạp và dỡ](figures/constraints/lifo.svg) ([PDF](figures/constraints/lifo.pdf), [PNG](figures/constraints/lifo.png)). Minh họa lý thuyết.
- [Precedence và same-vehicle](figures/constraints/precedence.svg) ([PDF](figures/constraints/precedence.pdf), [PNG](figures/constraints/precedence.png)). Minh họa lý thuyết.
- [Dock contention và FCFS forecast](figures/constraints/dock.svg) ([PDF](figures/constraints/dock.pdf), [PNG](figures/constraints/dock.png)). Minh họa lý thuyết, không định lượng Test25.
- [V_1 giữ destination đã công bố](figures/constraints/locked_destination.svg) ([PDF](figures/constraints/locked_destination.pdf), [PNG](figures/constraints/locked_destination.png)). p=0 minh họa ngoài miền enumeration, không phải candidate reject quan sát.
- [Timeline travel, chờ dock và service của A1 Test25](figures/routing/a1_test25_timeline.svg) ([PDF](figures/routing/a1_test25_timeline.pdf), [PNG](figures/routing/a1_test25_timeline.png)). Sự kiện thật; khoảng trắng là thời gian rỗi; tổng chờ 0.0 s.

# 6. Toán tử trên tuyến và trên cây

**Pair insertion.** Input là \((Q,g,v,p,d)\) với nhóm pending, đúng mutable suffix và \(p<d\) theo route sau pickup. Output là bản sao plan thay riêng \(Q_v\) bằng
\[
 Q_v[0:p]\circ[P_g]\circ Q_v[p:d-1]\circ[D_g]\circ Q_v[d-1:m_v].
\]
Giữ thứ tự tương đối của mọi visit sẵn có; khóa prefix và ETA, có visit pickup và delivery riêng. Validity đi trước forecast và ranking. Trong NEW, nếu với cùng \(p\), validation báo một vi phạm capacity/LIFO ở cùng xe tại future index \(i<d\), mọi phép dời \(d\) về sau vẫn có prefix vi phạm đó. Lỗi tại chính \(d\) không đủ để prune. Công thức số cặp và chi phí xét toàn đội đã nêu ở mục 4. Không gian mà policy tiếp cận được hẹp hơn toàn bộ DPDP route space vì giữ thứ tự, grouping và assignment cũ; nhóm được xét greedily. Pair insertion được thực hiện khi rollout, độc lập với phép thay subtree khi training. Swap, relocate, exchange và 2-opt không nằm trong policy GP hiện tại.

**Evolutionary operators.** Population được sắp \((J,n,\mathrm{canon})\), chỉ valid. Tournament lấy 3 vị trí có hoàn lại, chọn min khóa. Elite sao chép 1 cá thể tốt nhất. Với offspring, rút \(u_c\), nếu \(u_c<0.8\) chọn donor bằng tournament riêng rồi lấy path rải đều trên node của mỗi AST, gồm root, để thay subtree recipient bằng donor. Với \(u_m<0.3\) rút sau crossover, chọn path trên cây đầu vào của mutation, thay bằng Grow subtree với target không quá \(\min(2,d_\max-\mathrm{len}(p))\). Mỗi operator thử tối đa 10 lần, validate depth/node và schema sau thay; fallback về cây đầu vào của operator khi hết attempt. Copy parent1 khi cả hai phép thử false là reproduction. Accepted attempt có thể giữ nguyên hash; giữ duplicate population positions, cache theo context và hash. Dừng sau G9, không áp early stopping dựa trên J.

Nguồn `NEW/dpdp_insertion.py:254–311,325–420`, `NEW/dpdp_gp.py:186–272` và `NEW/gp_dpdp_100_pop100_runner.py:609–667`.

### Hai event có lineage thật

- A1 G0/M96 recipient path `1.0` nhận donor subtree tại G0/M23 path `0.0`, cho G1/M1 ở attempt 1 hợp lệ. Recipient `pdiv((D + D), (C - D))`, donor `((S - (pdiv(D, T) - (C - C))) * pdiv((pdiv(W, T) * T), W))`, offspring `pdiv((D + D), (S - D))`. SHA-256 của con `1f77f23f9739d8b972b1ff99be354605ba470fd564c3bd1049d0cf8098ca03e9`.
- A1 G7/M74→G8/M5 mutation-only tại `0.0.1` thay C bằng T. Không đổi nhánh phải của root, depth 5 và 23 nodes ở cả hai cây.

Nguồn `dvrpsim\evolution_analysis_20261201\E2_3/OPERATOR_ATTEMPTS.jsonl.gz`, `dvrpsim\evolution_analysis_20261201\E2_3/RECONSTRUCTED_LINEAGE.csv` và các AST gốc.

**Hình tương ứng**

- [Pair Insertion trên tuyến thật trước và sau](figures/routing/t1_pair_insertion.svg) ([PDF](figures/routing/t1_pair_insertion.pdf), [PNG](figures/routing/t1_pair_insertion.png)). Ví dụ thật V_1 và route hash trùng.
- [Crossover thực tế A1 G1/M1](figures/operators/crossover.svg) ([PDF](figures/operators/crossover.pdf), [PNG](figures/operators/crossover.png)). AST và replacement được kiểm hash.
- [Mutation thật tại path 0.0.1](figures/operators/mutation.svg) ([PDF](figures/operators/mutation.pdf), [PNG](figures/operators/mutation.png)). Thay đúng một leaf; AST đầy đủ trong cây so sánh.
- [So sánh hai AST và terminal mutation](figures/trees/a1_mutation_compare.svg) ([PDF](figures/trees/a1_mutation_compare.pdf), [PNG](figures/trees/a1_mutation_compare.png)). AST thực tế; chỉ một lá khác.

# 7. Function Set, Terminal Set và đơn vị

| Function | Arity | Kết quả từ hai con \(a,b\) hữu hạn | Ý nghĩa số học và thang đo |
|---|---:|---|---|
| Addition | 2 | \(K(a+b)\) | Độ lớn hai thành phần trực tiếp đổi trade-off khi scale riêng |
| Subtraction | 2 | \(K(a-b)\) | Nhạy dấu, độ lớn và cancellation; đổi đơn vị riêng có thể đảo hạng |
| Multiplication | 2 | \(K(ab)\) | Hệ số scale nhân nhau, đổi cả đơn vị dẫn xuất hoặc dấu, dễ chạm clip |
| Protected division | 2 | \(a\) nếu \(|b|\le10^{-9}\), ngược lại \(K(a/b)\) | Mẫu nhỏ chọn nhánh guard, khi đổi scale có thể chuyển nhánh; không triệt tiêu tùy ý |

Không gán ý nghĩa vật lý đồng nhất cho mọi expression. Cộng km với giây hoặc pallet chỉ hợp lệ ở tầng scalar computation, không phải phép cộng các đại lượng đồng thứ nguyên. Constant/ERC không tự đổi theo đơn vị. Clip tại feature và từng phép toán giới hạn biên độ, có thể tạo tie và làm mất tương đương đại số. Hai protected operands có cùng numerical biểu thức trên một miền không bảo đảm cùng trên miền có guard khác.

| Ký hiệu và terminal | Công thức tại snapshot | Đơn vị, đối tượng và miền | Vai trò, liên hệ với J và hạn chế |
|---|---|---|---|
| \(D\), `delta_distance_km` | \(\widehat D_{\rm after}-\widehat D_{\rm before}\), tổng OD leg còn lại trên mọi xe | km, toàn fleet. Có thể 0 hoặc âm/dương, phụ thuộc mạng và tại gần 0 có sai số float | Gợi ý chi phí biên routing. Dự báo không chia số xe, không bằng realized average distance. Không biết tác động qua future orders |
| \(T\), `delta_tardiness_seconds` | \(\sum_o[\widehat C_o-e_o]^+_{\rm after}-\sum_o[\widehat C_o-e_o]^+_{\rm before}\), mỗi vế trên admitted set tương ứng | giây, mọi đơn gốc và xe. Có thể 0, âm hoặc dương theo dự báo lịch | Cùng loại đại lượng trễ của J nhưng khác scope và là delta không trọng số 10.000/3.600 |
| \(W\), `delta_waiting_seconds` | \(\sum_{v,k}(\widehat{start}-\widehat{arrival})_{\rm after}-\sum_{v,k}(\widehat{start}-\widehat{arrival})_{\rm before}\) | xe·giây, dock queues toàn fleet; âm, 0 hoặc dương | Tác động gián tiếp đến arrival sau, J không có hạng W riêng. W bằng 0 trong R001 không cho phép bỏ feature |
| \(S\), `new_order_slack_seconds` | \(e_{o(g)}-\max_{i\in I_{o(g)}\cap(A\cup I_g)}\widehat{arrival}_i^{delivery}\) | giây, đơn gốc của group, gồm các item đã admitted trước và group thử. Âm khi dự báo muộn, 0 đúng hạn | Đo độ dư trước deadline của phần đơn đã được nhận, không giả định tất cả nhóm tương lai. Có quan hệ với T nhưng T gộp mọi đơn và là delta |
| \(C\), `min_residual_capacity` | \(\min_{k\in \mathrm{initial,current,future}}\{Q_v-\sum_{i\in \mathrm{stack}_{v,k}}q_i\}\), qua từng thao tác | pallet chuẩn, riêng xe thử. \(0\) đến \(Q_v\) trên feasible, ngoại trừ sai số float. Không normalize | Đo nút thắt capacity còn lại cho cả route, không chỉ load cuối hay tại pickup. Không có hạng C riêng trong J |

Tất cả terminal được forecast sau feasibility, giá trị raw được cast float, reject nonfinite và clip. Forecast \(\widehat C_o\) lấy max arrival của các item đã admitted và đã đưa vào kế hoạch thử; hoàn thành riêng đã biết lấy từ snapshot. Các vế thời gian dùng đơn vị giây, distance dùng km, load pallet. Fleet count, ID xe, vị trí chèn không được truyền như feature.

**Thang đo.** Nếu \(f_T(x')=h(f_T(x))\) với cùng hàm tăng nghiêm ngặt \(h\) cho mọi candidate trong một state, ranking và ties được giữ cùng tie key. Một scale dương chung có thể bảo toàn cây thuần đồng nhất bậc \(k\) khi không đổi branch guard, clipping hoặc rounding. Ví dụ cây đã đánh giá A1 G0/M0 \(((T+D)+(D+T))\) trên group đầu R001 có \(T=0\). Đổi riêng km→m nhân score bởi 1000 trong miền này; 15,1 và 51,8 km cho 30,2 và 103,6, sau đổi là 30.200 và 103.600. Trên T1, đổi riêng terminal T/W/S giây→giờ, giữ D,C và ERC/eps/clip, đổi top-1 của A1 G8/M5 từ V_1:1:2 sang V_4:1:2 (bảng chi tiết bên dưới). Tập feasible của cùng snapshot giữ nguyên. Nếu toàn hệ thống đổi đơn vị, phải đổi nhất quán OD, release, due, slot, horizon mô phỏng và service rate, giữ wall timeout theo giây thật. Có thể khôi phục canonical features trước cây và J. Với \(d'=a_d d\) và \(t'=a_t t\), dùng \(J=D'/(a_dN)+10\,000 L'/(3\,600a_t)\). Phép thử trên dữ liệu có sẵn chưa đo kết quả retraining.

Nguồn `NEW/dpdp_gp.py:13–17,138–191`, `NEW/dpdp_insertion.py:174–226,245–250`, `NEW/dpdp_schedule.py:12–87`.

### Phân bố trên dữ liệu thật

Ở T1, `V_1:1:2` có (3 km, 0 s, 0 xe·s, 7.599 s, 11,25 pallet) và `V_2:3:4` có (0,8 km, 6.657 s, 0 xe·s, −1.821 s, 0 pallet). R001 có 21 group, 561 examined, 292 feasible vectors, 269 rejected. Thống kê trên feasible, SD mẫu số N, phân vị nội suy tại (N−1)p. Zero so chính xác, NaN và Inf được đếm riêng. Spearman dùng cùng hàng candidate và tied average ranks. W hằng 0 nên tương quan không xác định.

| Terminal | N | Min | Max | Mean | Median | SD | P1 | P5 | P95 | P99 | % zero | % NaN | % Inf |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D | 292 | -7.10543e-15 | 82.8 | 17.6195 | 14.55 | 21.2566 | 0 | 0.21 | 75.5 | 82.109 | 3.42% | 0.00% | 0.00% |
| T | 292 | 0 | 47,315 | 6,256.49 | 2,179 | 9,356.7 | 0 | 0 | 25,442 | 41,931.8 | 41.78% | 0.00% | 0.00% |
| W | 292 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 100.00% | 0.00% | 0.00% |
| S | 292 | -20,681 | 11,981 | 1,605.54 | 3,719 | 6,908.5 | -18,930 | -10,576.5 | 10,077.9 | 11,581.5 | 0.34% | 0.00% | 0.00% |
| C | 292 | 0 | 14.75 | 9.17894 | 13 | 5.99306 | 0 | 0 | 14.5 | 14.75 | 28.42% | 0.00% | 0.00% |

| Spearman | D | T | W | S | C |
| --- | --- | --- | --- | --- | --- |
| D | 1.0000 | 0.4164 | — | -0.3589 | -0.0916 |
| T | 0.4164 | 1.0000 | — | -0.7328 | -0.6413 |
| W | — | — | — | — | — |
| S | -0.3589 | -0.7328 | — | 1.0000 | 0.6317 |
| C | -0.0916 | -0.6413 | — | 0.6317 | 1.0000 |

Đổi T/W/S sang giờ, giữ tập candidate T1:

| Candidate | Score giây | Score giờ | Hạng giây | Hạng giờ |
| --- | --- | --- | --- | --- |
| V_1:1:2 | -5076.989000000006 | -12.396222222222224 | 1 | 3 |
| V_2:3:4 | 44298552.22875 | -0.35120763888886586 | 12 | 10 |
| V_4:1:2 | -4564.485652173919 | -12.924239130434787 | 2 | 1 |

Nguồn `dvrpsim\evolution_analysis_20261201\E2_5/evidence/R001/captured_candidates.jsonl.gz` và `dvrpsim\evolution_analysis_20261201\E2_5/COMMON_STATE_CANDIDATE_SCORES.csv.gz`.

**Hình tương ứng**

- [Histogram năm terminal trên R001](figures/features/terminal_histograms.svg) ([PDF](figures/features/terminal_histograms.pdf), [PNG](figures/features/terminal_histograms.png)). Đếm candidate, phụ thuộc trong một rollout.
- [Boxplot năm terminal trên R001](figures/features/terminal_boxplots.svg) ([PDF](figures/features/terminal_boxplots.pdf), [PNG](figures/features/terminal_boxplots.png)). Không dùng để suy waiting hằng 0 tổng quát.
- [Độ lớn trên thang log theo số raw](figures/features/terminal_magnitude.svg) ([PDF](figures/features/terminal_magnitude.pdf), [PNG](figures/features/terminal_magnitude.png)). Chẩn đoán thang đo, log không dùng cho evaluator.
- [Heatmap Spearman của 5 terminal](figures/features/terminal_correlation.svg) ([PDF](figures/features/terminal_correlation.pdf), [PNG](figures/features/terminal_correlation.png)). Candidate khả thi của 1 rollout; không làm kiểm định độc lập.
- [Đổi thời gian giây sang giờ tại T1](figures/features/t1_scale_rank.svg) ([PDF](figures/features/t1_scale_rank.pdf), [PNG](figures/features/t1_scale_rank.png)). Offline rescore, không rollout.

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


**Hình tương ứng**

- [Tỷ lệ sử dụng operator theo 5.346 slot](figures/evolution/operator_calls.svg) ([PDF](figures/evolution/operator_calls.pdf), [PNG](figures/evolution/operator_calls.png)). 54 elite được loại khỏi mẫu số; có 54 elite trong 5.400 slot.
- [Tỷ lệ crossover đổi genotype theo cấu hình](figures/evolution/crossover_changed.svg) ([PDF](figures/evolution/crossover_changed.pdf), [PNG](figures/evolution/crossover_changed.png)). Tổng 4.060/4.301; không đo thay đổi phenotype.
- [Best Train J theo generation](figures/evolution/best_j.svg) ([PDF](figures/evolution/best_j.pdf), [PNG](figures/evolution/best_j.png)). G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse.
- [Mean và median Train J theo generation](figures/evolution/mean_median_j.svg) ([PDF](figures/evolution/mean_median_j.pdf), [PNG](figures/evolution/mean_median_j.png)). G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse.
- [Unique genotype theo generation](figures/evolution/unique.svg) ([PDF](figures/evolution/unique.pdf), [PNG](figures/evolution/unique.png)). G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse.
- [Mean và max depth theo generation](figures/evolution/depth.svg) ([PDF](figures/evolution/depth.pdf), [PNG](figures/evolution/depth.png)). G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse.
- [Mean và max nodes theo generation](figures/evolution/nodes.svg) ([PDF](figures/evolution/nodes.pdf), [PNG](figures/evolution/nodes.png)). G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse.
- [Crossover attempts bị loại theo cấu hình](figures/evolution/crossover_rejected.svg) ([PDF](figures/evolution/crossover_rejected.pdf), [PNG](figures/evolution/crossover_rejected.png)). 328 reject, 0 fallback; 327 depth, 1 node theo replay.
- [DAG đầy đủ của cây tốt nhất A1](figures/evolution/a1_lineage.svg) ([PDF](figures/evolution/a1_lineage.pdf), [PNG](figures/evolution/a1_lineage.png)). Full stored ancestor DAG; vị trí cùng hash vẫn tách theo ID.

## Danh mục hình

| Hình | Ý nghĩa | Nguồn | PDF |
| --- | --- | --- | --- |
| overall | Overall Framework. Instance 9 NEW matrix | ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_pop100_train75_runner.py \| dvrpsim/evolution_analysis_20261201/RUN_INVENTORY.csv | [overall](figures/framework/overall.pdf) |
| fitness_loop | Fitness Evaluation Framework. Implementation NEW | ablation_instance9_e1/e0_isolated/NEW/run_dpdp_insertion.py \| ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py \| ablation_instance9_e1/e0_isolated/NEW/verify_dpdp_score.py | [fitness_loop](figures/framework/fitness_loop.pdf) |
| gp_evolution | GP Evolution Framework. Implementation NEW | ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_pop100_runner.py \| ablation_instance9_e1/e0_isolated/NEW/dpdp_gp.py | [gp_evolution](figures/framework/gp_evolution.pdf) |
| search_spaces | Quan hệ GP search space và DPDP solution space. Implementation NEW | ablation_instance9_e1/e0_isolated/NEW/dpdp_gp.py \| ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py \| ablation_instance9_e1/e0_isolated/NEW/verify_dpdp_score.py | [search_spaces](figures/framework/search_spaces.pdf) |
| a1_g0_m26 | AST đầy đủ của A1 G0/M26. AST thực tế, đã kiểm hash | ablation_instance9_matrix_parallel/runs/w16/A1/trees/g0_m26.json \| ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/a53fb4f861e6649c55fb46e42c6467a352b4270695b4c10b1e31cdb444033656/rollout_summary.json | [a1_g0_m26](figures/trees/a1_g0_m26.pdf) |
| a1_g7_m74 | AST đầy đủ của A1 G7/M74. AST thực tế, đã kiểm hash | ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g07_m74_53867fdab042.json \| ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/53867fdab0422574ddac03d3e905a63961331e27689b303af99f8b25e0a77509/rollout_summary.json | [a1_g7_m74](figures/trees/a1_g7_m74.pdf) |
| a1_g8_m5 | AST đầy đủ của A1 G8/M5. AST thực tế, đã kiểm hash | ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g08_m05_47747697604f.json \| ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef/rollout_summary.json | [a1_g8_m5](figures/trees/a1_g8_m5.pdf) |
| a1_mutation_compare | So sánh hai AST và terminal mutation. AST thực tế; chỉ một lá khác | ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g07_m74_53867fdab042.json \| ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g08_m05_47747697604f.json \| dvrpsim/evolution_analysis_20261201/E2_3/OPERATOR_ATTEMPTS.jsonl.gz | [a1_mutation_compare](figures/trees/a1_mutation_compare.pdf) |
| t1_before | T1: trạng thái đội xe và tuyến tương lai. Dữ liệu thực tế tại t = 60600 s | dvrpsim/evolution_analysis_20261201/E2_5/evidence/T1_FOCAL_STATE.json | [t1_before](figures/routing/t1_before.pdf) |
| t1_candidates | T1: ba phương án chèn đã kiểm hash. Cùng snapshot; số loại là aggregate | dvrpsim/evolution_analysis_20261201/E2_5/evidence/T1_FOCAL_STATE.json \| dvrpsim/evolution_analysis_20261201/E2_5/COMMON_STATE_CANDIDATE_SCORES.csv.gz \| dvrpsim/evolution_analysis_20261201/E2_5/evidence/R001/captured_candidates.jsonl.gz | [t1_candidates](figures/routing/t1_candidates.pdf) |
| t1_scores | T1: five terminals và scores của cả hai cây. Đã tính lại score và xếp hạng từng candidate | dvrpsim/evolution_analysis_20261201/E2_5/COMMON_STATE_CANDIDATE_SCORES.csv.gz | [t1_scores](figures/routing/t1_scores.pdf) |
| t1_pair_insertion | Pair Insertion trên tuyến thật trước và sau. Ví dụ thật V_1 và route hash trùng | dvrpsim/evolution_analysis_20261201/E2_5/evidence/T1_FOCAL_STATE.json \| dvrpsim/evolution_analysis_20261201/E2_5/COMMON_STATE_CANDIDATE_SCORES.csv.gz \| ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py | [t1_pair_insertion](figures/routing/t1_pair_insertion.pdf) |
| a1_test25_routes | Lời giải Test25 thực hiện của 5 xe. Chuỗi OD thực từ log, kể cả visit liên tiếp cùng nhà máy | ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/test/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef/runner/simulation.log | [a1_test25_routes](figures/routing/a1_test25_routes.pdf) |
| a1_test25_timeline | Timeline travel, chờ dock và service của A1 Test25. Sự kiện thật; khoảng trắng là thời gian rỗi; tổng chờ 0.0 s | ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/test/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef/runner/simulation.log | [a1_test25_timeline](figures/routing/a1_test25_timeline.pdf) |
| capacity | Capacity theo stack từng bước. Minh họa lý thuyết, không đo | ablation_instance9_e1/e0_isolated/NEW/dpdp_feasibility.py | [capacity](figures/constraints/capacity.pdf) |
| lifo | LIFO khi nạp và dỡ. Minh họa lý thuyết | ablation_instance9_e1/e0_isolated/NEW/dpdp_feasibility.py | [lifo](figures/constraints/lifo.pdf) |
| precedence | Precedence và same-vehicle. Minh họa lý thuyết | ablation_instance9_e1/e0_isolated/NEW/dpdp_feasibility.py \| ablation_instance9_e1/e0_isolated/NEW/verify_dpdp_score.py | [precedence](figures/constraints/precedence.pdf) |
| dock | Dock contention và FCFS forecast. Minh họa lý thuyết, không định lượng Test25 | ablation_instance9_e1/e0_isolated/NEW/dpdp_schedule.py | [dock](figures/constraints/dock.pdf) |
| locked_destination | V_1 giữ destination đã công bố. p=0 minh họa ngoài miền enumeration, không phải candidate reject quan sát | dvrpsim/evolution_analysis_20261201/E2_5/evidence/T1_FOCAL_STATE.json \| ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py | [locked_destination](figures/constraints/locked_destination.pdf) |
| crossover | Crossover thực tế A1 G1/M1. AST và replacement được kiểm hash | dvrpsim/evolution_analysis_20261201/E2_3/OPERATOR_ATTEMPTS.jsonl.gz \| ablation_instance9_matrix_parallel/runs/w16/A1/trees/g0_m96.json \| ablation_instance9_matrix_parallel/runs/w16/A1/trees/g0_m23.json \| ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g01_m01_1f77f23f9739.json | [crossover](figures/operators/crossover.pdf) |
| mutation | Mutation thật tại path 0.0.1. Thay đúng một leaf; AST đầy đủ trong cây so sánh | dvrpsim/evolution_analysis_20261201/E2_3/OPERATOR_ATTEMPTS.jsonl.gz \| ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g07_m74_53867fdab042.json \| ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g08_m05_47747697604f.json | [mutation](figures/operators/mutation.pdf) |
| terminal_histograms | Histogram năm terminal trên R001. Đếm candidate, phụ thuộc trong một rollout | dvrpsim/evolution_analysis_20261201/E2_5/evidence/R001/captured_candidates.jsonl.gz | [terminal_histograms](figures/features/terminal_histograms.pdf) |
| terminal_boxplots | Boxplot năm terminal trên R001. Không dùng để suy waiting hằng 0 tổng quát | dvrpsim/evolution_analysis_20261201/E2_5/evidence/R001/captured_candidates.jsonl.gz | [terminal_boxplots](figures/features/terminal_boxplots.pdf) |
| terminal_magnitude | Độ lớn trên thang log theo số raw. Chẩn đoán thang đo, log không dùng cho evaluator | dvrpsim/evolution_analysis_20261201/E2_5/evidence/R001/captured_candidates.jsonl.gz | [terminal_magnitude](figures/features/terminal_magnitude.pdf) |
| terminal_correlation | Heatmap Spearman của 5 terminal. Candidate khả thi của 1 rollout; không làm kiểm định độc lập | dvrpsim/evolution_analysis_20261201/E2_5/evidence/R001/captured_candidates.jsonl.gz | [terminal_correlation](figures/features/terminal_correlation.pdf) |
| t1_scale_rank | Đổi thời gian giây sang giờ tại T1. Offline rescore, không rollout | dvrpsim/evolution_analysis_20261201/E2_5/COMMON_STATE_CANDIDATE_SCORES.csv.gz \| ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g08_m05_47747697604f.json | [t1_scale_rank](figures/features/t1_scale_rank.pdf) |
| operator_calls | Tỷ lệ sử dụng operator theo 5.346 slot. 54 elite được loại khỏi mẫu số; có 54 elite trong 5.400 slot | dvrpsim/evolution_analysis_20261201/E2_3/OPERATOR_EFFECTIVENESS.csv | [operator_calls](figures/evolution/operator_calls.pdf) |
| crossover_changed | Tỷ lệ crossover đổi genotype theo cấu hình. Tổng 4.060/4.301; không đo thay đổi phenotype | dvrpsim/evolution_analysis_20261201/E2_3/OPERATOR_EFFECTIVENESS.csv | [crossover_changed](figures/evolution/crossover_changed.pdf) |
| best_j | Best Train J theo generation. G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse | dvrpsim/evolution_analysis_20261201/E2_2/GENERATION_METRICS.csv | [best_j](figures/evolution/best_j.pdf) |
| mean_median_j | Mean và median Train J theo generation. G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse | dvrpsim/evolution_analysis_20261201/E2_2/GENERATION_METRICS.csv | [mean_median_j](figures/evolution/mean_median_j.pdf) |
| unique | Unique genotype theo generation. G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse | dvrpsim/evolution_analysis_20261201/E2_2/GENERATION_METRICS.csv | [unique](figures/evolution/unique.pdf) |
| depth | Mean và max depth theo generation. G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse | dvrpsim/evolution_analysis_20261201/E2_2/GENERATION_METRICS.csv | [depth](figures/evolution/depth.pdf) |
| nodes | Mean và max nodes theo generation. G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse | dvrpsim/evolution_analysis_20261201/E2_2/GENERATION_METRICS.csv | [nodes](figures/evolution/nodes.pdf) |
| crossover_rejected | Crossover attempts bị loại theo cấu hình. 328 reject, 0 fallback; 327 depth, 1 node theo replay | dvrpsim/evolution_analysis_20261201/E2_3/OPERATOR_EFFECTIVENESS.csv | [crossover_rejected](figures/evolution/crossover_rejected.pdf) |
| a1_lineage | DAG đầy đủ của cây tốt nhất A1. Full stored ancestor DAG; vị trí cùng hash vẫn tách theo ID | dvrpsim/evolution_analysis_20261201/E2_3/lineage_graphs/ANCESTOR_DAGS.json | [a1_lineage](figures/evolution/a1_lineage.pdf) |

## Nghiệm thu

| # | Nhiệm vụ | Trạng thái | Bằng chứng | Giới hạn |
| --- | --- | --- | --- | --- |
| 1 | Lược đồ tổng quát | COMPLETED | Bốn framework có source và SVG/PDF/PNG | Campaign NEW của Instance 9. |
| 2 | Biểu diễn cá thể GP | COMPLETED | Bốn AST, hash, biểu thức, count, J theo receipt và hình mutation | Không điền điểm thiếu receipt phù hợp. |
| 3 | Biểu diễn lời giải DPDP | COMPLETED | Trace T1, 12 ranking, 5 tuyến và timeline Test25 | T1 chỉ có tổng 13 rejected. Test25 ghi nhận chờ dock 0 s. |
| 4 | Routing và sequencing | COMPLETED | Mô hình trạng thái/candidate/tie, pseudocode và hình vị trí chèn | EDD và thứ tự visit cũ được giữ. |
| 5 | Đánh giá một lời giải | COMPLETED | Công thức J, tính lại Test25, mô hình constraints và 5 hình riêng | Earliest-start tổng quát ngoài scope builder DPDP. |
| 6 | Toán tử di chuyển | COMPLETED | Pair insertion thật, crossover/mutation có AST và lineage đã đối chiếu | Toán tử thuộc lĩnh vực tương ứng. |
| 7 | Function/Terminal Set | COMPLETED | Ngữ nghĩa, 292 vector, histogram/boxplot/log/heatmap và đổi đơn vị | W hằng trên R001; không có feature rejected. |
| 8 | Mức độ lai ghép | COMPLETED | 9 hình evolution, 60 generation rows và 54 replay transitions | Một seed và một mức xác suất crossover. |
