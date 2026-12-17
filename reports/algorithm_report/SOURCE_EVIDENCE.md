> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Đối chiếu nguồn cho GP–DPDP

Phạm vi chính là bộ chèn GP với execution contract v3 và các thực nghiệm Pop100 tại Instance 9 và 10. Các đường dẫn dưới đây tính từ thư mục báo cáo. Số dòng của mã thuộc bản đang có trong workspace trừ khi trỏ rõ snapshot lịch sử. Mục lục chi tiết của bản chiếu được ghi theo thứ tự slide.

| Slide | Nội dung kiểm chứng | Nguồn trực tiếp |
|---:|---|---|
| 1 | Bài toán benchmark DPDP và khung mô phỏng | [Hao et al., 2022, §§1–2](../../2202.01256v1.pdf) · [Horváth & Tamási, 2025, §5.2.1](../../1-s2.0-S2192437625000081-main.pdf) |
| 2 | Kiến trúc chèn, lọc, dự báo, chấm và khoảng kỳ | [`dpdp_insertion.py`, candidates/decide, 254–426](../../dvrpsim/dpdp_insertion.py#L254) · [`dpdp_main.py`, 131–168](../../dvrpsim/examples/case_studies/dpdp/dpdp_main.py#L131) |
| 3 | Train rollout, xuất mô hình, gọi cây trong mô phỏng | [`gp_dpdp_100_pop100_train75_runner.py`, 727–785 và 863–1076](../../dvrpsim/gp_dpdp_100_pop100_train75_runner.py#L727) · [`run_dpdp_insertion.py`, 97–120 và 151–202](../../dvrpsim/run_dpdp_insertion.py#L97) |
| 4 | Original ID, item, lượng, đơn qua ngày, nhóm | [`dpdp_problemdata.py`, 76–105](../../dvrpsim/examples/case_studies/dpdp/dpdp_problemdata.py#L76) · [`dpdp_insertion.py`, 25–67](../../dvrpsim/dpdp_insertion.py#L25) |
| 5 | Xe, stack, visit, ETA khóa và snapshot | [`dpdp_insertion.py`, 70–133](../../dvrpsim/dpdp_insertion.py#L70) · [`dpdp_feasibility.py`, 17–45](../../dvrpsim/dpdp_feasibility.py#L17) |
| 6 | Phân biệt solution, candidate, individual | [`dpdp_feasibility.py`, Plan](../../dvrpsim/dpdp_feasibility.py#L43) · [`dpdp_insertion.py`, Candidate, 230–242](../../dvrpsim/dpdp_insertion.py#L230) · [`dpdp_gp.py`, Node, 35–50](../../dvrpsim/dpdp_gp.py#L35) · [runner, 404–423](../../dvrpsim/run_dpdp_insertion.py#L404) |
| 7 | Chèn hai visit riêng, delivery đảo thứ tự pickup, chỉ số sau chèn | [`dpdp_insertion.py`, 254–292](../../dvrpsim/dpdp_insertion.py#L254) |
| 8 | Terminal, primitive, AST, hằng và phép đổi sang biểu thức | [`dpdp_gp.py`, 12–18, 35–81, 181–192](../../dvrpsim/dpdp_gp.py#L12) |
| 9 | Tổng quãng đường kế hoạch và tardiness theo đơn gốc | [`dpdp_insertion.py`, 174–204 và 245–251](../../dvrpsim/dpdp_insertion.py#L174) |
| 10 | Waiting toàn đội, slack đơn đang chèn, residual của xe thử | [`dpdp_insertion.py`, 174–251](../../dvrpsim/dpdp_insertion.py#L174) · [`dpdp_schedule.py`, 20–29](../../dvrpsim/dpdp_schedule.py#L20) |
| 11 | Completion lấy giờ đến, hạn mềm, đầu vào không scale | [`dpdp_schedule.py`, 20–29](../../dvrpsim/dpdp_schedule.py#L20) · [`dpdp_main.py`, 51–57](../../dvrpsim/examples/case_studies/dpdp/dpdp_main.py#L51) · [`dpdp_gp.py`, 144–177](../../dvrpsim/dpdp_gp.py#L144) |
| 12 | Vòng lặp sự kiện, release, kỳ định tuyến và hoàn tất | [`run_dpdp_insertion.py`, 255–267, 390–433](../../dvrpsim/run_dpdp_insertion.py#L255) · [`dpdp_main.py`, 131–168](../../dvrpsim/examples/case_studies/dpdp/dpdp_main.py#L131) · [`updaters.py`, 7–34](../../dvrpsim/src/dvrpsim/utils/updaters.py#L7) · [`dpdp_contract.py`, 186–197](../../dvrpsim/dpdp_contract.py#L186) |
| 13 | Tập đã bố trí, EDD/release/ID, next-fit và nhóm đã thấy | [`dpdp_insertion.py`, 37–67, 135–144, 325–356](../../dvrpsim/dpdp_insertion.py#L37) |
| 14 | Miền p/d, sinh kế hoạch thử, cắt nhánh đủ điều kiện | [`dpdp_insertion.py`, 254–311](../../dvrpsim/dpdp_insertion.py#L254) · [`dpdp_feasibility.py`, 236–265](../../dvrpsim/dpdp_feasibility.py#L236) |
| 15 | Khóa, sức chứa, LIFO, một lô cho đơn vừa xe, kế toán theo contract | [`dpdp_feasibility.py`, 119–277](../../dvrpsim/dpdp_feasibility.py#L119) · [`dpdp_contract.py`, 90–197](../../dvrpsim/dpdp_contract.py#L90) |
| 16 | Hai heap, ưu tiên sự kiện, dock và thời gian phục vụ | [`dpdp_schedule.py`, 12–86](../../dvrpsim/dpdp_schedule.py#L12) · [`dpdp_problemdata.py`, 18–25](../../dvrpsim/examples/case_studies/dpdp/dpdp_problemdata.py#L18) |
| 17 | Hàm chấm cây, bão hòa, chia bảo vệ và lỗi số | [`dpdp_gp.py`, 16–25, 137–179](../../dvrpsim/dpdp_gp.py#L137) · [`run_dpdp_insertion.py`, 425–433](../../dvrpsim/run_dpdp_insertion.py#L425) |
| 18 | Argmin, phá hòa, postpone và cập nhật baseline M | [`dpdp_insertion.py`, 356–425](../../dvrpsim/dpdp_insertion.py#L356) · [`run_dpdp_insertion.py`, guard, 80–95](../../dvrpsim/run_dpdp_insertion.py#L80) |
| 19 | Công thức J, các cổng xác nhận, seed và tách rollout | [`verify_dpdp_score.py`, 83–109 và 113–201](../../dvrpsim/verify_dpdp_score.py#L83) · [`gp_dpdp_100_feasibility.py`, 495–565 và 601–705](../../dvrpsim/gp_dpdp_100_feasibility.py#L495) · [`dpdp_v3_independent_audit.py`, 136 trở đi](../../dvrpsim/dpdp_v3_independent_audit.py#L136) |
| 20 | Ramped Full/Grow, seed, điều kiện depth và fallback | [`gp_dpdp_100_feasibility.py`, 122–154](../../dvrpsim/gp_dpdp_100_feasibility.py#L122) · [`dpdp_gp.py`, 181–192](../../dvrpsim/dpdp_gp.py#L181) · [Train75 save_g0, 466–505](../../dvrpsim/gp_dpdp_100_pop100_train75_runner.py#L466) |
| 21 | Tournament có hoàn lại, thứ tự tie, elite và clone | [`gp_dpdp_100_pop100_runner.py`, 621–665](../../dvrpsim/gp_dpdp_100_pop100_runner.py#L621) · [Train75, lọc thành viên hợp lệ, 990–995](../../dvrpsim/gp_dpdp_100_pop100_train75_runner.py#L990) |
| 22 | Crossover subtree và fallback | [`dpdp_gp.py`, 195–227](../../dvrpsim/dpdp_gp.py#L195) · [breeder, 636–650](../../dvrpsim/gp_dpdp_100_pop100_runner.py#L636). Sơ đồ cây là minh họa. |
| 23 | Grow mutation, thứ tự và reproduction | [`dpdp_gp.py`, 230–239](../../dvrpsim/dpdp_gp.py#L230) · [breeder, 636–656](../../dvrpsim/gp_dpdp_100_pop100_runner.py#L636). Sơ đồ cây là minh họa. |
| 24 | Giới hạn cây, schema và lúc kiểm | [`dpdp_gp.py`, 29–94, 119–134, 218–239](../../dvrpsim/dpdp_gp.py#L29) · [Train75, 172–205](../../dvrpsim/gp_dpdp_100_pop100_train75_runner.py#L172). Cận số nút suy từ cây nhị phân đầy đủ. |
| 25 | G0–G9, cache/invalid, số bước sinh và các guard thời gian | [Train75, 33–42 và 863–1076](../../dvrpsim/gp_dpdp_100_pop100_train75_runner.py#L33) · [cache, 706–741](../../dvrpsim/gp_dpdp_100_feasibility.py#L706) · [cấu hình r05](../../dvrpsim/docs/analysis/fast_runner_20261127.md) |
| 26 | Hai quy tắc chọn cây, khóa trước Test | [Pop100, 2106–2196](../../dvrpsim/gp_dpdp_100_pop100_runner.py#L2106) · [Train75, 697–785](../../dvrpsim/gp_dpdp_100_pop100_train75_runner.py#L697) · [kết quả E1](../../ablation_instance9_e1/E1_REPORT.md) |
| 27 | Ma trận cấu hình Pop100 theo từng lần chạy | [config r06](../../dvrpsim/gp_runs/dpdp_100_orders_pop100_g10_seed42_r06/experiment_config.json) · [config r05](../../dvrpsim/gp_runs/dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05/experiment_config.json) · [config Instance 10 r02](../../dvrpsim/gp_runs/dpdp_instance10_pop100_train75_no_validation_depth8_seed42_r02/experiment_config.json) · [inventory A1–C2](../../dvrpsim/evolution_analysis_20261201/RUN_INVENTORY.csv) · [split Train75 Inst. 9](../../dvrpsim/gp_dpdp_100_pop100_train75_runner.py#L215) · [split Inst. 10](../../dvrpsim/gp_dpdp_100_pop100_instance10_runner.py#L20) |
| 28 | V2 đa instance, Pop10/50 và đổi giao thức | [V2 trainer, 38–91](../../dvrpsim/train_dpdp_gp_multinstance.py#L38) · [V2 fitness](../../dvrpsim/dpdp_gp_fitness.py#L22) · [khởi tạo V2, 243–253](../../dvrpsim/dpdp_gp.py#L243) · [runner Pop10](../../dvrpsim/gp_dpdp_100_feasibility.py#L35) · [runner Pop50](../../dvrpsim/gp_dpdp_100_pop50_runner.py#L28) · [giao thức lịch sử](../../docs/ai_handover/EXPERIMENT_PROTOCOL.md) |
| 29 | NEW, process scheduling, phạm vi E0 | [source diff audit](../../ablation_instance9_e1/SOURCE_DIFF_AUDIT.md) · [E0 report](../../ablation_instance9_e1/E0_REPORT.md) · [fast runner, 179–315](../../dvrpsim/gp_dpdp_100_pop100_fast_runner.py#L179) |
| 30 | Snapshot thực, 5 xe, đơn, tải và đích | [E0 trace NEW, epoch 3, input_state](../../ablation_instance9_e1/e0_pilot_20261130_v2/r06_selected_NEW.jsonl) · [bộ ghi trace, 34–70](../../ablation_instance9_e1/e0_observe.py#L34) |
| 31 | Sinh 9 cặp, hai lỗi LIFO và tuyến thử | [E0 trace NEW, epoch 3, candidate_insertion và feasibility](../../ablation_instance9_e1/e0_pilot_20261130_v2/r06_selected_NEW.jsonl) |
| 32 | Năm feature của nghiệm chèn thắng | [E0 trace NEW, epoch 3, metrics và gp_score](../../ablation_instance9_e1/e0_pilot_20261130_v2/r06_selected_NEW.jsonl) · [công thức, 174–251](../../dvrpsim/dpdp_insertion.py#L174) |
| 33 | Cây chọn r06, biểu thức và chia bảo vệ | [AST và provenance cây](../../ablation_instance9_e1/SELECTED_TREE_ANALYSIS.md#L3) · [mô hình r06 đã lưu](../../dvrpsim/gp_runs/dpdp_100_orders_pop100_g10_seed42_r06/trees/selected_official_tree.json) · [TreeRanker](../../dvrpsim/dpdp_gp.py#L137) |
| 34 | Xếp đủ 7 cặp, công bố tuyến và chấp nhận item | [E0 trace NEW, epoch 3, gp_score và route_updated](../../ablation_instance9_e1/e0_pilot_20261130_v2/r06_selected_NEW.jsonl) |
| 35 | Công thức đếm, sao chép, prefix | Suy trực tiếp từ hai khoảng chỉ số, copy tuple và dict ở [`dpdp_insertion.py`, 267–311](../../dvrpsim/dpdp_insertion.py#L267). |
| 36 | Cận validator, heap, feature và cây | Suy từ [validator](../../dvrpsim/dpdp_feasibility.py#L119), [predictor](../../dvrpsim/dpdp_schedule.py#L12), [metrics/residual](../../dvrpsim/dpdp_insertion.py#L174) và [TreeRanker](../../dvrpsim/dpdp_gp.py#L137). |
| 37 | Mô hình chi phí rollout và Train, cache và retry | [vòng lặp Train](../../dvrpsim/gp_dpdp_100_pop100_train75_runner.py#L863) · [cache](../../dvrpsim/gp_dpdp_100_feasibility.py#L706) · [fast runner](../../dvrpsim/gp_dpdp_100_pop100_fast_runner.py#L179). Phân tổng là phép phân tích thuật toán. |
| 38 | 149.79, 148.04 và 111.43 giây trên 32 cây | [fast runner benchmark, mục Phép đo và Kết quả đo ngày 27/11/2026](../../dvrpsim/docs/analysis/fast_runner_20261127.md#L95) |
| 39 | Ưu điểm cấu trúc, giới hạn lân cận và phạm vi kết luận | [bộ chèn](../../dvrpsim/dpdp_insertion.py#L254) · [E0](../../ablation_instance9_e1/E0_REPORT.md) · [ablation hoàn tất](../../ablation_instance9_matrix_parallel/ABLATION_REPORT.md) · [giao thức final dạng dự thảo](../../gp_dpdp_final_evaluation/FINAL_PROTOCOL.md) |

## Định danh các thực nghiệm

## Định danh ví dụ

- Epoch 3 tại giây 1.200 của E0 `r06_selected_NEW`, Instance 9 Train55, simulator seed 0, cây r06 G8/M5. Đơn mới `0018190003`, item `0018190003-1`. Hàng cũ α và β lần lượt là `0009380001-1` và `0009500002-1`. Chữ A–J gán lần lượt theo điểm gốc và các visit khi duyệt V1–V5, rồi hai nhà máy của đơn mới.
- Các bản ghi thực dùng gồm snapshot đầu kỳ, metrics gốc, từng candidate/feasibility, metrics thử, gp_score và route_updated. Đọc luồng trace đến hết kỳ minh họa. Bảng slide làm tròn số hiển thị. Kiểm trực tiếp bằng cây đã lưu và TreeRanker hiện hành cho khớp chính xác cả bảy điểm trace, bốn feature dựa trên metrics và ứng viên thắng. Feature residual của phương án thắng đối chiếu từ tải 1 và 0.25 pallet.
- `delta_distance_km` của phương án thắng bằng `-7.105427357601002e-15`. Giá trị gần 0 được giữ để giải thích nhánh chia bảo vệ; bảng xếp hạng minh họa hiển thị xấp xỉ 0.


