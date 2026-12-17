> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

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

## Hình minh họa

- [Capacity theo stack từng bước](../figures/constraints/capacity.svg) ([PDF](../figures/constraints/capacity.pdf), [PNG](../figures/constraints/capacity.png)). Minh họa lý thuyết, không đo.
- [LIFO khi nạp và dỡ](../figures/constraints/lifo.svg) ([PDF](../figures/constraints/lifo.pdf), [PNG](../figures/constraints/lifo.png)). Minh họa lý thuyết.
- [Precedence và same-vehicle](../figures/constraints/precedence.svg) ([PDF](../figures/constraints/precedence.pdf), [PNG](../figures/constraints/precedence.png)). Minh họa lý thuyết.
- [Dock contention và FCFS forecast](../figures/constraints/dock.svg) ([PDF](../figures/constraints/dock.pdf), [PNG](../figures/constraints/dock.png)). Minh họa lý thuyết, không định lượng Test25.
- [V_1 giữ destination đã công bố](../figures/constraints/locked_destination.svg) ([PDF](../figures/constraints/locked_destination.pdf), [PNG](../figures/constraints/locked_destination.png)). p=0 minh họa ngoài miền enumeration, không phải candidate reject quan sát.
- [Timeline travel, chờ dock và service của A1 Test25](../figures/routing/a1_test25_timeline.svg) ([PDF](../figures/routing/a1_test25_timeline.pdf), [PNG](../figures/routing/a1_test25_timeline.png)). Sự kiện thật; khoảng trắng là thời gian rỗi; tổng chờ 0.0 s.
