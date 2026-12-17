> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Nghiệm thu nhiệm vụ nghiên cứu ngày 03/12

| Nhiệm vụ | Hiện trạng | Bằng chứng đã có | Thiếu | Việc tiếp | Ưu tiên |
|---|---|---|---|---|---|
| Lược đồ tổng quát | VERIFIED cho campaign | NEW runtime, manifest, code pipeline 02 | Đồ thị toàn bộ workflow legacy/prototype không cùng protocol | Dùng sơ đồ 02 cho Instance 9, giữ phạm vi | P2 |
| Biểu diễn một lời giải và terminal | VERIFIED | AST, năm feature, T1 | Không có full feature của candidate rejected | Giữ census verdict, bổ sung telemetry nếu cần | P2 |
| Routing và sequencing | VERIFIED | InsertionPolicy/candidates/route hash | Chưa có policy học hai luật độc lập | Nêu như giả thuyết riêng nếu nghiên cứu | P2 |
| Đánh giá một lời giải | VERIFIED trong các rollout lưu | Score/replay receipt, T1 features và decision | Exhaustive Train55 candidate trace và equivalence hành vi trên tie thiếu | Khoá pilot trace Train nếu cần | P1 |
| Toán tử di chuyển | VERIFIED phạm vi | GP insertion, Java VNS neighborhoods, A1 mutation | Không có full Java per-move trace cho các GP run | Đo Java riêng nếu cần đối chứng | P2 |
| Mức độ lai ghép | VERIFIED theo replay; tối ưu BLOCKED | E2.3, 54 transitions, size/duplicates/mean | Không có đối chứng crossover rate | Pre-register mức rate, nhiều seed | P1 |
| Đặc trưng và đơn vị | VERIFIED theo source và R001 | Năm dòng CSV, 292 feasible, Spearman | Rejected thiếu feature; waiting hằng 0 trong R001, không đại diện | Panel dock contention và nhiều instance | P1 |
| Thích nghi theo thang | VERIFIED toán học/chấm lại; thực nghiệm NOT_RUN | Cây thật, top-1 đổi trên snapshot T1 | Chưa có rollout/training đối chứng thay thang | Test frozen policy rồi matched retraining | P1 |

## Điều chưa xác minh và lý do

## Bằng chứng quan trọng và ranh giới kết luận