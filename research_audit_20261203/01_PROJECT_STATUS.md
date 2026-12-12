> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Trạng thái dự án GP–DPDP · 03/12/2026

## Cấu trúc và entry point

| Vị trí | Vai trò |
|---|---|
| dvrpsim/ | Trainer, runner, contract, dataset, mô phỏng và kiểm chứng |
| dvrpsim/src/dvrpsim/ và examples/case_studies/dpdp/ | SimPy Model/Vehicle/Visit, build DPDP từ CSV, demo routing |
| dvrpsim/third_party/huawei-xingtian/, datasets/ | Benchmark upstream và normalized dataset có manifest |
| dvrpsim/third_party/vnsme/, VNSME/ | Baseline Java tích hợp và cây dự án tham khảo riêng |
| dvrpsim/gp_runs/, baseline_runs/, vnsme_runs/, *_evidence/ | Run, reference, test fixture và chẩn đoán đã lưu |
| ablation_instance9_matrix/ và ablation_instance9_matrix_parallel/ | Driver tuần tự/pilot và chiến dịch w16 đã hoàn tất |
| ablation_instance9_e1/ | Snapshot OLD/NEW, E0 differential, E1 Validation |
| dvrpsim/evolution_analysis_20261201/ | E2.1–E2.5, trajectory, lineage, operator replay, Validation và trace |
| gp_vs_random_search_instance9/, gp_dpdp_final_evaluation/ | Sampler và protocol/bảng kế hoạch |
| rollout_compare_20261122/, .publish_gp_dpdp/ | Bản sao đo hiệu năng và cây publish, tách khỏi provenance campaign |
| docs/, reports/, *.md | Hướng dẫn, báo cáo và ghi chú lịch sử |
| dvrpsim/compact_storage_v1/, storage_* và tools/gp_visualizer/ | Thử nghiệm lưu trữ và công cụ xem cây |

Entry point campaign thực tế: `ablation_instance9_matrix_parallel/campaign16.py` điều phối `parallel_driver.py:66 main`, `base_driver.py:34 activate` nối snapshot NEW vào trainer, `parallel_driver.py:53 evaluate_train` lấy summary. Nhánh r05 riêng dùng `gp_dpdp_100_pop100_fast_runner.py:304 resume_run` và `gp_dpdp_100_pop100_train75_runner.py:863 run_main` trong snapshot NEW. Rollout là `run_dpdp_insertion.py:298 main`, `RunModel.routing_callback:153`. Simulator là `examples/case_studies/dpdp/dpdp_main.py:112 build_dpdp_model`, `src/dvrpsim/model.py:265 Model._routing`, `elements/vehicle.py:361–493`. Entry point demo dùng `DPDPModel.routing_callback:93`.

| Nhánh | Tình trạng và bằng chứng |
|---|---|
| C2 | r05 Train75 depth8 được tái sử dụng theo provenance riêng. Không có lần chạy C2 fresh trong w16 |
| Pop100 r06 | OLD evaluator, Train55/Validation20/Test25, shortlist Top5; byte chính xác của orchestration OLD chưa khôi phục |
| Pop10/50, Instance10 | Runner riêng `gp_dpdp_100_feasibility.py:1050 continue_experiment`, `gp_dpdp_100_pop50_runner.py`, `gp_dpdp_100_pop100_instance10_fast_runner.py:67 resume_run`; kết quả lịch sử bên dưới |
| Trainer đời đầu | `train_dpdp_gp.py` và `train_dpdp_gp_multinstance.py` thuộc nhánh pilot/legacy với `dpdp_gp_fitness.py:73 RolloutEvaluator`; không dùng làm nguồn quy tắc fitness của w16 |
| Trainer đa instance contract v3 | `train_dpdp_gp_v3.py` gọi `dpdp_gp_training_v3.py:408 run_experiment`, development smoke có kết quả, pilot chính thức ở mức preflight theo artifact |
| Instance35 / 64 | Các workflow riêng `instance35_gp_evolution.py:292 prepare_contiguous, :566 train` và `instance64_temporal.py:116 prepare, :543 train`; không mặc định đang chạy hoặc dùng chung protocol Instance 9 |
| Compact Storage V1 | Nhánh working tree có implementation, smoke đã lưu; nghiệm thu tải đại diện còn thiếu |
| Random Search / Final | RS sampler chuẩn bị AST, chưa có đánh giá fitness. Final multi-seed và independent Test còn draft/NOT_RUN |

## OLD và NEW

Tên OLD/NEW dưới đây chỉ bản cô lập E0, gắn với r06/r05. Map campaign khớp **21/21 SHA-256** tệp được khai báo trong `ablation_instance9_matrix_parallel/SOURCE_RUNTIME_IDENTITY.json`. So working tree `dvrpsim/`, 19/21 khớp byte, 2 drift là `gp_dpdp_100_feasibility.py` và `run_dpdp_insertion.py`. Runtime ghi Python 3.14.4, dvrpsim 0.0.1, SimPy 4.1.2, đường import snapshot. Map này có phạm vi file khai báo, không phải hash mọi dependency. Git HEAD cùng tên revision không đủ định danh evaluator.

| Hạng mục | OLD | NEW ghim |
|---|---|---|
| Feasibility | Tái dựng quantity/demand per candidate | `dpdp_insertion.py:146 Snapshot.check` và `dpdp_feasibility.py:98 ValidationBatch` tái dùng metadata bất biến |
| Enumeration | Kiểm từng insertion pair | `candidates:273–299` dùng lỗi capacity/LIFO có index trên đúng xe, xảy ra trước delivery, để bỏ các d lớn hơn; counters có thể khác |
| Forecast | Tính lại tổng thời gian service khi ghi row | `dpdp_schedule.py:21 record` dùng lại hai tổng; thứ tự tính giữ nguyên |
| Cây | Hard cap 6/63 ở thư viện; r06 khóa 5/63 | `dpdp_gp.py:54 validate_tree` mở hard depth 8, max_nodes có thể None; arity/feature/arithmetic cũ |
| Chứng cứ và chạy | Trace thường, thiếu byte orchestration OLD | `dpdp_v3_trace.py:14–42` đọc/nén gzip có kiểm hash; `dpdp_rollout_manifest.py:32–76` tham chiếu hash Git; parallel prefetch, retry monitoring có thể ảnh hưởng tính hợp lệ dưới tải |
| Scorer/ranking | Cùng công thức trên miền chung | `verify_dpdp_score.py:83–109` cùng byte; `TreeRanker:146–182` và tie key `InsertionPolicy.decide:374–383` giữ logic |

E0 có 3 cặp full PASS nhưng chỉ 2 hash cây phân biệt, thêm 1 case prefix-only (OLD dừng vì cap telemetry 200 MB, NEW hoàn tất). 1.176 decision epochs full, 236 epoch prefix và 469.118 telemetry events so khớp trong phạm vi so sánh. 5 fixture forecast lịch sử PASS, 3 có dock waiting dương. `ablation_instance9_e1/E0_ROLLOUT_COMPARISON.csv`, `E0_DECISION_COMPARISON.csv`, `E0_FIRST_DIVERGENCE.md`. Map OLD E0 `593a664bdfc48003f3aee2c369fea9366206e296d9c3632d5595b46c919745ff`, NEW E0 `1db6b047fe1b1580b3247e4b72e6ecb157455f3a86d804ec51db01766bb84ffa` theo `e0_pilot_20261130_v2/evaluator_identity.json`. Bản mang nhãn NEW ngày 22/11 chỉ thay 3 file trên nền OLD và còn khác 7 file chung so r05. Bằng chứng E0 không bao phủ equivalence tổng quát, Train75, Test25, native depth7 OLD hoặc evolution/timeout/storage. `ablation_instance9_e1/SOURCE_VERSION_MANIFEST.csv`, `E0_PREVIOUS_EVIDENCE_SCOPE.json`.

## Checkpoint và các vấn đề mở

Rủi ro kỹ thuật hiện tại: resume dựa trên source pin, working tree drift có thể bị từ chối; Invalid J không phải điểm phạt so Test; prefix prune cần oracle nhiều tình huống; simulator chấm thiếu OD khác factory là lỗi nhưng `DPDPVehicle.travel_time:40` có fallback 0 và forecast truy cập ma trận trực tiếp; log scorer `verify:148–161` là cổng bắt thiếu OD. Forecast chuyên dụng không mô hình dwell/earliest-start tổng quát. Trace retention làm mất khả năng replay vật lý nếu chỉ còn receipt. `dvrpsim/compact_storage_v1/KNOWN_LIMITATIONS.md`; `dvrpsim/gp_dpdp_100_pop100_fast_runner.py:247 prefetch_members`. Working-tree runner Pop100 có định nghĩa lặp `self_validate_and_select` tại 1173/2106 và `build_final_result` tại 1656/1847/2197; Python dùng định nghĩa sau cùng khi module đã nạp, nên đọc đúng call path.

## Git và kiểm soát tác động

Branch `complete-gp-dpdp`, HEAD `6969826a0e5f421fea43a36e5f8386e70ac0d7da`. Working tree đã dirty khi bắt đầu, gồm 7 tracked file sửa chưa stage, 8 file xóa chưa stage, 10 staged deletions và 41.813 mục untracked (porcelain `-uall`). Các staged deletions thuộc ví dụ RMDP/SDDP. Hash porcelain SHA-256 `f6bb279f1c56b390452cb88899363b807c6faceec83bf29ae04197796bed0fb5` theo UTF-8, LF, không newline cuối. Hash tracked diff HEAD `624b05cfe6cc8bf27fe8645b3576719027bfe45f290283a1a3d093ccb3e5cf48` và cached/index diff `e09ad4a5b4951b27dc43cc6f55d8fe36ed041ee3edf40643aacde800904d0b0a`. Đối chiếu cuối loại riêng các file audit mới khỏi porcelain; kết quả bên dưới. Audit chỉ đọc repo, tính toán trên dữ liệu sẵn có và ghi 15 deliverables vào thư mục riêng. Không chạy evaluator, simulator, training, rollout, fixture CLI hay tác động lên process training.

Hai ảnh chụp process Windows và Ubuntu (distro đã chạy) không thấy tiến trình project tương ứng. Cursor G0/0 ở các namespace chuẩn bị trước và G0/10 ở pilot tuần tự tương ứng các checkpoint lưu, không cho biết process đang chạy nếu đứng một mình. Trong scope kiểm tra `active_run.lock` không còn lock được liệt kê. Trạng thái remote/host khác chưa xác minh.

**Nghiệm thu Git**. HEAD/branch, porcelain ngoài thư mục audit, tracked diff và cached diff có hash khớp trước/sau. Trạng thái hiện có đúng 15 mục mới trong thư mục audit.

## Run chính A1–C2

| Run | Train/Val/Test đơn | Depth / cap nodes | G đầu của winner | Best Train G0 | Best Train G0–G9 | Test J | Test km | Test trễ s | Cache hit / 1000 | Mode |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 55/0/25 | 5/63 | G8/M5 | 80,939.26 | 42,994.75 | 72.72 | 363.6 | 0 | 185 | NEW |
| A2 | 75/0/25 | 5/63 | G9/M91 | 451,684.87 | 347,821.17 | 7,049.96 | 402.6 | 2509.0 | 208 | NEW |
| C1 | 55/0/25 | 8/unlimited | G6/M61 | 80,939.26 | 51,594.56 | 4,057.90 | 400.6 | 1432.0 | 176 | NEW |
| C2 | 75/0/25 | 8/unlimited | G7/M75 | 451,684.87 | 340,793.57 | 14,151.76 | 369.9 | 5068.0 | 225 | HISTORICAL_REUSE |

## Các end-state lịch sử

| Run ID | Tr/Va/Te | Pop | G | Depth | Nodes | Xover | Mut | Elite | Tour | GP seed | Sim seed | Train J | Valid J | Test J | Phase | G | Cursor |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dpdp_100_orders_pop100_g10_seed42_r06 | 55/20/25 | 100 | 10 | 5 | 63 | 0.8 | 0.3 | 1 | 3 | 42 | 0 | 42994.74888888888888888888889 | 14190.61555555555555555555556 | 72.72 | COMPLETE | 9 | 100 |
| dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05 | 75/0/25 | 100 | 10 | 8 | None | 0.8 | 0.3 | 1 | 3 | 42 | 0 | 340793.5711111111111111111111 | — | 14151.75777777777777777777778 | COMPLETE | 9 | 100 |
| dpdp_100_orders_pop10_feasibility_seed42_r01 | 55/20/25 | 10 | 10 | 5 | 63 | 0.8 | 0.3 | 1 | 3 | 42 | 0 | — | — | 9765.888888888888888888888889 | COMPLETE | 9 | 10 |
| dpdp_100_orders_pop50_g10_seed42_r05 | 55/20/25 | 50 | 10 | 5 | 63 | 0.8 | 0.3 | 1 | 3 | 42 | 0 | 42490.96222222222222222222222 | 24221.11333333333333333333333 | 6793.302222222222222222222222 | COMPLETE | 9 | 50 |
| dpdp_instance10_pop100_train75_no_validation_depth8_seed42_r02 | 75/0/25 | 100 | 10 | 8 | None | 0.8 | 0.3 | 1 | 3 | 42 | 0 | 1207139.06 | — | 77292.49333333333333333333333 | COMPLETE | 9 | 100 |
