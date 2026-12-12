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

## Hình minh họa

- [Histogram năm terminal trên R001](../figures/features/terminal_histograms.svg) ([PDF](../figures/features/terminal_histograms.pdf), [PNG](../figures/features/terminal_histograms.png)). Đếm candidate, phụ thuộc trong một rollout.
- [Boxplot năm terminal trên R001](../figures/features/terminal_boxplots.svg) ([PDF](../figures/features/terminal_boxplots.pdf), [PNG](../figures/features/terminal_boxplots.png)). Không dùng để suy waiting hằng 0 tổng quát.
- [Độ lớn trên thang log theo số raw](../figures/features/terminal_magnitude.svg) ([PDF](../figures/features/terminal_magnitude.pdf), [PNG](../figures/features/terminal_magnitude.png)). Chẩn đoán thang đo, log không dùng cho evaluator.
- [Heatmap Spearman của 5 terminal](../figures/features/terminal_correlation.svg) ([PDF](../figures/features/terminal_correlation.pdf), [PNG](../figures/features/terminal_correlation.png)). Candidate khả thi của 1 rollout; không làm kiểm định độc lập.
- [Đổi thời gian giây sang giờ tại T1](../figures/features/t1_scale_rank.svg) ([PDF](../figures/features/t1_scale_rank.pdf), [PNG](../figures/features/t1_scale_rank.png)). Offline rescore, không rollout.
