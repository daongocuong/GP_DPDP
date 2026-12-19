# E5 – Deadline-aware Selection with Tardiness Tie-break

Thí nghiệm replay hậu nghiệm trên đúng 50 champion F4 r04 và Adaptive đã khóa tại commit `a4262f0`. Không huấn luyện lại GP. Mỗi lượt giữ nguyên cây S/R, Train75/Test25, simulator seed 0, tập đơn và vị trí xuất phát như E0–E4.

## Quy tắc E5

Tại mỗi lựa chọn S theo xe và tập finalist R, ưu tiên theo khóa `(số đơn trễ phát sinh, tổng giây trễ dự báo sau chèn)`. Khi cả hai bằng nhau, dùng điểm GP và tie-break hiện hành. Đơn trễ phát sinh là đơn chuyển từ dự báo đúng hạn sang trễ, cộng đơn mới nếu dự báo trễ; mỗi original order được tính một lần. Hàm J giữ nguyên: `J = km/5 + delay_seconds × 10000/3600`.

S dùng module C++ riêng cho thí nghiệm. Python dựng lại mỗi phương án S từ trạng thái và tính lại khóa ưu tiên cùng điểm GP. R giữ nguyên ranker và tie-break giữa các finalist còn đồng khóa. Không sửa mã GP chính.

## Kết quả trên 50 champion

Giây trễ và km là tổng qua 50 rollout; Std là độ lệch chuẩn mẫu; runtime là median mỗi lượt.

| Cấu hình | Mean J | Median J | Std J | Worst J | Đơn trễ | Tổng giây trễ | Km | Zero-delay | Runtime median (s) | Runtime total (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E0 | 4,111.61 | 61.24 | 8,175.76 | 44,405.10 | 38 | 73,216 | 11,012.7 | 27/50 | 0.355 | 20.13 |
| E1 | 4,201.25 | 50.39 | 9,590.31 | 52,004.04 | 25 | 74,826 | 11,062.2 | 33/50 | 0.533 | 27.19 |
| E2 | 2,725.80 | 41.41 | 7,445.37 | 30,949.09 | 10 | 48,254 | 11,254.8 | 43/50 | 0.542 | 27.46 |
| E3 | 3,556.88 | 51.03 | 6,686.25 | 32,500.15 | 26 | 63,258 | 10,637.6 | 31/50 | 0.562 | 27.96 |
| E4 | 2,569.57 | 36.42 | 6,956.41 | 30,949.09 | 10 | 45,470 | 10,863.6 | 43/50 | 0.568 | 28.02 |
| E5 | 2,569.57 | 36.42 | 6,956.41 | 30,949.09 | 10 | 45,470 | 10,863.6 | 43/50 | 0.464 | 23.14 |

## So sánh theo cặp

Số lượt E5 có ít / bằng / nhiều đơn trễ hơn từng cấu hình, trên cùng champion:

| So sánh | Đơn trễ ít/bằng/nhiều | Giây trễ thấp/bằng/cao | J thấp/bằng/cao | Mean ΔJ (E5 − đối chiếu) |
|---|---:|---:|---:|---:|
| E5 vs E0 | 20/30/0 | 18/30/2 | 24/24/2 | -1,542.04 |
| E5 vs E1 | 12/38/0 | 12/38/0 | 22/28/0 | -1,631.68 |
| E5 vs E2 | 0/50/0 | 1/49/0 | 15/34/1 | -156.23 |
| E5 vs E3 | 15/35/0 | 13/35/2 | 13/35/2 | -987.32 |
| E5 vs E4 | 0/50/0 | 0/50/0 | 0/50/0 | +0.00 |

## E5 so với E4

Tiêu chí phụ đã phân định thêm phương án tại 379 nhóm xe ở S và 28 tập finalist ở R; tại R, nó loại 61 phương án có cùng số đơn trễ nhưng tổng giây trễ cao hơn. Dù vậy, kết quả cuối cùng trùng E4: 50/50 chuỗi quyết định, 50/50 bộ J/đơn trễ/giây trễ/quãng đường và 50/50 vector trễ theo từng order giống hệt.

So với E0, E5 có 0 trường hợp order-level trễ mới. So với E4 có 0 order chuyển từ đúng hạn sang trễ và 0 chuyển từ trễ sang đúng hạn.

### I10 Adaptive seed 46

| J | Đơn trễ | Tổng giây trễ | Km | Runtime (s) | ΔJ so với E0 | Đơn còn trễ |
|---:|---:|---:|---:|---:|---:|---|
| 30,949.09 | 1 | 11,112 | 412.1 | 0.405 | +21,600.00 | 2253360096 (11,112 s) |

## Audit và giới hạn

Audit đạt 50/50 rollout. Tất cả dùng simulator seed 0 và khớp hash cây, tập đơn, vị trí xuất phát với artifact gốc. J được tính lại từ score distance và delay; số đơn trễ cùng tổng giây trễ được tính từ log giao hàng.

Native/Python parity khớp trên 9,045 phương án S thuộc 900 nhóm chèn; Python cũng tính lại điểm GP. Phần đối chiếu mất 0.87 giây. Python dựng lại tuyến qua API `snap.metrics`, nhưng lớp mô phỏng của evaluator vẫn gọi `fast_forecast` native. Đây là kiểm tra parity của cách dựng phương án và tiêu chí chọn, không phải đối chiếu với simulator thuần Python độc lập.

Runtime E0–E4 lấy từ các lượt ghi trước. E5 có overhead parity và chạy 6 worker; vì vậy đây là so sánh runtime quan sát được, không phải benchmark trong điều kiện đồng nhất. Đây là phân tích hậu nghiệm trên Test25; không dùng Test25 để chọn hoặc thay champion chính thức.

## Tệp kết quả

- `rollouts.csv`: 50 kết quả E5, gồm hash champion/input, J, trễ, quãng đường, runtime và bộ đếm parity.
- `comparison.csv`, `paired_comparison.csv`: thống kê E0–E5 và so sánh theo cặp.
- `order_changes.csv`, `new_late_orders.csv`: kết quả từng original order và danh sách order trễ mới.
- `decision_trace.jsonl`: 50 trace quyết định, finalist, dự báo và khóa ưu tiên.
- `protocol.json`: nguồn dữ liệu, hash đầu vào/mã, cấu hình và audit.
- `selection.py`, `replay.py`, `study.py`, `audit_results.py`, `native/`: mã thí nghiệm và audit.

Để chạy lại trên Windows, đặt `GP_DPDP_RESEARCH_ROOT` và `GP_DPDP_TRAINING_ROOT`, build module riêng trong `native` bằng MSVC 14.44 và Python 3.13 x64, rồi chạy `study.py`. Không cần chạy GP training.
