# E5 – Deadline-aware Selection with Tardiness Tie-break

Thí nghiệm replay hậu nghiệm trên đúng 50 champion F4 r04 và Adaptive đã khóa tại commit `a4262f0`. Không huấn luyện lại GP. Mỗi lượt giữ nguyên cây S/R, Train75/Test25, simulator seed 0, tập đơn và vị trí xuất phát như E0–E4.

## Quy tắc E5

Tại mỗi lựa chọn S theo xe và tập finalist R, ưu tiên theo khóa `(số đơn trễ phát sinh, tổng giây trễ dự báo sau chèn)`. Khi cả hai bằng nhau, dùng điểm GP và tie-break hiện hành. Đơn trễ phát sinh là đơn chuyển từ dự báo đúng hạn sang trễ, cộng đơn mới nếu dự báo trễ; mỗi original order được tính một lần. Hàm J giữ nguyên: `J = km/5 + delay_seconds × 10000/3600`.

S dùng module C++ riêng cho thí nghiệm. Python dựng lại mỗi phương án S từ trạng thái và tính lại khóa ưu tiên cùng điểm GP. R giữ nguyên ranker và tie-break giữa các finalist còn đồng khóa. Không sửa mã GP chính.

## Kết quả trên 50 champion

Giây trễ và km là tổng qua 50 rollout; Std là độ lệch chuẩn mẫu; runtime là median mỗi lượt.

| Cấu hình | Mean J | Median J | Std J | Worst J | Đơn trễ | Tổng giây trễ | Km | Zero-delay | Runtime median (s) | Runtime total (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{{SUMMARY_TABLE}}

## So sánh theo cặp

Số lượt E5 có ít / bằng / nhiều đơn trễ hơn từng cấu hình, trên cùng champion:

| So sánh | Đơn trễ ít/bằng/nhiều | Giây trễ thấp/bằng/cao | J thấp/bằng/cao | Mean ΔJ (E5 − đối chiếu) |
|---|---:|---:|---:|---:|
{{PAIRED_TABLE}}

## E5 so với E4

Tiêu chí phụ đã phân định thêm phương án tại {{S_DECISIVE}} nhóm xe ở S và {{R_DECISIVE}} tập finalist ở R; tại R, nó loại {{R_REJECTED}} phương án có cùng số đơn trễ nhưng tổng giây trễ cao hơn. Dù vậy, kết quả cuối cùng trùng E4: {{DECISION_MATCH}}/50 chuỗi quyết định, {{METRIC_MATCH}}/50 bộ J/đơn trễ/giây trễ/quãng đường và {{ORDER_MATCH}}/50 vector trễ theo từng order giống hệt.

So với E0, E5 có {{NEW_LATE_E0}} trường hợp order-level trễ mới. So với E4 có {{NEW_LATE_E4}} order chuyển từ đúng hạn sang trễ và {{RESOLVED_E4}} chuyển từ trễ sang đúng hạn.

### I10 Adaptive seed 46

| J | Đơn trễ | Tổng giây trễ | Km | Runtime (s) | ΔJ so với E0 | Đơn còn trễ |
|---:|---:|---:|---:|---:|---:|---|
{{SPECIAL_CASE}}

## Audit và giới hạn

Audit đạt {{AUDIT_PASS}}/{{ROLLOUT_COUNT}} rollout. Tất cả dùng simulator seed 0 và khớp hash cây, tập đơn, vị trí xuất phát với artifact gốc. J được tính lại từ score distance và delay; số đơn trễ cùng tổng giây trễ được tính từ log giao hàng.

Native/Python parity khớp trên {{NATIVE_CANDIDATES}} phương án S thuộc {{NATIVE_GROUPS}} nhóm chèn; Python cũng tính lại điểm GP. Phần đối chiếu mất {{PARITY_SECONDS}} giây. Python dựng lại tuyến qua API `snap.metrics`, nhưng lớp mô phỏng của evaluator vẫn gọi `fast_forecast` native. Đây là kiểm tra parity của cách dựng phương án và tiêu chí chọn, không phải đối chiếu với simulator thuần Python độc lập.

Runtime E0–E4 lấy từ các lượt ghi trước. E5 có overhead parity và chạy 6 worker; vì vậy đây là so sánh runtime quan sát được, không phải benchmark trong điều kiện đồng nhất. Đây là phân tích hậu nghiệm trên Test25; không dùng Test25 để chọn hoặc thay champion chính thức.

## Tệp kết quả

- `rollouts.csv`: 50 kết quả E5, gồm hash champion/input, J, trễ, quãng đường, runtime và bộ đếm parity.
- `comparison.csv`, `paired_comparison.csv`: thống kê E0–E5 và so sánh theo cặp.
- `order_changes.csv`, `new_late_orders.csv`: kết quả từng original order và danh sách order trễ mới.
- `decision_trace.jsonl`: 50 trace quyết định, finalist, dự báo và khóa ưu tiên.
- `protocol.json`: nguồn dữ liệu, hash đầu vào/mã, cấu hình và audit.
- `selection.py`, `replay.py`, `study.py`, `audit_results.py`, `native/`: mã thí nghiệm và audit.

Để chạy lại trên Windows, đặt `GP_DPDP_RESEARCH_ROOT` và `GP_DPDP_TRAINING_ROOT`, build module riêng trong `native` bằng MSVC 14.44 và Python 3.13 x64, rồi chạy `study.py`. Không cần chạy GP training.
