# E0 — measured evaluator differential pilot

**Status: PASS_ON_TESTED_CASES.** Ngày 2026-11-30, Asia/Bangkok. Người dùng đã xác nhận “r05 đã dừng; cho phép pilot E0”, tối đa8 rollout, Train55, tuần tự1worker. Không chạy Ablation/RS/Final Evaluation. Không sửa source hoặc artifact trong project/r06/r05.

## Blocker thực tế đã tháo

Trước đây E0 chưa có quyền thực thi rõ ràng và chưa chạy differential pilot. Bây giờ xác nhận người dùng đã giải quyết mâu thuẫn trạng thái r05; process Windows/WSL và hai active_run.lock không cho thấy trainer tranh chấp. RAM snapshot3160696KiB trống (~3.01GiB), D87117496320B trống (~81.14GiB); CPU CIM trả null nên không báo CPU load giả.

Evaluator OLD20file và NEW21file đã khôi phục theo SHA. Hash orchestration OLD còn thiếu thuộc training, không ngăn fixed-tree evaluator pilot này. Giới hạn run OLD5/63 khác hard cap thư viện6/63; cây r05 depth7 không thuộc miền chung, không dùng việc từ chối cấu trúc để kết luận sai fitness. Không dùng adapter hoặc cắt tỉa cây trong pilot.

Lần khởi động đầu thiếu protocol checksum sidecar trong môi trường cô lập; dừng trước runner tạo output/simulation, telemetry0byte. Đã copy checksum và kiểm nó khớp SHA protocol JSON ở cả OLD/NEW. Chỉ sửa harness preparation, không sửa thuật toán. Authorization/preflight hash, command và source/observer hash được lưu trong campaign. Tất cả launch receipts và stdout/stderr được giữ, không xóa lần lỗi preflight.

## Kết quả thực nghiệm

Đã khởi chạy 8 rollout: 7 hoàn tất, 1 bị dừng bởi diagnostic. Có 3 cặp full PASS, 0 cặp có behavioral divergence, 1 cặp chưa hoàn tất so sánh final J. Đối chiếu 1176 decision epochs trong các cặp full, thêm 236 epochs hoàn chỉnh ở common prefix của ca diagnostic bị dừng. Tổng 469118 telemetry events khớp ở các phạm vi trên. Số epochs không nhân đôi OLD/NEW; ca lặp cùng cây vẫn được ghi rõ, không tính là mẫu độc lập.

| Case | Status | Paired epochs | Telemetry events | J OLD | J NEW |
|---|---|---:|---:|---|---|
| r06_selected | PASS_ON_TESTED_CASES | 124 | 7989 | 42994.74888888888888888888889 | 42994.74888888888888888888889 |
| simple_g0 | PASS_ON_TESTED_CASES | 526 | 144300 | 19898493.60888888888888888889 | 19898493.60888888888888888889 |
| protected_division_operator | PASS_ON_TESTED_CASES | 526 | 144300 | 19898493.60888888888888888889 | 19898493.60888888888888888889 |
| many_operations_g0 | INCONCLUSIVE | 236 | 172529 | None | 28246174.54 |

`simple_g0` và `protected_division_operator` trong panel chuẩn bị trỏ **cùng hash**; đây là lặp lại cùng một cây, không phải hai cây độc lập. Bốn cặp tương ứng tối đa3 cây khác nhau. Không tăng số ca hoặc tuyên bố4 cây độc lập. Bản ghi model/depth/nodes vàcomponents ở E0_ROLLOUT_COMPARISON.csv; số event theo epoch/component ở E0_DECISION_COMPARISON.csv; mọi raw event giữ ở e0_pilot_20261130_v2/*.jsonl.

So sánh input orders/fleet/plans, từng theoretical insertion key, feasible/rejected verdict, forecast arrival/start/wait/leave/completion, metrics distance/tardiness, cả5features, GPscore, chosen/tie key vàraw published route. Mọi actual simulation.log arrival/departure/service line cũng được so sánh streaming. Chỉ bỏ detail rule của các phương án đều bị reject khi so canonical event; acceptance,features,score,route,simulation time không bị loại. Counter/diagnostic timing không được dùng như fitness. Kiểm độc lập feasibility replay vàscore hoàn tất cho cảhai phía trước PASS.

Coverage đếm từ telemetry NEW và result có trong pilot_summary.json: capacity/LIFO reject, prefix-pruned, locked destination, tardiness và protected division đã có execution evidence. **Dock waiting dương không xuất hiện trong rollout pilot**. Vì vậy đã chạy thêm `e0_schedule_fixtures.py`: 5 fixture fixed-route forecast thuần, không có simulator loop; cả 5 PASS, 3 có waiting dương (one-port contention, fractional quantity, ongoing service), 2 kiểm two-port/same-factory. Evidence và source hash ở `schedule_fixtures.json`. Đếm forecast/metric là invocation coverage, không phải independent samples. Independent audit không chứng minh forecast dock tối ưu; equal forecast + physical log chỉ chứng minh các ca quan sát được.

Ca phức tạp OLD dừng ở `E0_TELEMETRY_LIMIT` 200 MB khi đang ghi `Snapshot.observe`, không phải predicate feasibility hoặc phép tính J. NEW dùng cap 500 MB và hoàn tất; 172529 common-prefix records khớp, chưa có behavioral first divergence. Không có J cuối OLD nên cặp này giữ INCONCLUSIVE, không điền score từ nguồn lịch sử vào chỗ trống. Đã dùng đủ8 rollout được phép; không chạy lại hoặc mở rộng thêm.

Không coi equivalence là tuyệt đối trên mọiinput; mới Train55,simulator0,tree depth2/4/5,native common domain. Chưa so Test25/Train75 hoặc native depth7 OLD. Instrumentation tăng walltime nên timing pilot không phải speed benchmark. Chưa chứng minh toàn bộ evolution/parallel/retry/storage retention tương đương.

## Nguồn và khả năng reuse

E0_SOURCE_HASHES.csv chứa SHA từngfile source/runtime stage; SOURCE_VERSION_MANIFEST.csv ghi metadata hash lịch sử vàorigins. e0_isolated/preflight.json ghim dataset/xe/common network/dependency. Protocol seed0,time slot600,horizon604800,v3 vàsameG0 model giữ nguyên. Source file trên đĩa được verify trước launch; observer chỉ wrap/log trong child, giữ original return/raise. Comparator chỉ có thêm suite-pause control sau khi ghi result, không sửa điều kiện semantic equality. Một yêu cầu pause để tránh panel trùng được ghi rồi hủy; không suspend/kill bất kỳ process nào.

SHA-256 của canonical source map (không phải full fitness fingerprint): OLD `593a664bdfc48003f3aee2c369fea9366206e296d9c3632d5595b46c919745ff`; NEW `1db6b047fe1b1580b3247e4b72e6ecb157455f3a86d804ec51db01766bb84ffa`. Map đầy đủ ở `e0_pilot_20261130_v2/evaluator_identity.json`; runtime/data identity nằm trong preflight và launch receipts.

Evidence cũ22/11: OLD map khớp r06, nhưng benchmark NEW chỉ thay3file so OLD và vẫn khác7file chung so source r05. Xem `E0_PREVIOUS_EVIDENCE_SCOPE.json`. Không cộng6 cặp cũ vào số PASS ở đây, không dùng chúng thay bằng chứng cho ValidationBatch/prefix version r05 hiện tại. Đã đính chính đoạn reuse tương ứng trong SOURCE_DIFF_AUDIT.md.

r06: PASS này không tự hợp thức hóa reuse toàn815fitness hoặc toàntraining qua NEW; chỉ tái sử dụng exact fingerprint hoặc case bridge đã xác minh, vẫn thiếu OLD orchestration provenance nếu muốn training equivalence. r05: có thể xem xét reuse dưới đúng source NEW/dataset/protocol/execution/selection đã pin; kiểm toán training/resume là gate riêng, không đòi phải chứng minh nativeOLD nhận depth7.

Đề xuất **NEW r05 theo exactsource map** làm evaluator chung cho tất cả cấu hình ablation mới; kiểm tính đúng đắn bằng independent audit và các domain boundary checks, không trộn fitnessOLD không tương thích. Nếu cần, train lại toàn cấu hình trên cùngNEW thay vì chờ tuyệt đối equivalence củaOLD. E0 hiện chỉ cấp scoped PASS khi bảng trên PASS; các gate driver/resume/resource/retention vẫn riêng, không khởi các nghiên cứu đó trong nhiệm vụ này.

## First divergence và tái lập

Chi tiết comparison.json của từngcặp ghi first_divergence vàphysical_first_divergence; nếu khác, dừng tại đó và giải thích trước mở rộng. Xem E0_FIRST_DIVERGENCE.md. Lệnh thực thi là `python run_e0_authorized_pilot.py --retry-preflight`, chỉ trong campaign mới và được phép; script từ chối ghi đè directory. Không chạy lại command vào run lịch sử.
### Blocker còn lại và quyết định

Trạng thái PASS_ON_TESTED_CASES chỉ áp dụng cho các ca full đã kiểm và5 fixture forecast; không phải tất cả4 cặp đã full PASS. Ca complex còn thiếu final OLD do giới hạn diagnostic. Không còn blocker permission cho pilot đã chạy và không còn blocker source evaluator common-domain; missing OLD training orchestrator chỉ cản reuse/evolution proof. Không có bằng chứng thực nghiệm evaluator tính khác nhau trong phạm vi đã so.

Đối với ablation fresh-training, không cần chờ chứng minh OLD/NEW tương đương tuyệt đối: có thể chọn và khóa một evaluator NEW duy nhất, audit tính đúng đắn/structural boundaries và dùng đồng nhất cho mọi cấu hình. Không reuse historical fitness/training không tương thích. Driver/resume/retention/resource gates vẫn phải giải quyết trước run thật; nhiệm vụ E0 này không tự cấp phép chạy Ablation/RS/Final Evaluation.
