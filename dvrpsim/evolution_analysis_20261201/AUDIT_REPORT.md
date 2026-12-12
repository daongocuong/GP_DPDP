> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# GP–DPDP E2.1 — Audit tiến hóa và phả hệ

Ngày 01/12/2026 (Asia/Bangkok) · Instance 9 · GP seed 42 · simulator seed 0

## Kết luận

| Câu hỏi | Trạng thái | Kết quả và bằng chứng |
|---|---|---|
| 1. Có thể phân tích toàn bộ G0–G9? | **PASS** | Có đủ 60 generation và 6.000 vị trí `(run, generation, member)` với AST, hash, biểu thức, depth, nodes, Train J, distance và tardiness. Có 5.400 sự kiện sinh con. Phạm vi này hỗ trợ phân tích quần thể, fitness, diversity và các lần gọi operator. Chi tiết theo generation trong [EVOLUTION_DATA_AVAILABILITY.csv](EVOLUTION_DATA_AVAILABILITY.csv). |
| 2. Truy vết ID cha mẹ của từng cây? | **PARTIAL** | Hash cha có cho 5.400/5.400 con G1–G9. Xác định được tất cả ID cha áp dụng cho 4.230/5.400 con từ hash duy nhất hoặc quy tắc elite. 1.170 con còn ít nhất một ID mơ hồ do trùng genotype. G0 chưa có cha mẹ. Xem `official_training/breeding_g*_to_g*.json` và [kế hoạch khôi phục](LINEAGE_RECOVERY_PLAN.md). |
| 3. Xác định chính xác crossover/mutation? | **PARTIAL** | Cờ gọi, xác suất và draw được ghi cho mọi event variation. Path donor/recipient, các lần thử bị loại, kết quả trước mutation và fallback cần replay được kiểm chứng. [SOURCE_CODE_MAP.md](SOURCE_CODE_MAP.md). |
| 4. Có thể tái hiện phả hệ mà không train lại? | **PARTIAL** | Khả thi về mặt source/data với replay thuần tiến hóa trên fitness đã lưu. Đã kiểm đủ AST, thứ tự member và chuỗi RNG đầu/cuối của 54 transition. Tính tương đương ở mức từng lần lấy mẫu và subtree còn chờ replay. [LINEAGE_RECOVERY_PLAN.md](LINEAGE_RECOVERY_PLAN.md). |
| 5. Biết dữ liệu nào đã mất sau tối ưu lưu trữ? | **PASS** | 33.131 đường dẫn trên sổ xóa của sáu run hiện đều vắng mặt. Trong đó 4.733 trace benchmark Train chính đã bị xóa. Ranh giới giữa dữ liệu đã xóa và trường vốn thiếu được nêu bên dưới. [Sổ xóa thực tế](../storage_cleanup_20261130/DELETED_FILES.csv). |
| 6. Có cặp so sánh khoa học? | **PASS** | So sánh ghép cặp trong Instance 9/seed 42 cho Train size, depth và node cap. C2 là reuse lịch sử nên cần ghi riêng trong diễn giải. Các phép đối chiếu và giới hạn nêu dưới đây. [G0_COMPARISON.csv](G0_COMPARISON.csv). |

## Kiểm kê và phạm vi

Đối chiếu provenance của [kết quả chiến dịch parallel](../../ablation_instance9_matrix_parallel/ABLATION_RESULTS.csv) với `ABLATION_CONFIGS/{run}.json`, `experiment_config.json`, `temporal_split_manifest.json`, `protocol.json`, checkpoint phase, kết quả Train và Test attempt tại từng run. A1–C1 là năm run mới trong `D:/LA/ablation_instance9_matrix_parallel/runs/w16`. C2 là run đã hoàn thành `D:/LA/dvrpsim/gp_runs/dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05`. Cả sáu có checkpoint `COMPLETE`, `training_result.status=COMPLETED` và một Test attempt hoàn tất, khóa theo hash của quyết định chọn cây và summary. Các hash protocol, config, dữ liệu đầu vào và source ở [RUN_INVENTORY.csv](RUN_INVENTORY.csv).

Các thư mục [ma trận serial](../../ablation_instance9_matrix/ABLATION_RESULTS.csv) là bản chuẩn bị hoặc pilot. Checkpoint serial A1 ở G0 cursor 10, các checkpoint serial còn lại và các namespace w1/w2/w4/w8 hoặc benchmark kiểm được vẫn ở pha TRAIN. Hai thư mục chuẩn bị thất bại của serial A1 không có kết quả hoàn thành. r06 là đối chứng lịch sử dùng OLD và Validation Top5. A1/w16 là run riêng dùng NEW và Best Train, dù cùng selected hash và Test J với r06. E1 chỉ đánh giá Validation trên top 50 cây của r06 theo provenance OLD. [Báo cáo serial](../../ablation_instance9_matrix/ABLATION_REPORT.md) · [Báo cáo parallel](../../ablation_instance9_matrix_parallel/ABLATION_REPORT.md) · [Kết quả E1](../../ablation_instance9_e1/E1_REPORT.md).

| Run | Train / Valid / Test (orders) | Depth / nodes cap | Best Train J | Test J | Cây được chọn, lần đầu |
|---|---:|---:|---:|---:|---|
| A1 | 55 / 0 / 25 | 5 / 63 | 42.994,75 | 72,72 | G8/M5 |
| A2 | 75 / 0 / 25 | 5 / 63 | 347.821,17 | 7.049,96 | G9/M91 |
| C1 | 55 / 0 / 25 | 8 / không cap riêng | 51.594,56 | 4.057,90 | G6/M61 |
| C2 (r05) | 75 / 0 / 25 | 8 / không cap riêng | 340.793,57 | 14.151,76 | G7/M75 |

Toàn bộ run dùng population 100, 10 thế hệ được đánh giá, 9 transition, tournament size 3 lấy mẫu có hoàn lại, crossover 0,8, mutation 0,3 sau crossover, elite 1 và reproduction khi cả hai cờ đều false. Best Train dùng các hash hợp lệ duy nhất ở G0–G9, sắp theo Decimal Train J, nodes rồi canonical AST. Test25 đánh giá sau quyết định chọn cây. Bảng trên làm tròn J để đọc, CSV giữ giá trị gốc. [RUN_INVENTORY.csv](RUN_INVENTORY.csv) · [SOURCE_CODE_MAP.md](SOURCE_CODE_MAP.md).

Train55 là 55 đơn đầu theo thời gian, 91 items, kết thúc ở order `1420180055`. Các đơn 56–75 đứng ngoài Train và Test của ba run Train55. Train75 kéo dài tới `1857550075`, gồm 141 items. Test25 dùng cùng order ID và SHA ở cả sáu run, gồm 34 items. Các CSV partition được kiểm SHA theo manifest, đối chiếu danh sách order ID, số đơn, số items và Train/Test rời nhau. Đã đối chiếu SHA của orders gốc, xe gốc, xe từng split, factory và route. [RUN_INVENTORY.csv](RUN_INVENTORY.csv) · [A1 split](../../ablation_instance9_matrix_parallel/runs/w16/A1/temporal_split_manifest.json) · [r05 split](../gp_runs/dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05/temporal_split_manifest.json).

## Hồ sơ cá thể và phả hệ

| Run | Requests / hợp lệ | Hash Train riêng / rollout mới | Cache hit | ID cha 1 giải được / áp dụng | ID cha 2 giải được / áp dụng | Con giải được mọi ID cha / 900 | Trace Train còn theo hash / theo member |
|---|---:|---:|---:|---:|---:|---:|---:|
| A1 | 1000 / 1000 | 815 / 815 | 185 | 815 / 900 | 631 / 719 | 736 | 41 / 93 |
| A2 | 1000 / 1000 | 792 / 792 | 208 | 801 / 900 | 623 / 712 | 724 | 9 / 34 |
| C1 | 1000 / 1000 | 824 / 824 | 176 | 782 / 900 | 636 / 726 | 707 | 6 / 36 |
| C2 | 1000 / 1000 | 775 / 775 | 225 | 772 / 900 | 588 / 709 | 677 | 5 / 21 |

Mỗi G có đúng M0–M99, không có invalid, timeout hay missing member. Đã nối từng member với `TRAIN_MEMBER` trong JSONL và từng hash với cache, summary, checkpoint fitness và runner result. AST được tính lại SHA-256 canonical, nodes và depth rồi đối chiếu metadata. Distance/tardiness từ independent score trong summary khớp runner score. Tổng 6.000 receipt cấp request quy về 4.805 summary/runner result cấp hash trong từng run. Cột `duplicate_positions_in_generation` đếm vị trí lặp trong cùng G, còn `cache_hits` gồm tái sử dụng hash trong G hiện tại hoặc các G trước. `tree_path` có thể dùng lại file từ lần xuất hiện trước. ID cá thể lấy từ generation/member trong bản ghi, kể cả khi file AST mang tên của một G/M cũ. [EVOLUTION_DATA_AVAILABILITY.csv](EVOLUTION_DATA_AVAILABILITY.csv) · [ví dụ A1 G0](../../ablation_instance9_matrix_parallel/runs/w16/A1/official_training/g0.json).

Các file `gN.json` đều có `lineage: []`. Trainer dùng index `generation` để đọc mảng lineage trước khi ghi generation, trong khi `lineage_by_generation[0]` ứng với G0→G1 và chỉ có `generation` phần tử ở thời điểm ghi. Đã đối chiếu 54 file breeding với checkpoint theo index `generation_from`, hash con theo từng member, cha với tập eligible G trước, winner với mẫu tournament đã ghi, và chuỗi RNG. Elitism dùng stable sort trên thứ tự member, nên chọn vị trí sớm nhất trong nhóm khóa xếp hạng bằng nhau. Với tournament, cây trùng hash ở G trước chỉ cho biết tập ứng viên ID cho cha đã chọn. Cache hit ghi nhận tái sử dụng fitness, và sự giống nhau về AST chỉ là thông tin cấu trúc. [Trainer dòng 955](../../ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_pop100_train75_runner.py#L955) · [Breed dòng 613](../../ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_pop100_runner.py#L613) · [ví dụ A1 G0→G1](../../ablation_instance9_matrix_parallel/runs/w16/A1/official_training/breeding_g0_to_g1.json).

Archive nghiên cứu r05 có 900 lineage rows, trong đó 674 đủ ID cha theo phép join hash duy nhất. Audit này xác định thêm 3 elite bị trùng hash nhờ quy tắc stable-sort, đạt 677. Các đường dẫn cha trống của archive vẫn cần quy tắc hoặc replay tương ứng. [Archive SQLite](../storage_optimization_20261129/measurements/instance9_archive.sqlite) · [mã archive dòng 154](../storage_optimization_20261129/storage_archive.py#L154).

## Tác động của cleanup

Mọi generation, AST, fitness, GP breeding event, checkpoint/RNG, summary và runner result vẫn có. Test trace của cây đã chọn hiện diện ở cả sáu run. Cleanup ghi giữ evidence của các cây bảo vệ, Validation/Test và baseline đã có, rồi nén NTFS LZX lossless các file còn lại. Summary và receipt giữ kết luận độc lập đã ghi trước xóa. Việc tái xác minh quyết định mô phỏng chi tiết trên các rollout mất evidence bị chặn. Đếm trace trong audit dựa trên sự hiện diện JSONL/JSONL.GZ của canonical rollout. Archive attempt hoặc cùng hash từ run khác có provenance riêng. ID cha, path từng lần thử và RNG theo event vốn không được schema ghi. Validation J chưa được tạo cho sáu run này. [VERIFICATION.json](../storage_cleanup_20261130/VERIFICATION.json) · [COMPRESSED_FILES.csv](../storage_cleanup_20261130/COMPRESSED_FILES.csv) · [SOURCE_CODE_MAP.md](SOURCE_CODE_MAP.md).

## G0 và các cặp đối chiếu

15/15 cặp có 100/100 hash chung, cùng tập, multiset, thứ tự và cùng RNG sau G0. Mỗi G0 có 100 hash riêng, 50 Full và 50 Grow. Depth 2/3/4 lần lượt có 34/33/33 cây. Không ghi nhận fallback khởi tạo. Các mức depth/node cap đều bao được G0 thực tế, và phương pháp initialization giống nhau. Train55 và Train75 vẫn cho fitness G0 khác nhau, nên có thể so paired G0 theo thứ hạng hoặc thành phần điểm, giữ nguyên scale của mỗi Train split. [G0_COMPARISON.csv](G0_COMPARISON.csv) · [G0_REFERENCE.json](../../ablation_instance9_matrix_parallel/G0_REFERENCE.json).

| Yếu tố | Cặp ưu tiên | Kết quả và giới hạn |
|---|---|---|
| Train size khi không cap riêng | C1→C2 | So sánh bổ sung. Test J tăng 10.093,86, có lịch sử chạy khác giữa hai bên. |
| Phương pháp initialization | Chưa có cặp | 50 Full/50 Grow là chung cho cả sáu. Có thể mô tả Full/Grow trong G0 cùng depth. Ma trận này chưa có thay đổi phương pháp initialization ở cấp run. |

Kết quả mô tả Instance 9 với một seed và Test25 đã được quan sát nhiều lần. Mỗi member và cache hit có phụ thuộc trong cùng tiến trình, nên số vị trí cá thể không đại diện cho số lần lặp độc lập. [Báo cáo chiến dịch](../../ablation_instance9_matrix_parallel/ABLATION_REPORT.md).

Audit dùng dữ liệu và source hiện có. Đã dừng ở audit đọc, với các phép kiểm hash, đối chiếu file và số liệu. Replay tiến hóa, training, simulator và rollout nằm ngoài lần thực hiện này.
