> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Kế hoạch khôi phục phả hệ GP

## Phần có thể dựng từ dữ liệu hiện tại

Khóa cá thể là `(run, generation, member)`, với member bắt đầu từ 0. Mỗi record `breeding_gN_to_gN+1.json.lineage_events[child_member]` liên kết với hash con của G(N+1). Tra `parent_hashes` trong pool hợp lệ G(N) theo thứ tự. Mỗi cá thể trùng genotype vẫn là một vị trí độc lập của pool lấy mẫu.

- Hash duy nhất trong pool cho ID cha chính xác. Với elite M0, lấy member sớm nhất trong các vị trí có khóa xếp hạng nhỏ nhất do Python stable sort và input theo thứ tự member.
- Với winner tournament có nhiều vị trí cùng hash, giữ danh sách ID ứng viên. G0 và Parent2 khi crossover không được gọi là `N/A`. Cache hit và file AST dùng chung thuộc provenance của fitness/AST.
- Lưu `operator=ELITE/VARIATION` và cờ `crossover`, `mutation` từ log. Với variation có cả hai cờ false, gán reproduction. Các cờ khác mô tả việc gọi operator, kể cả khi thử thất bại hết hoặc thay bằng subtree cùng cấu trúc.

Phả hệ theo genotype có đủ 5.400 event. Phả hệ đầy đủ theo ID mới xác định được cho 4.230 event. Trong đồ thị, thể hiện cạnh theo ID khi xác định được và trạng thái mơ hồ cho các cạnh còn lại. [EVOLUTION_DATA_AVAILABILITY.csv](EVOLUTION_DATA_AVAILABILITY.csv) · [source `breed_with_trace`](../../ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_pop100_runner.py#L613).

## Điều kiện để replay tiến hóa offline

| Đầu vào | Bằng chứng hiện có |
|---|---|
| G0 thứ tự và AST | `g0_population_manifest.json`, `official_training/g0.json`, `trees/*.json`. 100 vị trí và hash khớp ở mọi run. |
| GP RNG | G0 manifest có full `gp_random_state` sau khởi tạo. Mỗi breeding file có `rng_state_before_sha256` và `rng_state_after`. Cả 54 liên kết hash/state và sáu checkpoint cuối đã khớp. |
| Fitness và pool | `gN.json.members`, bản sao checkpoint/JSONL, summary và cache trong cùng protocol. Đã xác nhận 100 vị trí hợp lệ mỗi G. Sắp theo Decimal J, nodes, canonical AST, giữ vị trí trùng. |
| Runtime và limits | Protocol của sáu run, `e0_isolated/NEW` khớp hashes, Python 3.14.4. Áp limits của từng run trước khi gọi hàm thuần GP. |
| Oracle | Mỗi transition có hash con theo member, mẫu/winner tournament theo hash, cờ/draw, RNG sau. So đồng thời với `g{N+1}.json`, `next_population`, checkpoint population và `BREED` trong trace. |

GP initialization dùng RNG riêng của seed 42. Coordinator restore đúng state khi breed. Crossover, mutation và tournament dùng cùng RNG theo thứ tự thực thi. Worker có thể hoàn thành bất kỳ thứ tự nào, và fast runner xếp việc theo duration profile, nhưng coordinator lấy future theo member và khóa commit order theo generation/member. Mọi trạng thái valid/timeout của evaluator được cố định bằng receipt đã lưu. Simulator seed 0 thuộc evaluator riêng. Replay thuần dùng AST và fitness đã ghi, nên không cần dựng lại schedule worker, gọi evaluator, khởi động simulator hoặc khôi phục decision trace Train. [Source trainer dòng 883](../../ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_pop100_train75_runner.py#L883) · [source fast runner dòng 247](../../ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_pop100_fast_runner.py#L247) · [SOURCE_CODE_MAP.md](SOURCE_CODE_MAP.md).

## Thiết kế cho lần thực hiện sau

Các check trên là thiết kế cho bước sau. Audit này chỉ xác minh đầu vào, log và khả năng thực hiện.
