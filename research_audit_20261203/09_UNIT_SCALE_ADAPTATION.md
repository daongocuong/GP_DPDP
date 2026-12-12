# Đổi đơn vị và khả năng thích nghi

## Chỉ đổi terminal trước khi chấm cây

Giữ cùng snapshot, generator, validator vật lý và scorer. Với `x'_i=a_i x_i`, priority có thể đổi và chọn route khác, khiến trajectory và J thực hiện khác. Tập feasible của snapshot cố định giữ nguyên. Khi policy đã chọn khác, snapshot tiếp theo, tập candidate và landscape theo genotype có thể đổi. Phút/giờ dùng 1/60 hay 1/3600, km→m dùng 1000, pallet→tỷ lệ `C/Q_v`. Chuẩn hóa tuyến tính theo mean/std còn có phần dịch, clipping ngoại lai là phép phi tuyến. Mean/std hoặc min/max phải fit từ Train, có rule cho feature phương sai 0, freeze cho Validation/Test nếu dùng nghiên cứu.

Một phép đổi bảo toàn ranking nếu trên miền đang xét tồn tại một hàm tăng nghiêm ngặt chung `f(x')=g(f(x))`, ties cũng giữ và tie key không thay. Phép cộng/trừ giữa các feature có hệ số scale khác nhau làm thay trade-off, phép nhân kết hợp các hệ số của từng nhánh, phép chia có thể triệt hệ số nhau khi không cắt nhánh. Hằng raw không tự đổi. Nếu cùng chiều kích/luật scale và toàn cây đồng nhất bậc k, scale chung dương có thể nhân score với một hệ số dương trong miền chưa clip/bảo vệ. Bộ primitive hiện cho phép cộng km với giây, hay giây² với pallet. Các biểu thức vẫn có nghĩa số học nhưng không bảo đảm đồng nhất đơn vị. Điều kiện `abs(denominator)≤1e−9` và clip `±1e12` là ngưỡng raw; scale đổi có thể chuyển nhánh hoặc tạo tie mới, khuếch đại near-zero/round-off. `NEW/dpdp_gp.py:16–17,146–182`.

### Hai phép tính trên cây đã đánh giá

- **Bảo toàn trên miền con quan sát được.** A1 G0/M0 (Train J 142.068,266666…), hash `9cc61c31f89b7b777ad4c19d2953599c8d07d5973f4ef3f7446e82d76ad89795`, cây `((T+D)+(D+T))`. Trên nhóm đầu R001, 5 candidate có T=0. Đổi riêng D km→m cho `f'=1000 f` trong miền này, các score/giá trị trung gian dưới cap. Ví dụ D 15,1 vs 51,8 km cho 30,2 vs 103,6, thành 30.200 vs 103.600. Tie key như cũ. Cây vẫn nhạy khi T khác 0. `ablation_instance9_matrix_parallel/runs/w16/A1/trees/g0_m00.json`; `E2_5/evidence/R001/captured_candidates.jsonl.gz`.
- **Đổi top-1 tại chính snapshot T1 đã lưu.** A1 G8/M5 có `T² − (S+C) − pdiv(S+0.783−(T+T), (T−W)C−D)` với thứ tự AST trong báo cáo cây. Đổi đồng thời T/W/S giây→giờ, giữ D,C và const. Chấm offline 12 candidate; top-1 chuyển từ V_1:1:2 sang V_4:1:2. Đây là đổi input của cây trên cùng dữ liệu đã lưu, không phải kết quả rollout hoặc retraining.

## Đổi nhất quán toàn hệ thống

Nếu chỉ đổi biểu diễn vật lý, giữ nguyên semantics bằng cách chuyển cùng release/deadline, travel, service (kể cả s/pallet), horizon mô phỏng, slot 600 s, ETA/dock, floors/precision và ràng buộc tải. Wall timeout vẫn là thời gian thực, không đổi theo đơn vị mô phỏng. Giữ tương đương J bằng cách quy km và giây về canonical trước scorer, hoặc với đơn vị mới `t'=a_t t_seconds` và `d'=a_d d_km` dùng `J = D'_total/(a_d N)+10000 L'/(3600 a_t)`. Nếu dùng C/Q, với fleet capacity đồng nhất đó là scale dương chung; toàn hệ thống phải đổi quantity/capacity và nghịch đảo hệ số service theo lượng. Với capacity khác nhau, normalization theo xe có thể đổi thứ tự ngay cả luật chỉ dùng C.

Giữ cùng priority/trajectory ngay cả khi đổi đơn vị vật lý bằng cách khôi phục x canonical trước cây và bảo toàn precision/tie/threshold. Nếu đưa trực tiếp x' vào cây cũ thì ranking có thể đổi như bảng dưới, dù feasibility và công thức J có biểu diễn tương đương về toán học. Dịch đơn vị đúng còn cần đồng nhất parser/log và guard OD, nên sửa một hằng số riêng lẻ không đủ. `dpdp_problemdata.py:8–106`; `dpdp_main.py:112–167`; `verify_dpdp_score.py:83–108`.

Huấn luyện lại dưới thang mới có thể tìm cây với cấu trúc/const khác, nhưng quy mô ERC, giới hạn depth/nodes, guard chia, clip và sampling khiến search space hiệu dụng đổi. Hồ sơ hiện chỉ có chẩn đoán độ lớn terminal và đảo hạng trên trace, chưa có đối chứng train lại theo các thang đo hay bằng chứng generalization.

| Ứng viên | Score gốc | Score với T/W/S theo giờ |
|---|---|---|
| V_1:1:2 | -5,076.989000000 | -12.396222222 |
| V_4:1:2 | -4,564.485652174 | -12.924239130 |
| V_2:3:4 | 44,298,552.228749998 | -0.351207639 |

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
