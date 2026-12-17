> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# GP–DPDP E2.3 · Deterministic replay và phả hệ

Ngày 01/12/2026 (Asia/Bangkok) · Instance 9 · GP seed 42 · sáu run A1–C2.

**Replay VERIFIED.** Dùng G0 đã lưu làm điều kiện đầu và truyền cây con vừa sinh cùng RNG cuối sang transition kế tiếp. Mỗi thế hệ dùng giá trị Decimal Train J đã lưu theo đúng member. 5.400/5.400 hash và canonical AST khớp, 5.400/5.400 log event lịch sử khớp và 54/54 full RNG state cuối khớp. Toàn bộ 54 event-log digest theo transition cũng khớp trong lượt replay lặp, gồm ranked order, exact member IDs, từng attempt và RNG call. [Verification](REPLAY_VERIFICATION.json) · [Từng transition](REPLAY_TRANSITIONS.csv) · [Mismatch lịch sử](REPLAY_MISMATCHES.csv).

## Kết luận

| # | Câu hỏi | Trạng thái | Bằng chứng |
|---:|---|---|---|
| 1 | Replay toàn bộ tiến hóa? | **VERIFIED** | 54 transition G0→G9 từ G0 đã lưu. Hai lượt cho cùng hash, AST, event và state. |
| 3 | Train size thay đổi selection và operators? | **VERIFIED** | Elite M26→M8. G1/M1 dùng cùng sampled indices, đổi winner rồi lệch RNG ở donor choice do số path khác. |
| 4 | Depth cap tác động ở operator nào? | **VERIFIED** | Hai điểm đầu G1/M5 và M37 có crossover giống nhau. Mutation Grow nhận depth 1/2, cho cây con khác. |
| 6 | Mutation sinh A1 G8/M5? | **VERIFIED** | G7/M74, path 0.0.1, đổi min_residual_capacity thành delta_tardiness_seconds trong lần thử đầu. |
| 7 | Subtree được duy trì? | **VERIFIED** | Truy theo path nguyên vẹn đến G0 hoặc Grow, gồm nhánh 3 nodes của A1 qua 8 transition và nhánh 7 nodes của A2 qua 9. |
| 8 | Tăng độ phức tạp không cần thiết? | **PARTIAL** | Có kích thước tăng và tỷ lệ thắng Train thấp ở event đơn. Tính trung tính về quyết định chưa được kiểm. |
| 9 | Cây cần Validation? | **HYPOTHESIS** | Panel đề xuất gồm selected genotype, cặp cha/con A1 và các con đầu khác theo cap. Xem E2.4. |
| 10 | Khả năng tổng quát hóa? | **BLOCKED** | Thiếu Validation ghép cặp độc lập, đa seed và nhiều instance. Train và Test đã lưu chưa xác minh lợi ích ngoài Train của từng event. |

Các mốc kèm RNG, attempt, parent và AST trong [phân tích phân kỳ](FIRST_DIVERGENCE_ANALYSIS.md). [DAG và subtree](SELECTED_TREE_LINEAGE.md) · [Mutation A1](A1_G8_M5_MUTATION_ANALYSIS.md) · [Kế hoạch Validation](E2_4_PLAN.md).

## Phương pháp và kiểm soát provenance

Nguồn GP, helper, trainer và evaluator map được đối chiếu SHA với protocol từng run. Harness biên dịch các khai báo thuần của snapshot đã ghim. RNG chạy thuật toán CPython 3.14.4, giữ nguyên bản ghi member trong stable sort và thu các bit draws của choice. Instrumentation chèn hook quan sát vào selection và event, và ghi validate của genetic operator. Mỗi transition đối chiếu thêm với hàm breed thuần trong snapshot, chạy cùng input/RNG. AST con chỉ được đọc để đối chiếu sau khi hàm sinh con đã trả về. Guard từ chối import module dự án và chặn gọi evaluator, simulator, process hoặc network trong tiến trình replay. [Mã harness](replay_scripts/engine.py) · [Phiên bản nguồn](../SOURCE_CODE_MAP.md).

## Hiệu quả operator trên Train

| Operator | Calls/events | Thay đổi hash | Cùng hash | Retry | Reject depth / nodes | Fallback | Thắng P1 | Thắng cả hai |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| crossover | 4301 | 4060 | 241 | 328 | 327 / 1 | 0 | 503/2947 (17,07%) | 261/2947 (8,86%) |
| mutation | 1666 | 1612 | 54 | 0 | 0 / 0 | 0 | 32/312 (10,26%) | — |
| combined | 1354 | 1349 | 5 | 0 | 0 / 0 | 0 | 221/1354 (16,32%) | 108/1354 (7,98%) |
| elite | 54 | 0 | 54 | 0 | 0 / 0 | 0 | 0/54 (0,00%) | — |
| reproduction | 733 | 0 | 733 | 0 | 0 / 0 | 0 | 0/733 (0,00%) | — |

Các dòng crossover/mutation đếm lời gọi kể cả khi hai operator cùng xuất hiện. Tỷ lệ fitness của mỗi operator chỉ dùng event gọi riêng operator đó. Dòng combined báo cáo endpoint chung. Có thể nhận candidate hợp lệ mà hash vẫn giữ nguyên. Retry đếm các lần thử sau lần đầu; reject depth/nodes theo điều kiện thực sự làm validator dừng. Bảng CSV tách riêng số candidate đầy đủ vượt mỗi cap. Mean delta nodes/depth lấy output trừ input ngay tại operator. Intermediate AST không được gán J. Các mức giảm J quan sát được gắn với member trên cùng split. [Operator theo run/generation](OPERATOR_EFFECTIVENESS.csv) · [Attempt và RNG calls](OPERATOR_ATTEMPTS.jsonl.gz).

Crossover có 328 retry, gồm 327 rejection do depth và một do nodes. Mutation không có retry trong sáu run này. Trong nhóm endpoint tăng số nút, số con có J bằng hoặc xấu hơn parent1 là crossover 656/837, mutation 113/126, combined 481/597. Một số tổ tiên có J xấu vẫn dẫn tới cây tốt qua các thế hệ sau. Những dữ kiện đó mô tả kích thước và fitness tại thời điểm quan sát. Để kết luận neutral code cần đối chiếu hành vi quyết định hoặc kiểm biến thể rút gọn trên dữ liệu độc lập.

## Tệp tái lập

- [Hướng dẫn và scripts](replay_scripts/README.md) · [Lineage CSV](RECONSTRUCTED_LINEAGE.csv).
- [AST content-addressed](trees/AST.sqlite) · [Focal evidence](trees/FOCAL_REPLAY_CASES.json) · [Subtree paths](trees/SELECTED_SUBTREE_PROVENANCE.json).
- [Phả hệ SVG/PNG theo run](SELECTED_TREE_LINEAGE.md) · [AST theo operator tại điểm lệch](FIRST_DIVERGENCE_ANALYSIS.md).

E2.3 kết thúc sau replay thuần tiến hóa và phân tích dữ liệu đã lưu. Training, simulator, rollout và Validation mới chưa được chạy.
