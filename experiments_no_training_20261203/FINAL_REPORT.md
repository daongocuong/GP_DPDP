# GP-DPDP: E2, E3.1, E3.2 va E1 so bo - 03/12/2026

Phạm vi: Instance 9, Validation20 development, evaluator NEW đã ghim, seed 0. Không training và không mở sealed holdout.

## Kết quả kiểm chứng

- 252 snapshot từ 12 diagnostic trajectory; 3738 candidate khả thi có vector. Tất cả 252 lần tái chấm RAW khớp action, score và feature lịch sử.
- Sáu cây được chấm offline dưới năm cấu hình. Panel rollout chính có ba cây A1 và 15 tổ hợp; cả 15 hoàn thành, qua feasibility/route audit và chấm điểm độc lập.
- Đổi top-1 offline lớn nhất: A2_BEST với TIME_HOUR, 73.0% snapshot có ít nhất hai candidate.
- Rollout giảm J nhiều nhất trong panel: A1_G0_M26 TIME_HOUR, ΔJ=-1053574.422222222222222222222. Tăng nhiều nhất: A1_G8_M5 TIME_HOUR, ΔJ=16356.63555555555555555555555.
- E1: 3600 vị trí offspring sau G0; 1988 crossover-only, 878 combined, 212 mutation-only, 486 reproduction, 36 elite.
- 2866 crossover calls, 3148 attempts, 282 rejected, 2702 changed; mutation 1090 calls, 1055 changed.

## E2 - Năm terminal

Ký hiệu thống nhất: D=delta_distance_km; T=delta_tardiness_seconds; W=delta_waiting_seconds; S=new_order_slack_seconds; C=min_residual_capacity. D/T/W là chênh lệch forecast toàn đội; S là slack forecast của order mới; C là tải trống tối thiểu trên route của xe đang xét. Đây là dự báo candidate, không phải tổng kết thực hiện sau rollout.

| Terminal | Mean raw | Median raw | Zero | P95 raw |
|---|---:|---:|---:|---:|
| D | 17.2 | 14.4 | 4.0% | 76.4 |
| T | 8.07e+03 | 4.02e+03 | 34.1% | 3.22e+04 |
| W | 0 | 0 | 100.0% | 0 |
| S | 934 | 2.46e+03 | 0.1% | 1.02e+04 |
| C | 9.23 | 10 | 22.8% | 14.8 |

Trong 12 capture, W bằng 0 ở toàn bộ candidate nên correlation chứa W không xác định. Không suy ra W vô ích trong toàn bộ hệ thống. T và S có độ lớn số học vượt D và C; việc cộng/nhân giữa đơn vị khác nhau làm cây có thể nhạy với cách biểu diễn.
Tần suất terminal trong AST được lưu riêng theo member positions và unique tree hash. Sự xuất hiện trong cây không đồng nghĩa với ảnh hưởng hành vi. Các can thiệp 0, 0.1, 0.5, 2, 10 và median chỉ là phép chẩn đoán frozen tree.

## E3.1 - Chấm lại cùng candidate set

RAW, TIME_MIN (T/W/S chia 60), TIME_HOUR (chia 3600), DISTANCE_M (D nhân 1000), CAP_RATIO (C/Q_v) chỉ đổi vector trước TreeRanker. CAP_RATIO là chuẩn hóa theo capacity xe, không phải đổi đơn vị thuần túy. Cây, ERC, pdiv epsilon 1e-9, clipping 1e12, candidate set và tie key giữ nguyên.

T1 A1 G8/M5: RAW chọn V_1:1:2; TIME_HOUR chọn V_4:1:2 trên cùng snapshot đã lưu. Bảng `CANDIDATE_SCALING_RESULTS.csv` có feature raw/scaled và score từng candidate. Heatmap top-1 là tỷ lệ trong snapshot có ít nhất hai candidate; các snapshot cùng trajectory phụ thuộc nhau.

## E3.2 - Full rollout

Giữ J = D_total/N + 10000 L_total/3600 (km, giây; N=5 xe). Bảng dưới dùng cùng Validation20 và seed 0; J nhỏ hơn tốt hơn. `ROLLOUT_COMPARISON.csv` lưu ΔJ chính xác bằng Decimal.

| Tree | RAW J | TIME_MIN J | TIME_HOUR J | DISTANCE_M J | CAP_RATIO J |
|---|---:|---:|---:|---:|---:|
| A1_G8_M5 | 14,190.62 | 14,231.16 | 30,547.25 | 15,989.56 | 14,190.62 |
| A1_G7_M74 | 225,859.54 | 156,995.71 | 3,825.74 | 18,119.49 | 173,941.59 |
| A1_G0_M26 | 1,078,332.88 | 104,761.30 | 24,758.46 | 1,078,332.88 | 929,146.21 |

RAW G8/M5 tái hiện lịch sử V002: J, toàn chuỗi action, score và feature khớp. Toàn bộ 15 rollout hoàn tất và có audit PASS. `FIRST_DECISION_DIVERGENCE.csv` xác định decision đầu tiên khác; không ghép các decision sau khi trajectory đã phân kỳ làm cùng snapshot.
Dock waiting thực hiện bằng 0 giây trong cả 15 rollout (42 lần service mỗi rollout), tính từ cặp log `service is requested` -> `service is started` của từng xe. `ROLLOUT_RESULTS.csv` lưu tổng giây và số lượt service. Đây là đại lượng thực hiện, khác terminal W dự báo tại candidate.

## E1 sơ bộ - Crossover lịch sử

Hai phép rút crossover p=0.8 và mutation p=0.3 độc lập. Các tỷ lệ dưới đây là mô tả một seed, bốn run; combined không được quy hết tác động cho crossover. Fitness parent và child chỉ so trong cùng run/split/evaluator.
Trong 3148 lần thử crossover, 282 bị từ chối vì giới hạn cây, retry tương ứng; fallback 0. Mutation không có reject/fallback. Số lần gọi là số slot, không phải số attempt.
Bốn run có 4.000 member positions trong G0-G9; tổng duplicate theo từng generation là 162 (4,05%). Max depth quan sát 8, max nodes 67. `POPULATION_DIVERSITY.csv` và `TREE_COMPLEXITY.csv` lưu riêng từng run/generation; đây là mô tả quần thể, không phải replicate độc lập.

| Operator | Số vị trí | Improved vs parent1 | Same | Worse | Invalid/missing |
|---|---:|---:|---:|---:|---:|
| crossover_only | 1988 | 325 | 531 | 1132 | 0 |
| combined | 878 | 138 | 118 | 622 | 0 |
| mutation_only | 212 | 23 | 58 | 131 | 0 |
| reproduction | 486 | 0 | 486 | 0 | 0 |
| elite | 36 | 0 | 36 | 0 | 0 |

Tăng/giảm fitness quan sát không xác định xác suất crossover tối ưu. E1 chính thức cần training nhiều mức crossover và nhiều seed; hiện chưa chạy.

## Giới hạn

12 diagnostic trajectory có thể tái sử dụng cùng state và cùng source lineage; tỷ lệ không là replicate độc lập. Ba cây rollout đều thuộc A1 Train55; chưa có rollout A2/C1/C2. Validation20 nằm trong Train75 của A2/C2 nên không phải held-out cho hai cây đó. Test25 đã quan sát trước đây, không được gọi independent Test. E3.3 và multi-seed chưa chạy. Các thay đổi J chỉ mô tả frozen tree dưới cách biểu diễn mới, không chứng minh GP học thích nghi.

## Hình

- `figures/terminal_magnitude.svg`
- `figures/terminal_histograms.svg`
- `figures/terminal_correlation.svg`
- `figures/terminal_frequency.svg`
- `figures/terminal_sensitivity.svg`
- `figures/offline_top1.svg`
- `figures/operator_positions.svg`
- `figures/rollout_J.svg`
- `figures/dock_waiting.svg`
- `figures/first_divergence_routes.svg`
- `figures/delivery_timeline.svg`

## Tài nguyên thực tế

Phân tích offline dùng chung cho E2, E3.1 và E1 sơ bộ: 91.8 s. 15 lần khởi chạy rollout E3.2: 49.5 s cộng dồn. Artifact trong thư mục thí nghiệm tại thời điểm đo: 172.54 MiB (227 tệp). Thời gian viết báo cáo và kiểm tra hình không được đo trong hai số runtime này.
