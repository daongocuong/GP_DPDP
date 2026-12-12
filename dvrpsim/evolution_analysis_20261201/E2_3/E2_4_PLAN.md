> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# E2.4 đề xuất · Validation ghép cặp

## Panel đề xuất cần xác nhận trước khi chấm

| Ưu tiên | Cây theo run và member | Câu hỏi |
|---|---|---|
| 1 | A1 G7/M74 và G8/M5 | So cặp cha/con chỉ khác một terminal. Kiểm thay đổi J, distance và tardiness trên cùng holdout. |
| 3 | Cha và donor trực tiếp của từng selected tree có crossover | Đo endpoint so với hai cha, dùng DAG đến đúng ID nguồn. So theo hash đã xác minh và lưu các alias G/M để truy vết. |

Nguồn panel là [phả hệ đã kiểm](SELECTED_TREE_LINEAGE.md), [cặp A1](A1_G8_M5_MUTATION_ANALYSIS.md) và [các điểm lệch](FIRST_DIVERGENCE_ANALYSIS.md). Chọn và đóng băng panel theo AST/hash trước khi đọc điểm Validation.

## Thiết kế dữ liệu và đánh giá

1. Xác định partition hoặc tập instance/window thực sự nằm ngoài Train của mọi ứng viên trong cặp. Validation20 lịch sử của Train55 đã thuộc Train75, nên chỉ có thể xem xét cho một câu hỏi trong cùng Train55 sau kiểm provenance. Test25 đã được quan sát trong các bước trước và được giữ làm kết quả lịch sử.
2. Nếu mục tiêu là khả năng tổng quát hóa, dùng tập holdout chung độc lập với quá trình chọn mô hình và các lần xem Test trước. Chốt evaluator, dữ liệu, seeds, timeout, scoring và quy tắc invalid trước khi chạy. Đối chiếu AST/hash trước đánh giá. Report theo cặp trên J, distance và tardiness, kèm các lỗi audit nếu có.
3. Giữ các cây tạo từ event crossover + mutation trong cùng nhóm khi đánh giá endpoint. Nếu cần tách đóng góp qua trung gian, khai báo một panel AST trung gian riêng, ghi hash và nguồn từ replay. Các AST trung gian chưa có điểm trong E2.3.
4. Báo kết quả theo từng instance/window và nhiều GP seed khi có dữ liệu phù hợp. Member, sibling và các run cùng G0 có phụ thuộc. Mức cải thiện Train và chênh lệch Test cũ là thông tin mô tả hiện có.

Validation, simulator và rollout của E2.4 chưa được thực hiện.
