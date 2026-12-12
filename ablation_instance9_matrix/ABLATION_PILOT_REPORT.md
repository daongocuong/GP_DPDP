# Ablation Driver Pilot — A1

**Tổng thể: FAIL.** Đã thực hiện đúng10 member requests trong hai process, mỗi lần tối đa5; 5 INVALID do lỗi khởi động dependency, 5 COMPLETED/feasible/scorer hợp lệ. Không chạy full Training, không chạy Test hoặc cấu hình khác. Không sửa source evaluator/driver/protocol checksum hoặc xóa artifact.

## Kết quả và nguyên nhân

Lần1: M0–M4 lỗi `ModuleNotFoundError: No module named simpy` trước decision đầu tiên. Parent driver thêm site-packages vào sys.path, nhưng subprocess evaluator không kế thừa sys.path Python. Đây là lỗi runtime propagation của launcher, không phải cây bất khả thi/GP fitness kém. Exit code trainer0 chỉ chứng minh loop pause, không phải 5 evaluations hợp lệ.

Lần2: đặt PYTHONPATH=D:/LA/dvrpsim/.venv/Lib/site-packages trong environment của PowerShell monitor trước khi spawn process mới. Không đổi file source hoặc protocol. M5–M9 đều COMPLETED, feasibilityPASS vàindependent score khớp. Không xóa hoặc tính lại fitnessM0–M4; chúng vẫn J=null, cache invalid đã giữ nguyên.

Checkpoint cursor0→5→10, generation0, phaseTRAIN. MaxTrainMembers là số requests bổ sung trong mỗi invocation: members_evaluated được khởi tạo0 mỗi lần; stop=member_start+budget-members_evaluated. Tổng10, không phải giới hạn tích lũy5. Không có generation breeding hoặc Test.

Driver elapsed checkpoint: batch1=1.403s; cumulative sau batch2=65.210s. Wrapper receipt riêng ở pilot_A1/batch*.receipt.json; monitor elapsed có polling overhead. Mỗi member call/rollout seconds vàdiskbytes ở PILOT_MEMBER_RESULTS.csv. Không lấy tổngworker times làmelapsed.

Peak tổng Python working set quan sát bởi monitor=156364800B (~149.1MiB). Đây là sampled aggregate, có thể gồm process fixture ngắn; không phải peak riêng chính xác của trainer. Per-rollout supervisor peak RAM có cột riêng. System freeRAM/disk từngsample ở PILOT_RESOURCE_STATISTICS.csv; không có đo disk IO bandwidth hoặcpeakdisktransient.

## Ước lượng có điều kiện

Chỉ dùng5 rollout hợp lệM5–M9: mean rollout=11.783s; mean retained bytes=24748238. Giả định1000 rollout mới cùng phân bố vàserial: ~3.27h và~23.05GiB rollout files, chưa cộngcheckpoints/trees/audit/OS overhead. Đây không phải prediction đáng tin cho G0–G9: mẫu5cây nhỏ, chưa có cache diversity/bloat sâu vàkhông dùng5lỗistartup đểước lượng tốc độ.

## Gate

| Gate | Status |
|---|---|
| Không trainer/rollout tranh chấp trước pilot, RAM/disk đủ cho serial | PASS |
| Source/runtime/protocol checksum trong parent | PASS |
| Dependency propagation tới evaluator subprocess bằng lệnh nguyên bản | FAIL |
| Fitness/feasibility/independent score của cả10 requests | FAIL: 5/10 hợp lệ |
| Pause chính xác vàsecond-process cursor/fitness/cache/RNG preservation | PASS |
| Không Test/không vượt10/không đổi cấu hình | PASS |
| Metadata crash-reconcile vàincomplete-output fail-closed fixture | PASS, không cókill hoặcrollout fixture |
| Real crash/restart/in-flight recovery | INCONCLUSIVE: chưa thử |
| Sẵn sàng tiếp tục full A1 từcheckpoint này | FAIL |

Năm metadata fixtures dùng helper gốc trongnamespace pilot_A1/recovery_fixture: accept một durable pending receipt; rejectwronghash,2extras,protocolmismatch; refuseexistingincompleteoutput trướcsupervisor. Không phải bằng chứng tự phục hồi một rollout đangchạy; khôngkillprocesshoặctạolỗitrênA1.

## Hành động sau pilot

Giữ nguyênA1ởnext_member10 chỉ đểtruyvết. **Không tiếp tục full Training từcheckpoint có5startupinvalid này.** Cần sửa runtime launcher/preflight child-import trongversion đượcreview vàtạo A1 sạch/campaign mới saukhi đượcphép; khôngxóa cache invalid hoặc sửa checkpoint/protocol đểgiả5memberđãpass. Driver cũng cầnfail-fast cho lỗi môi trường trước khi commit member fitness. Nhiệm vụ này dừng saupilot, không tự retry hoặc chạy thêmrequests.


L?u ? ?o l??ng: hai receipt c? exit_code=null do h?n ch? monitor Start-Process; kh?ng suy th?nh child exit0. Th?i gian wrapper l?n1 3.648s, l?n2 66.373s bao g?m polling. Source/runtime/protocol check tr??c v? sau pilot PASS; locks ??u ?? ???c nh?. Kh?ng c? process Python c?n ch?y sau pilot.
