# Final evaluation protocol — DRAFT_BLOCKED

Ngày 2026-11-30, Asia/Bangkok. Tên file FINAL_PROTOCOL là deliverable; **protocol chưa khóa và chưa cho phép thực thi**. Không có ablation winner, RS fitness comparison hoặc evaluator equivalence gate hoàn tất. Theo thứ tự người dùng yêu cầu, chưa bắt đầu đánh giá chính thức trước khi hoàn thành các bước đó. Không commit/push/xóa lịch sử hoặc can thiệp trainer. RESEARCH_INPUTS.json ghi SHA và đường dẫn toàn bộ báo cáo nghiên cứu đã đọc.

## Điều kiện khóa trước Test độc lập

1. Hoàn tất nguồn/evaluator/differential/resume/retention gates, xác minh không có trainer tranh chấp; process Windows/WSL hiện không thấy trainer nhưng trạng thái16 worker vẫn chưa được xác minh độc lập. Không tự khởi chạy khi process kết thúc.
2. Hoàn tất ablation/RS development trên Instance9 exploratory, chọn reference và tối đa một proposed GP bằng quy tắc đã công bố trên development evidence; chưa chỉ định proposed winner khi ablation còn rỗng. Chốt limits/train policy/selection/budget/evaluator/hash và baseline trước mở independent Test. Không chọn bằng kết quả độc lập.
3. Đăng ký dataset IDs, history sử dụng, provenance/ownership, split manifests/hash, runtime và protocol version, seed list, worker policy, timeouts/invalid handling, baseline budget. Chỉ đổi version trước Test; mọi thay đổi sau Test thành nghiên cứu exploratory mới và cần dataset độc lập mới.

## Phương pháp và seed

Vai trò dự kiến: GP_REFERENCE (cấu trúc depth5/node63 của r06, common evaluator đủ khả năngdepth8), GP_PROPOSED (pending ablation), RS_MATCHED cùng giới hạn proposed, CURRENT_BASELINE code VNSME hiện tại đã pin hash. Không coi candidate C2 đã chọn cho RS trước đó là ablation winner. Nếu proposed trùng reference, gộp method trùng trước khóa; không tạo hai nhóm độc lập bằng đổi nhãn.

Preliminary seeds42,43,44; formal seeds42–51 **có điều kiện ngân sách**, cùng list cho GP/RS. Nếu preliminary dùng cùng locked protocol/dataset/runtime thì formal reuse42–44, chỉ chạy thêm45–51; không báo13 seed. Chọn việc mở rộng formal bằng budget/precision của Train hoặc development/pilot telemetry đã định trước, không mở rộng có chọn lọc vì independent Test thắng/thua. Nếu biến động cao, hoàn tất10 seed trước; sau đó đề xuất block52–61 cho **tất cả methods**, đăng ký extension trước chạy, không dừng khi vừa đạt significance.

Simulator seed0 xuyên suốt. Mỗi GP seed sinh G0 riêng với pop100,ramped half-and-half depth2–4; cùng orderedG0 giữa GP vàRS trong cặp(seed,instance,limits) phù hợp. Không dùng cố định100 cây seed42 cho seed43/44. GP1000=100×10 generations,G0–G9; RS1000=prefix100 chung+900 cây không dùng fitness, sampler rộng0..maxdepth,Full/Grow mixture đã quy định trong RANDOM_SEARCH_CONFIG và được tổng quát theo seed; không giới hạn RS ở depth2–4. Reference GP cũng dùng1000 requests. GP/RS100 là mốc prefix descriptive, không tính hai mẫu độc lập. Không thay feature/primitive/operator/J.

Primary selection đề xuất cho nghiên cứu độc lập: **Best Train toàn bộ valid unique requests**, tie Decimal Train J,nodes,canonical AST. Validation chỉ đánh giá cây đã chọn, không thay primary. Nếu development cho thấy cần Validation selection, phải khóa protocol riêng dùng TopK giống nhau cho GP/RS trước independent Test; không trộn hai selection policies. Ngân sách1000 requests chưa bằng actual rollout/runtime; ghi cả unique/cache/invalid/timeouts.

## Hai câu hỏi dataset phải tách riêng

**RETRAIN_WITHIN_INSTANCE:** train GP/RS lại trên chronological Train của instance mới; chọn bằng quy tắc đã khóa, rồi đánh giá Validation và Test của instance đó. Đây kiểm phương pháp học trên distribution mới, không phải transfer cây r06. Để so cấu trúc, các methods dùng cùng Train/Validation/Test; nếu giữ khác Train size của ablation làm primary thì đó là treatment bundle và phải ghi rõ, không quy riêng cho cấu trúc. Tỷ lệ final chính thức còn chờ freeze; đề xuất common60/20/20 theo release span như protocol lịch sử.

**FROZEN_RULE_TRANSFER:** source tree hash/source instance/GP seed phải khóa từ development trước mở target instance; không retrain hoặc chọn lại trên target Validation/Test. Đánh giá trực tiếp cây trên target Test với cùng evaluator; báo domain shift. Không chọn cây source bằng target metrics. Target Validation ở transfer chỉ có thể dùng cho descriptive analysis sau selection freeze, không tune. Chi phí offline source training báo riêng và có thể báo amortized với mẫu số sử dụng đã nêu, không đặt0 như thể không có chi phí.

Instance9 Test25 đã xem nhiều lần, chỉ exploratory; Instance10 và mọi instance có lịch sử dùng để tune cũng không được tự gọi independent. Nhiều seed trên cùng dataset chỉ đo stochastic stability có điều kiện, không tăng số independent datasets.

## Tuyển chọn và chia dữ liệu

Chưa có instance nào được chứng nhận independent. Chỉ đọc inventory/provenance trước; kiểm toàn bộ lịch sử sử dụng của project và các research copies, không suy từ absence trong một config. `dpdp_sealed.py` ghi sealed7,8,15,16. Đây là ứng viên có thể dành cho final, **không phải bằng chứng chưa từng dùng**. Không đọc hoặc copy nội dung niêm phong trong bước này; cần workflow final-evaluation hợp lệ, không sửa loader/đổi tên đường dẫn để bypass. Dataset IDs trong matrix để UNASSIGNED.

Split đề xuất: sort `(creation_time,order_id)`, cut theo60% và80% khoảng `[min release,max release]`; identical timestamp cùng partition, không cắt nhóm timestamp. Không reset lại creation/due timestamps, slot `floor(seconds/600)` từ00:00. Manifest ghi interval, boundary convention, counts, original order IDs và hash; tách theo original order trước item expansion, kiểm disjointIDs và content/provenance để tránh cùng đơn đổi ID. Nếu partition rỗng, instance ineligible theo quy tắc đăng ký trước, không tìm cut có J tốt hơn.

**Mỗi partition rollout độc lập, reset đội xe, không carry-over** như protocol r06; cùng vehicle CSV và initial-location seed0. Đây không đại diện vận hành liên tục xuyên Train/Test. Nếu nghiên cứu carry-over, tạo protocol riêng, không gọi kết quả đó cùng bảng chính.

Sau freeze IDs/rule, audited data workflow kiểm demand(total/max/quantiles,oversized orders), slack(due−release và feasible travel/service-adjusted slack ghi định nghĩa), release distribution/occupied600s slots, pickup/delivery factories/network coverage,port capacities,vehicle capacity. Chỉ dùng tiêu chí feasibility/data integrity đăng ký trước; không chọn instance có performance tốt. Target-Test descriptive statistics nên được người giữ dữ liệu xuất sau freeze, không dùng tune configuration. Chưa có các statistics này ở nhiệm vụ hiện tại vì chưa mở independent data.

## Objective, baseline, chi phí và stopping

Giữ J = total_distance_km/vehicle_count +10000×total_tardiness_seconds/3600; tardiness theo completion item cuối của original order. Execution contract v3,feasibility,locks,LIFO,dock/service rules,600s slots và source runtime hash thống nhất. Independent scorer/audit bắt buộc trước lộ J hợp lệ; invalid/timeout không đổi thành score hợp lệ. Báo complete/feasible rate trước conditional score comparisons.

CURRENT_BASELINE: pin source Java/build/runtime/wrapper, same dataset/fleet/reset/simulator seed0 và horizon604800. Epoch budget dự kiến600s như lịch sử, runner guard3660/rollout3600/decision600 phải kiểm tương thích thực tế và khóa trước Test; không nới timeout riêng cho method thua. Với baseline deterministic và simulator0, một rollout/instance/partition; có thể ghép lại vào từng seed để tính delta có điều kiện nhưng không nhân nó thành10 baseline replicates. Các methods có training1000 requests; baseline không training không được gán budget training giả để nói compute bằng nhau.

Tách training elapsed/worker rollout sum,Validation elapsed,Test routing elapsed,tổng offline search+selection+Validation; báo total study compute riêng bao gồm Test. Online decision latency đo trong Test theo epoch (p50,p95,max và số epoch/candidate load); không gọi training time là latency. Tổng của16 worker seconds không phải elapsed. Prefix cache báo cost nguồn và marginal cost. Dừng workload khi invalid pilot/behavior discrepancy chưa giải thích hoặc resource reserve không đủ; không giảm population/generations để có kết quả sớm.

## Freeze checklist

Trước run thật cần đủ proposed config,eligible instance IDs,source/runtime/protocol hashes,dataset split hash,source trees cho transfer,seed42–44 và formal expansion rule,budgets,resource/resume/retention và analysis code version. FINAL_EXPERIMENT_MATRIX hiện là kế hoạch điều kiện, không phải executable schedule. Không có trạng thái FROZEN cho tới khi checklist đầy đủ.
