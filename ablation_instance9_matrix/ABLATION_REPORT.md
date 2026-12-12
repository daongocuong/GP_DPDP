> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Instance 9 — ma trận ablation Train size/depth/nodes

Ngày 2026-11-30 (Asia/Bangkok). **Trạng thái: BLOCKED_PREREQUISITES; chưa chạy A1–C2.** Đã đọc E0_REPORT, E0_FIRST_DIVERGENCE, E0_ROLLOUT_COMPARISON, E1_REPORT, E1_SELECTION_RESULTS, E1_EXECUTION_PLAN, EVOLUTION_ANALYSIS, SELECTED_TREE_ANALYSIS và POPULATION_DIVERGENCE tại `D:/LA/ablation_instance9_e1`. Không khởi động trainer/rollout, không sửa source hoặc run lịch sử. Các CSV ở thư mục này là khung kết quả chưa chạy, không phải kết quả thí nghiệm.

## Các điều kiện đang chặn

1. Windows CIM không thấy Python/trainer phù hợp và WSL không có distribution chạy, nhưng chưa xác minh được trạng thái trainer16 worker người dùng đã xác định. Tiếp tục bảo vệ r05 theo quy tắc an toàn trước đó. Đây không phải bằng chứng máy đã sẵn sàng chạy sáu thí nghiệm.
2. E0 vẫn INCONCLUSIVE: chưa có pilot/full differential execution. Không có divergence tuyến/J thực nghiệm đã được ghi nhận để tuyên bố BEHAVIOR_DIFFERENCE; cây r05 depth7 không được native OLD nhận là khác miền cấu trúc đã biết. Các nghi ngờ prefix pruning/ValidationBatch/storage/parallel chưa được giải quyết bằng bộ test yêu cầu. Không dùng vài J trùng trong benchmark cũ để cho phép reuse Training.
3. Runner r05 hiện ghim Train75/depth8/None. Bản khôi phục `source_versions/NEW/gp_dpdp_100_pop100_train75_runner.py:39,430-465,649-676` hardcode LIMITS, config và verify. Nó sẽ từ chối các cấu hình còn lại; không có CLI nhận các JSON ma trận này. Cần driver mới trong môi trường cô lập, truyền limits nhất quán tới validate/load/save/breed/rollout/fingerprint và giữ nguyên primitive/features/operators. Chưa triển khai driver thực thi khi các gate chưa đạt; không sửa source đang dùng để lách verify.
4. Checkpoint/resume của driver mới chưa được kiểm thử; runtime/dependency fingerprint và retention chưa được khóa. Không coi các hàm resume cũ đủ chứng minh an toàn cho sáu cấu hình mới.

## Ma trận đã chuẩn bị và kiểm tra nhẹ

| Run | Train | Max depth | Max nodes | Thứ tự |
|---|---:|---:|---|---:|
| A1 |55|5|63|1|
| A2 |75|5|63|2|
| C1 |55|8|None|3|
| C2 |75|8|None|4|

`ABLATION_CONFIGS/*.json` là **draft**, `ready_to_execute=false`, `driver=null`; chưa đóng băng protocol. Source candidate chung là NEW r05 theo từng SHA, vì native OLD không hỗ trợ depth8. Không trộn OLD ở A và NEW ở C. E0/differential gates phải hoàn tất trước chọn evaluator chính thức; nếu đổi candidate source thì phải tạo fingerprint mới cho cả sáu run.

`prepare_ablation.py` đã thực hiện **51 kiểm tra chỉ đọc**, kết quả ở PREFLIGHT_CHECKS.json. Xác minh byte dataset/xe/network; Train75 bằng đúng toàn bộ CSV rows Train55+Validation20 theo `(creation_time,order_id)`; cùng Test25; hai G0 manifest có cùng100 canonical hash đúng vị trí, cùng post-G0 RNG state, Full/Grow50/50, target và observed depth2–4. G0_REFERENCE.json lưu canonical AST, ordered hash và RNG state tham chiếu; không sinh lại population. Kiểm tra source candidate so snapshot từng file với SOURCE_VERSION_MANIFEST.csv, không dựa một revision Git chung.

Metadata hai run xác nhận pop100, G0–G9,9 breeding transitions, elitism1,tournament3,crossover0.8,mutation0.3, GP seed42, simulator seed0, time slot600 và terminal/primitive list giống nhau. Source NEW `dpdp_gp.py:218,230,254` vẫn là subtree crossover/mutation và tournament/breed như audit; thay limits có thể thay retry/RNG sau G0, đó là nhân tố cần nghiên cứu. Khi driver được viết phải kiểm calls truyền config thật, không chỉ đọc JSON. Ramped method đã được kiểm bằng manifest thực tế thay vì chỉ chuỗi mô tả.

Primary selection: valid unique hash toàn G0–G9, tăng dần Decimal Train J, node count, canonical AST. Test chỉ sau final selection; không dùng Test chọn cấu hình/cây. Train75 không có Validation partition. Train55 có thể có nhánh Validation Top5 riêng sau training, không đổi primary Best Train hoặc gộp J giữa hai phương pháp.

## Tái sử dụng r06 và r05

`REUSE_ASSESSMENT.json` ghi quyết định hiện tại:

- **A1 ← r06: chưa chấp nhận.** Dataset, G0 và các tham số liệt kê khớp, nhưng tám evaluator/source file đổi hash so candidate NEW; OLD orchestration hash chưa khôi phục. Lựa chọn lịch sử là Validation Top5, khác primary Best Train. Hai cách chọn tình cờ cùng hash trong r06 cho phép mô tả kết quả đã có, không chứng minh whole-training equivalence. Có thể xem xét reuse training và selection lại riêng sau proof đầy đủ, không gán nhãn A1 đã hoàn thành ngay.
- **C2 ← r05: có khả năng đáp ứng nhưng chưa chấp nhận.** Source candidate map, Train75/Test25,G0,limits8/None,Best Train và các hyperparameter khớp lịch sử. Chưa đóng băng execution/runtime/resume policy chung của campaign; nếu worker/retry/cache/evolution semantics khác phải chứng minh tương đương trước reuse. Không chạy lại C2 chỉ để tạo số liệu mới khi có thể hoàn tất kiểm chứng reuse sau này.

Stop criteria dự kiến là đủ100 member/generation và10 evaluated generations, không early stopping. Invalid/timeout có J=null, không đưa vào parent/selection pool; không giả timeout là penalty J hợp lệ. Thay timeout/retry cần protocol mới, không chỉnh giữa run để giúp một cấu hình.

## Tài nguyên, pilot, resume và lưu trữ

Snapshot lúc10:07 +07: CPU23%, RAM trống2.11 GiB/15.63 GiB, D trống81.14 GiB/251.61 GiB; xem RESOURCE_STATISTICS.csv. Đây không phải peak hay runtime của ablation. Không suy ra máy idle từ snapshot CPU. Với RAM hiện tại và trainer chưa rõ, chưa khởi pilot.

Tham chiếu lịch sử ở HISTORICAL_RESOURCE_REFERENCES.json: r06 elapsed11096.43s,758 new Train rollouts,815 unique; r05 elapsed1874.90s,775 new Train rollouts,775 unique, tổng rollout wall23202.98s qua16 worker. Không dùng thời gian parallel1874.90s làm dự đoán serial. Nếu chỉ minh họa chi phí theo mean rollout lịch sử, 1000×(23202.98/775)≈29939s (~8.32h) serial cho workload tương tự r05; đây không phải dự báo A/B/C vì tree complexity/cache/tải khác. r06 nhập cache và còn Validation/Test nên elapsed không phải paired budget.

Storage audit trước đo r05 khoảng5.71GB logical, chiếm chủ yếu rollout; sáu run tương tự ~34.25GB chỉ là phép nhân tham chiếu, không phải upper bound của depth8/511 node hoặc disk peak. Không quét/copy rollout cũ để đo lại. Cần pilot thật trước mỗi run đo bytes/rollout, disk peak/free, RAM peak và thời gian theo tree-size; đặt reserve trước khi khóa protocol. Không có số liệu pilot mới.

Sau khi các gate đạt, chạy **một trainer một lúc**, pilot1 worker trong namespace mới; pilot thuộc cấu hình chính và không được giảm Population/Generations. Nếu tái sử dụng pilot phải khóa cùng source/data/G0/protocol và checkpoint, không đánh giá lại hợp lệ chỉ để tăng worker. Chỉ chọn worker count sau đo pilot; dùng cùng execution policy giữa các cấu hình hoặc ghi confound rõ. Không mặc định16 worker.

Resume gate cần fixture crash tại trước/sau commit generation/member và cache publish; kiểm atomic writes, source/config/data/G0/RNG/checksum, unique lock, in-flight ownership, không double commit cùng hash và không tiêu thụ RNG thêm. Phải so chuỗi offspring/hash/J với uninterrupted trên fixture trước Training thật. Không thực hiện crash test lên trainer người dùng.

Retention gate: giữ đầy đủ pilot và cây cuối cùng; source/tree/data/fingerprint/RNG/lineage và score/feasibility receipts luôn giữ. Gzip sau independent audit chỉ khi round-trip/idempotency/crash/replay test đạt; không tự dùng compaction mất replay. Không cần full trace cho mọi cây nếu retention được kiểm chứng, nhưng hiện chưa có gate pass cho campaign. Không xóa artifact lịch sử.

## Phân tích khi có kết quả

Mỗi run dự kiến1000 member requests; sáu run6000 nếu đều chạy mới, cộng tối đa6 primary Test. Unique trees, rollout thật/cache hit/runtime/invalid/timeout có thể rất khác dù pop/generations bằng nhau. Không gọi compute budget hoàn toàn bằng nhau. Wall-clock-budget study, nếu cần, là thiết kế riêng; không cắt dở G9 để giả thành cùng experimental protocol.

**Chưa có yếu tố ảnh hưởng lớn nhất hoặc tương tác nào được xác định từ ma trận này.** Hai run lịch sử khác nhiều nhân tố; evolution cho thấy own-Train fitness cải thiện, không quy được chênh Test cho Train size/depth/nodes. CSV chưa có J/runtime ablation vì chưa run hoặc chấp nhận reuse. Các bước cần giải quyết trước chạy: xác minh trainer idle, hoàn tất evaluator gates, đóng băng driver/protocol và proof resume/retention, rồi pilot tài nguyên. Không tự khởi chạy khi trainer kết thúc.
