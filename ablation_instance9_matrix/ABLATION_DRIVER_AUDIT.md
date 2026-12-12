# Ablation driver audit — 2026-11-30

**Đã có driver thực thi cho cả sáu cấu hình, khóa 1 worker. Không chạy Training hoặc simulation trong nhiệm vụ này.** `ablation_driver.py` là một adapter dùng lại module r05 ghim hash, không tạo sáu runner. Sáu thư mục `runs/A1`…`runs/C2` đã prepare/verify ở phase TRAIN, G0, next_member0, cache rỗng. CLI và protocol thực tế tồn tại, không còn `driver=null`. Các cờ trạng thái trong specification vẫn ghi execution gates pending, không phải kết quả Training.

## Nguồn và runtime

Driver import từ `D:/LA/ablation_instance9_e1/e0_isolated/NEW`; `identity()` đối chiếu toàn map21 file với config r05, tất cả source/runtime/data trong preflight E0, hash executable, version Python/packages, hash driver, helper và orchestration. Protocol mỗi run lưu identity và checksum. Runtime hiện là isolated Python3.14.4, dùng cùng SimPy/site-packages đã ghim bởi preflight. Không dùng source project đang bị sửa làm evaluator. `driver_dependencies/gp_dpdp_100_pop50_runner.py` là import phụ được copy/hash riêng; chỉ phục vụ import dependency của latest runner, nhánh historical Pop50 import không được adapter gọi. Không coi file phụ này là source historical đã được r05 ghim.

Original runner không hỗ trợ đủ matrix: `source_versions/NEW/gp_dpdp_100_pop100_train75_runner.py:39,430-465,649-676` hardcode Train75/8/None và verify tương ứng. Adapter thay các entry points `evaluation_payload`, `verify_run`, `write_final_result` ở **runtime của process riêng**; giữ nguyên vòng `run_main:863`, selection `:727`, checkpoint `:604`, cùng helper traced breeding. Không sửa byte evaluator, feature, primitive, crossover, mutation hoặc tournament. Adapter dùng source_NEW đã được quyết định sau E0, không yêu cầu equivalence tuyệt đối với OLD.

## Parameter propagation

| Điểm | Cách kiểm soát | Evidence |
|---|---|---|
| Initialization | `activate()` đặt cùng Limits vào t/exp/latest; gọi `SAVE_G0` gốc với config; sửa nhãn maximum_depth/nodes của manifest cho đúng config | Sáu G0 có100 ordered hash và post-G0 RNG khớp G0_REFERENCE |
| Crossover/mutation | `latest.verify_breed_trace` và breed gốc nhận Limits qua globals chung; không đổi toán tử hoặc RNG draws | 600 offspring fixture khớp breed gốc và RNG; boundary checks |
| Serialization | save_tree/load_tree gốc; G0 và evolved tree_record dùng Limits được activate | Offline round-trip, verify serialized max_depth/max_nodes vàshape |
| Selection | `select_best_train_tree` gốc, valid unique G0–G9; Decimal J,nodes,canonical AST | Không dùng Test/Validation để chọn; historical C2 winner kiểm lại |
| Checkpoint/resume | checkpoint gốc giữ cursor,populations,RNG,cache/trace SHA; generic verify khóa source/spec/runtime/data/G0/fingerprints trước resume | Sáu checkpoint G0 được đọc lại từ process mới,100 tree paths hợp lệ, RNG round-trip |
| Final result | Adapter bỏ các nhãn Train75/depth8 cố định của writer cũ | Train orders/gp lấy từ config, không hardcode trong report |

Hard cap thư viện NEW8 vẫn có chủ đích là trần miền hỗ trợ; sáu config chỉ dùng5/8. Initial depths2–4 cố định theo thiết kế. Generic verify/prepare không gọi các validator Train75/depth8-only cũ. G0 manifest gốc có nhãn depth8 được adapter chuẩn hóa trước protocol lock. Full tree depth8/511 nodes chỉ được nhận ở C1/C2; A/B từ chối; comb depth+1 bị từ chối ở cả sáu. Không còn node cap31/63 ngầm trên đường chạy C1/C2: gp canonical/ranker dùng hardcap8/None, các giới hạn experimental đến từ config.

## Dataset và cache

Train55/Train75/Test25 đã kiểm byte trong PREFLIGHT_CHECKS và prepare trước; Train75 chính xác toàn row Train55+Validation20 theo chronology. Mỗi run copy CSV nhỏ vào data/train,test; không có Validation partition. Common factory/route hash được verify qua config, không dùng thư mục benchmark vắng trong stage. Giữ seed0,time slot600,v3,horizon604800 vàtimeouts nguồn. Runtime config ghi đúng interpreter thực tế.

`payload()` chỉ thay trường tree_limits hardcode bằng config; các source/data/vehicle/network/seed/numeric/timeouts giữ payload gốc. Sáu Train fingerprints khác nhau. Cache run-local, khớp protocol SHA vàfull evaluation fingerprint; không import fitness lịch sử vào run mới. C2 Train/Test fingerprints khớp r05. Driver identity là khóa orchestration riêng ngoài evaluator fingerprint; thay code/runtime không được resume checkpoint cũ âm thầm.

## Workers, retry, locks, timeout và retention

Chỉ mở serial1 worker. `t.run_main(...train_workers=1)` dùng loop/chủ sở hữu cache gốc; không đi vào prefetch đa worker hoặc patch fast ProcessPool của r05. Không cung cấp --workers để vô tình chạy16. Có campaign lock `active_matrix.lock` và per-run active_run.lock; campaign stale lock phải kiểm owner trước xử lý thủ công. `resume_ablation.ps1` kiểm process Python, RAM/disk trước khởi chạy và đòi -Execute.

Timeout600/3600/3660 vàhorizon604800 giữ nguyên. Serial không tự retry monitoring-gap theo fast runner; incomplete artifact dừng để điều tra, không cho score giả. Atomic checkpoint writer gốc flush+fsync+os.replace; **không có Windows PermissionError retry loop** trong adapter hiện tại, lỗi đó làm dừng để resume có kiểm tra. Không claim đã test crash trong in-flight rollout. Loop gốc còn fingerprint/trace/cache reconciliation nhưng cần pilot/resume thực trước full Training.

Retention khóa `artifact_storage=full`: không nén hoặc compaction, không gọi branch xóa replay. Vì vậy không cần tích hợp cơ chế retention chưa kiểm chứng. Lưu đầy đủ G0/evolved AST/hash, g0…g9 member fitness, breeding lineage vàcache/rollout receipts. Đổi retention sau prepare làm configchecksum sai và bị chặn. Dung lượng full phải đo bằng pilot trước nâng budget chạy dài.

## Kiểm chứng đã chạy và giới hạn

`DRIVER_CHECK_RESULTS.json`: sáu prepare+verify, orderedG0/RNG,600 offspring fixture, serialization/limits boundaries vàfingerprints đều PASS. Fitness fixture chỉ là số giả để gọi hàm pure breed; **không có Training fitness evaluation**. C2 historical replay900 offspring và775 Train summary đã qua kiểm tra, thêm Best Train selection/Test provenance.

Hai lỗi prepare ban đầu (tuple/list của RNG và thiếu trườngcommon khi verify) đã sửa; thư mục lỗi được giữ tại runs/A1_prepare_failed_01 và_02, không xóa lịch sử hoặc chạy rollout. Chỉ các thư mục có tên A1…C2 là run hợp lệ. Không đổi driver/spec sau protocol lock nếu muốn resume: tạo campaign mới nếu cần chỉnh.

Gate đạt: source/data/G0 identity, configuration propagation, offline serialization/breed, serial CLI/checkpoint initialization, full retention, C2 observed-trajectory reuse audit. Gate chưa đạt: pilot rollout của driver mới, crash/resume sau real member commit, resource sizing vàparallel>1. Đây là các gate thực thi, không phải thiếu driver. Không chạy bất cứ gate cần Training/simulation nào trong nhiệm vụ này.


## C?p nh?t sau pilot A1

Pilot th?c t? ph?t hi?n gate FAIL: launcher kh?ng truy?n PYTHONPATH cho subprocess evaluator, khi?n5requests ??u INVALID tr??c simulation. L?n g?i th?hai v?i environment dependency ?? ghim ho?n t?t5requests ti?p theo; resume/cursorPASS nh?ngoverallpilotFAIL. Xem ABLATION_PILOT_REPORT.md v?RESUME_VERIFICATION.md. Kh?ng ti?p t?c fullA1 t?checkpoint hi?n t?i; ki?m tra offline tr??c ?? ch?a bao ph? child dependency propagation. Source NEW v?protocol kh?ng b? s?a.
