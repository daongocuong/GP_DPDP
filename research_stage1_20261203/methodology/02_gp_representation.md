> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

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


## Hình minh họa