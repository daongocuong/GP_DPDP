> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Từ score của candidate đến J và fitness

## Điểm xếp hạng

Cho x=(D,T,W,S,C), mỗi lá feature lấy float của đúng khóa đã whitelist. Cây tính đệ quy, cộng/trừ/nhân nhị phân thông thường và chia bảo vệ `pdiv(a,b)=a` nếu `abs(b)≤10⁻⁹`, ngược lại `a/b`. Feature và kết quả hữu hạn được bão hòa ở ±10¹², giá trị nonfinite làm rollout invalid. Lá hằng chuyển float. Priority là giá trị nút gốc, nhỏ hơn đứng trước. Số xe có trong signature ranker nhưng cây không dùng. `NEW/dpdp_gp.py:138–182 TreeRanker` và `NEW/dpdp_insertion.py:374–383 InsertionPolicy.decide`.

## J cuối rollout

| Ràng buộc | Khi sinh/áp dụng |
|---|---|
| Capacity/LIFO | Toàn fleet capacity dương đồng nhất; Decimal demands, stack initial tải đang mang, mỗi visit dỡ trước nạp, không vượt capacity, cuối tuyến hết tải. `dpdp_feasibility.py:76–97,119–277` |
| Pickup–delivery và ownership | Đúng factory, pickup trước delivery, mỗi item chỉ một lần, cùng xe; phân lô đầy đủ theo cấu trúc đơn; kiểm physical commitments. `dpdp_feasibility.py:193–277`; `dpdp_contract.py:94–158` |
| Current/destination đã công bố | Không sửa current service, destination đầu giữ factory/arrival và công việc đã cam kết. `Snapshot.observe:105–125`, `plans_from_raw:44–67`, `_validate:183–202` |
| Dock | Resource có capacity từ factory CSV; FCFS forecast mô phỏng cả xe đang phục vụ/đang chờ rồi dùng heap cho arrivals/ports, tie dựa order/số thứ tự. `dpdp_schedule.py:12–87`; `DPDPVehicle._service:44–49`, `build_dpdp_model:119–124` |
| Service | 1.800 s docking mỗi visit + 240 s/pallet dỡ + 240 s/pallet nạp. `dpdp_problemdata.py:22–24`; `dpdp_schedule.py:21–29`; `Vehicle._service:457–470` |
| Travel | Lookup OD time giây và distance km, cùng factory 0; chuyến đang đi giữ departure/ETA. `dpdp_schedule.py:38–43,65–86`; `verify:148–161` |
| Earliest departure / earliest start | Simulator tổng quát `Vehicle._wait_for_earliest_departure:567–577` đọc `next_visit.earliest_start_time`; `_wait_for_earliest_service_start:579` và `Visit.earliest_service_start_time:81–88` xử lý thời gian phục vụ. Builder DPDP `129–150` chỉ gán release/due/duration và OD, không gán các lower bound tổng quát này; forecast fixed-route không mô hình chúng. |
| Hạn giao | Mềm. Qua hạn thì J tăng, không loại candidate chỉ vì tardiness. `dpdp_insertion.py:174–204,254–311` |

Thiếu item, trùng hoặc chưa hoàn tất, vi phạm hard constraint, timeout, lỗi scorer/audit hoặc invalid numeric cho rollout invalid và `J=null`. Không thay bằng J cực lớn trong campaign Pop100; tree bị loại khỏi parent pool và final selection, còn request giữ vị trí. `run_dpdp_insertion.py:398–449`, `gp_dpdp_100_feasibility.py:495–563`, `gp_dpdp_100_pop100_train75_runner.py:909–995`. Cache khớp protocol/fingerprint và hash, trường hợp monitoring gap được xử lý riêng: `collect_train_rollout:836–860` có solo retry khi bị monitoring gap; cấu hình không retry invalid/timeout thông thường theo hash. Decision timeout giây wall khác simulator seconds.

Wrapper đọc scorer từ log/CSV lần nữa, đối chiếu J, distance, lateness với runner và chạy `dpdp_v3_independent_audit.audit:136–end` trên decision trace/contract để xác minh feasibility, trạng thái công bố, completion và trace. Score offline dùng cùng hàm verify, nên là kiểm tra độc lập với policy/forecast, không phải scorer thứ hai viết khác thuật toán. `gp_dpdp_100_feasibility.py:681–701`.

Fitness matrix là raw Decimal Train J của một rollout hợp lệ cho mỗi tree/split/evaluator, cache reuse không phải lần lặp độc lập. Validation chọn hoặc chẩn đoán theo protocol; Test không dùng để breed. Trainer đa instance v3 dùng `(1/|I|)Σ_i J_GP,i/J_VNSME,i`, invalid sentinel `10¹⁵` khi thiếu/invalid, benchmark J vẫn null. `dvrpsim/dpdp_gp_training_v3.py:167–217 aggregate_training`; `dvrpsim/dpdp_gp_rollout_v3.py:19`. Không trộn fitness này với raw J.

### Ví dụ thực tế T1, chung snapshot lúc 16:50

Instance 9, Validation20, evaluator NEW. State SHA-256 `baab4960f613eb77d1d54ca01c6cbc3c9fef9c9b809f29851781dce85e23b6a0`. R001/V001 là parent A1 G7/M74 SHA-256 `53867fdab0422574ddac03d3e905a63961331e27689b303af99f8b25e0a77509`. R002/V002 là con A1 G8/M5. Mutation tại path 0.0.1 (chỉ số từ 0) thay lá C bằng T trong tích T×C. Group 1 của đơn `1648150066`, release 60495 s, due 74895 s. Ba item, mỗi item 1 pallet, đi từ F5 đến F1. Mỗi xe có capacity 15. Baseline dự báo toàn đội 63.8 km, delay và waiting đều 0. Trong 25 insertion keys, 13 bị loại và 12 có feature/score.

| Xe | Tải theo thứ tự stack | Hiện trạng | Future trước khi thử |
|---|---|---|---|
| V_1 | rỗng | đang chạy từ e2d5093fbe36431f8986ddb0e1c586be, ETA 62604 | F4+[1604350063-1, 1604350063-2, 1604350063-3] → F6−[1604350063-3, 1604350063-2, 1604350063-1] |
| V_2 | 1511540061-1 | tại F3−[1511540061-1] | F5+[1648150066-1, 1648150066-10, 1648150066-11, 1648150066-12, 1648150066-13, 1648150066-14, 1648150066-15, 1648150066-16, 1648150066-17, 1648150066-18, 1648150066-2, 1648150066-3, 1648150066-4, 1648150066-5, 1648150066-6] → F1−[1648150066-6, 1648150066-5, 1648150066-4, 1648150066-3, 1648150066-2, 1648150066-18, 1648150066-17, 1648150066-16, 1648150066-15, 1648150066-14, 1648150066-13, 1648150066-12, 1648150066-11, 1648150066-10, 1648150066-1] → F1+[1644360065-1] → F6−[1644360065-1] |
| V_3 | 1504280060-1, 1504280060-2, 1504280060-3, 1504280060-4, 1504280060-5, 1504280060-6 | tại F2−[1504280060-6, 1504280060-5, 1504280060-4, 1504280060-3, 1504280060-2, 1504280060-1] | F7+[1625240064-1, 1625240064-2] → F6−[1625240064-2, 1625240064-1] |
| V_4 | rỗng | tại F1+[1451190058-1, 1451190058-2] | F6−[1451190058-2, 1451190058-1] |
| V_5 | 1428120056-1 | tại F7+[1553370062-1, 1553370062-2, 1553370062-3, 1553370062-4, 1553370062-5] | F5−[1553370062-5, 1553370062-4, 1553370062-3, 1553370062-2, 1553370062-1] → F3−[1428120056-1] |

Mã nhà máy trong bảng gồm F1=5e2e9efa5ade4984bb18af66028bc0c8, F2=9b40bfd6ca1c432498685540652a5a8b, F3=9f1a09c368584eba9e7f10a53d55caae, F4=b6dd694ae05541dba369a2a759d2c2b9, F5=dd538f8238a5430b8135b89b8afe2511, F6=f6faef4b36e743328800b961aced4a2c, F7=ffd0ed8719f54294a452ed3e3b6a986c.

| Candidate | D km | T giây | W xe·giây | S giây | C pallet | Score cha | Hạng cha | Score con | Hạng con |
|---|---|---|---|---|---|---|---|---|---|
| V_2:3:4 | 0.8 | 6657 | 0 | -1821 | 0 | -17,096.771250 | 1 | 44,298,552.228750 | 12 |
| V_2:2:3 | 0.8 | 4836 | 0 | 39 | 0 | -12,079.271250 | 2 | 23,374,816.728750 | 9 |
| V_2:0:1 | 0.8 | 4836 | 0 | 2919 | 0 | -11,359.271250 | 3 | 23,375,536.728750 | 10 |
| V_1:1:2 | 3 | 0 | 0 | 7599 | 11.25 | -5,076.989000 | 4 | -5,076.989000 | 1 |
| V_4:1:2 | 2.3 | 0 | 0 | 8055 | 12 | -4,564.485652 | 5 | -4,564.485652 | 2 |
| V_3:1:2 | 3.3 | 0 | 0 | 5667 | 10 | -3,959.490000 | 6 | -3,959.490000 | 3 |
| V_1:2:3 | 2.3 | 0 | 0 | 5427 | 12 | -3,079.094348 | 7 | -3,079.094348 | 4 |
| V_5:2:3 | 2.2 | 0 | 0 | 4215 | 9.75 | -2,308.485000 | 8 | -2,308.485000 | 5 |
| V_3:2:3 | 2.3 | 0 | 0 | 3591 | 10 | -2,039.355217 | 9 | -2,039.355217 | 6 |
| V_2:2:5 | 3.1 | 6549 | 0 | -4233 | 0 | -1,357.392581 | 10 | 42,888,043.607419 | 11 |
| V_2:4:5 | 2.3 | 4137 | 0 | -4137 | 0 | -1,258.746522 | 11 | 17,113,510.253478 | 7 |
| V_5:1:2 | 0.8 | 4680 | 0 | 6507 | 9.75 | 39,113.312509 | 12 | 21,895,883.312509 | 8 |

Cha chọn **V_2:3:4**, con chọn **V_1:1:2**. Có 29 cặp đảo thứ tự. Ứng viên cha đổi hạng 1→12, ứng viên con đổi hạng 4→1. Phương án con đi thêm 2,2 km và giảm 6.657 giây trễ dự báo. Dấu trừ là dỡ, dấu cộng là nạp. Current visit giữ nguyên. Hai plan dựng bằng insertion key khớp SHA-256 đã lưu.

- **V_2:3:4**. Trước F5+[1648150066-1, 1648150066-10, 1648150066-11, 1648150066-12, 1648150066-13, 1648150066-14, 1648150066-15, 1648150066-16, 1648150066-17, 1648150066-18, 1648150066-2, 1648150066-3, 1648150066-4, 1648150066-5, 1648150066-6] → F1−[1648150066-6, 1648150066-5, 1648150066-4, 1648150066-3, 1648150066-2, 1648150066-18, 1648150066-17, 1648150066-16, 1648150066-15, 1648150066-14, 1648150066-13, 1648150066-12, 1648150066-11, 1648150066-10, 1648150066-1] → F1+[1644360065-1] → F6−[1644360065-1]. Sau F5+[1648150066-1, 1648150066-10, 1648150066-11, 1648150066-12, 1648150066-13, 1648150066-14, 1648150066-15, 1648150066-16, 1648150066-17, 1648150066-18, 1648150066-2, 1648150066-3, 1648150066-4, 1648150066-5, 1648150066-6] → F1−[1648150066-6, 1648150066-5, 1648150066-4, 1648150066-3, 1648150066-2, 1648150066-18, 1648150066-17, 1648150066-16, 1648150066-15, 1648150066-14, 1648150066-13, 1648150066-12, 1648150066-11, 1648150066-10, 1648150066-1] → F1+[1644360065-1] → F5+[1648150066-7, 1648150066-8, 1648150066-9] → F1−[1648150066-9, 1648150066-8, 1648150066-7] → F6−[1644360065-1].
- **V_1:1:2**. Trước F4+[1604350063-1, 1604350063-2, 1604350063-3] → F6−[1604350063-3, 1604350063-2, 1604350063-1]. Sau F4+[1604350063-1, 1604350063-2, 1604350063-3] → F5+[1648150066-7, 1648150066-8, 1648150066-9] → F1−[1648150066-9, 1648150066-8, 1648150066-7] → F6−[1604350063-3, 1604350063-2, 1604350063-1].

Nguồn `dvrpsim/evolution_analysis_20261201/E2_5/COMMON_STATE_CANDIDATE_SCORES.csv.gz`, `dvrpsim/evolution_analysis_20261201/E2_5/evidence/T1_FOCAL_STATE.json`, `dvrpsim/evolution_analysis_20261201/E2_5/evidence/R001/captured_candidates.jsonl.gz` và `dvrpsim/evolution_analysis_20261201/E2_5/evidence/R002/captured_candidates.jsonl.gz`. Score được đối chiếu bằng phép tính trên feature đã lưu. Bảng hiển thị số làm tròn.

Biểu thức gốc của cha G7/M74, áp dụng cùng guard và thứ tự AST: `(((T * C) - (S + C)) - ((S + (0.783 - (T + T))) / (((T - W) * C) - D)))`. Nguồn `ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g07_m74_53867fdab042.json`.
