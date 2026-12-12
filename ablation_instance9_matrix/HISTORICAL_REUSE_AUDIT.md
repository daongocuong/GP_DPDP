> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Historical reuse audit

**C2/r05 có thể reuse cho kết quả khoa học của cấu hình đã quan sát**, kèm provenance và giới hạn execution dưới đây. A1/r06 không được reuse toàn bộ trong matrix NEW. Nguồn kiểm chứng: `offline_driver_checks.py`, `DRIVER_CHECK_RESULTS.json`, historical config/protocol/g*.json/selection/checkpoint và775 known-hash rollout summaries. Chỉ đọc metadata/AST; không rollout lại.

## C2 ← r05

- Train75/Test25/fleet/network vàfull evaluation fingerprints Train/Test khớp run C2 được prepare trên evaluator NEW exact map.
- Cùng100 G0 đúng thứ tự, initial Full/Grow50/50,target2–4 vàpost-G0 RNG; cùng pop100,G0–G9,9 breeding transitions,seed42,elitism1,tournament3,crossover0.8,mutation0.3,limits8/None.
- Replay offline từ stored fitness bằng chính breed/traced breed gốc tạo đúng **900 offspring hash**, đúng thứ tự qua9transition vàRNG cuối checkpoint. Đây là kiểm chứng observed trajectory, không tuyên bố mọi lịch parallel tương đương.
- Đọc1000 member records: tất cảCOMPLETED/valid. Kiểm **775 unique Train summaries**, source map,orders/vehicles hash,J khớp member,feasibilityPASS vàindependent score flag.
- Recompute Best Train uniqueG0–G9 bằngDecimal/nodes/canonical khớp selected hash. Test summary tương ứng khớp source/data/vehicle,feasibility,independent score vàcheckpoint Test J.

Vì vậy không cần huấn luyện lại C2 chỉ để có cùng scientific endpoint. Giữ result trỏ về r05 với receipt/check results; **không resume r05 bằng adapter** vàkhông copy checkpoints vào C2 để giả là run mới. Thư mục runs/C2 hiện chỉ là prepared G0, không mang kết quả Training mới.

Historical execution dùng16 process workers/job PID monitoring/retry policy; driver mới khóa1 worker vàfull retention. Timing/cache/rollout-count phải báo theo đúng nguồn, không gọi C2 là serial benchmark hoặc compute budget bằng các run khác. Nếu nghiên cứu yêu cầu cùngexecution/worker hoặcpaired runtime, C2 cần chạy mới riêng; đó không phải do evaluator equivalence blocker. Full manifest-byte equality khác do namespace/driver/initialization label/storage; đánh giá reuse theo evaluator fingerprint vàobserved evolutionary trajectory, không tái dùng một protocol hash sai danh tính.

## A1 ← r06

Tóm tắt: **5 cấu hình cần Training mới; C2 có thể reuse endpoint/trajectory r05 với nhãn historical execution**. Nếu cần sáu run đồng nhất worker/runtime/retention, chạy cả6 trong campaign mới vàbáo riêng nghiên cứu equal-execution. Không sửa r06/r05, không đánh giá lại Test để quyết định reuse có lợi hay không.
