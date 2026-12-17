> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Protocol E2.4 · Validation20

Khóa trước rollout ngày 01/12/2026 (Asia/Bangkok). Fingerprint môi trường **bd4408d35b2765e0563fe792bfd81a18761f5398a6f2e5b757767e7b7ece4b24**.

## Dữ liệu và ranh giới suy luận

## Evaluator và trạng thái ban đầu

## Panel và chi phí

Khóa 55 genotype và 57 request mới (kể cả hai repeat Stage 1) trong ngân sách tối đa 100. Stage 1/2/3/4 dự kiến 4/9/36/8 request. Stage 1 cần hai cặp primary/repeat khớp score, initial state và decision trace trước Stage 2. Stage 3 gồm toàn DAG A1 và post-crossover của event combined trong DAG. Scope Stage 4 lấy từ replay đã xác minh. Dùng một worker tuần tự và xuất kết quả chỉ vào E2_4. Dedup bằng SHA của tree và fingerprint dataset/source/runtime/scoring/seed. Kết quả E1 không được tái sử dụng do OLD khác SHA evaluator; thêm việc trùng hash cây/dữ liệu không đủ điều kiện. [Panel](VALIDATION_PANEL.csv) · [Hàng đợi khóa](EVALUATION_PLAN.csv).

Giữ full decision trace, score, audit, manifest, supervisor và evidence nguyên gốc cho mọi rollout. Chế độ compact production có source khác snapshot ghim. Stage 5 chỉ phân tích điểm thuộc panel và ghi rõ scope cho AST trung gian, không gán điểm Train giả. Không chạy Test25, training hoặc thay đổi thuật toán.
