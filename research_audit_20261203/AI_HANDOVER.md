> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# GP–DPDP · Bàn giao nghiên cứu độc lập · 03/12/2026

Tài liệu mang theo công thức, AST, dữ liệu trace và số liệu đủ để phân tích mà không cần mở workspace. Các đường dẫn là provenance tương đối với D:/LA. NEW = `ablation_instance9_e1/e0_isolated/NEW/`, OLD = `ablation_instance9_e1/e0_isolated/OLD/`, E2_n = thư mục tương ứng dưới `dvrpsim/evolution_analysis_20261201/`. Các trích dẫn hàm/file không ghi tiền tố trong phần pipeline chỉ bản NEW trừ khi ghi khác. J nhỏ hơn là tốt hơn.

## Kết luận có thể chuyển giao

- **Một cây GP học luật xếp hạng chèn.** Năm feature thực tế gồm delta distance, delta tardiness, delta dock waiting, slack và min residual capacity. Cây chọn gián tiếp xe và cặp vị trí chèn trong phần route có thể sửa. EDD, grouping, feasibility và event simulator được lập trình cố định. Hàm mục tiêu `J=total_km/N+10000×total_tardiness_s/3600`. `ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py:245–420`, `dpdp_gp.py:138–182`, `verify_dpdp_score.py:83–109`.
- **Một thay leaf có tác động quan sát được.** A1 G7/M74→G8/M5 đổi T×C thành T². Trên cùng snapshot T1, 12 feasible, 29 đảo hạng, xe thắng đổi V_2→V_1 tại 16:50. Hai controlled continuations trên Validation20 cho thấy riêng action này có ảnh hưởng đến J dưới cả hai policy suffix. Đổi terminal thời gian sang giờ trên dữ liệu T1 lưu sẵn cũng đổi top-1 của cây con. `dvrpsim/evolution_analysis_20261201/E2_5/evidence/T1_FOCAL_STATE.json`, `COMMON_STATE_CANDIDATE_SCORES.csv.gz`, `COUNTERFACTUAL_RESULTS.csv`.
- **Tần suất crossover có thể định lượng, tỷ lệ tối ưu còn mở.** E2.3 khôi phục 54 transitions và 5.400 offspring positions. 4.301 crossover calls, 4.060 thực sự đổi hash sau crossover, 328 attempt bị từ chối, 0 fallback; 1.666 mutation calls. Các con số chỉ mô tả lịch sử ở cấu hình .8/.3. `dvrpsim/evolution_analysis_20261201/E2_3/OPERATOR_EFFECTIVENESS.csv`, `REPLAY_TRANSITIONS.csv`.
- **Provenance quyết định cách đọc kết quả.** Snapshot NEW khớp 21 file được pin, working tree khác hai file. Chỉ 2 cây phân biệt có full paired E0 OLD/NEW; một case chỉ khớp prefix và thiếu J OLD. Compact Storage có smoke nhỏ, chưa nghiệm thu ở tải đại diện. `ablation_instance9_matrix_parallel/SOURCE_RUNTIME_IDENTITY.json`, `ablation_instance9_e1/E0_ROLLOUT_COMPARISON.csv`, `dvrpsim/compact_storage_v1/TEST_RESULTS.md`.


## Source runtime, đời thuật toán và tình trạng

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

## Pipeline trực tiếp từ source

Luồng dưới đây ứng với ablation Instance 9 dùng snapshot `ablation_instance9_e1/e0_isolated/NEW/`. Số dòng ghi theo snapshot đó trừ khi có tiền tố khác.

```mermaid
flowchart TD
    data["Orders, fleet, factory và OD CSV"] --> split["Temporal manifest, Train và Test"]
    split --> tr["Trainer: G0 có seed, RNG và limits"]
    tr --> lookup{"Cây có receipt Train hợp lệ trong cache?"}
    lookup -->|Có| results["Kết quả member theo thứ tự"]
    lookup -->|Chưa| worker["Evaluator subprocess: đọc Train, nạp một AST"]
    subgraph sim["Một rollout simulator"]
        worker --> build["Khởi tạo fleet, dock, provider và updater"]
        build --> epoch["Release event và epoch 600 giây"]
        epoch --> gp["Snapshot, sắp nhóm EDD và liệt kê insertion"]
        gp --> check["Feasibility rồi forecast, 5 terminal, TreeRanker"]
        check --> choose["Argmin theo score, xe, p, d"]
        choose -->|Còn nhóm trong epoch| gp
        choose --> guard["Guard và publication sau hết nhóm"]
        guard --> travel["Di chuyển, chờ dock, dỡ và nạp"]
        travel -->|Còn sự kiện| epoch
        travel -->|Kết thúc và giao đủ| score["Log score, independent audit, J"]
    end
    score --> results
    results --> cycle{"Còn member hoặc generation?"}
    cycle -->|Còn member| lookup
    cycle -->|Còn generation| breed["Elite, tournament, crossover, mutation, checkpoint RNG"]
    breed --> lookup
    cycle -->|Đến G9| pick["Khóa Best Train; r06 chọn từ shortlist Validation"]
    split --> test["Test partition riêng, evaluator và simulator"]
    pick --> test
    test --> done["Test receipt đúng cây đã khóa"]
```

Sơ đồ gộp các event travel/service xen kẽ theo SimPy. `periodic_updater` dừng theo lifecycle đơn, trong khi vòng runner tiếp tục tới khi hết event. `step_simulation_event:255–266` kiểm wall và horizon; horizon run chính 604.800 giây mô phỏng, wall rollout 3.600 giây, guard runner 3.660 và decision supervisor 600 theo config.

## Cá thể, cây thật, terminal và phân bố

Một cá thể là một `Node` root, cả cây trả một scalar. `@dataclass(frozen=True) Node(op:str,value:object,args:tuple)`. Lá serialize `{"feature":name}` hoặc `{"const":value}`; nút toán tử `{"op":sym,"args":[left,right]}`, thứ tự nhánh có ý nghĩa. `save_tree:109–117` ghi JSON `dpdp-gp-tree-v1` có AST, expression, SHA-256 của JSON canonical ASCII với keys sorted/separators compact, primitives, feature name/unit, policy số, limits, nodes, depth và training metadata. `load_tree:121–135` đối chiếu schema, ngữ nghĩa feature/operator, shape và hash. `NEW/dpdp_gp.py:13–17,29–135`.

Function Set chính xác `{+, -, *, /}`; tất cả arity 2. Phép chia là protected division, tử nếu |mẫu|≤1e−9. Tất cả feature và phép toán hữu hạn qua clip ±1e12, nonfinite invalid. Terminal Set dữ liệu chính xác `{delta_distance_km, delta_tardiness_seconds, delta_waiting_seconds, new_order_slack_seconds, min_residual_capacity}`. Thêm lá const hữu hạn int/float, cấm bool, |const|≤1e12, không children. ERC ngẫu nhiên khi đến một lá: 80% chọn đều feature, 20% `round(uniform(-2,2),3)`; không tối ưu const riêng. `NEW/dpdp_gp.py:54–81,138–191`; `NEW/dpdp_insertion.py:18–22`.

Initial population Pop100 dùng ramped Full/Grow luân phiên theo vòng target depths 2,3,4, baseline G0 đã khóa 50 Full/50 Grow. Full có đủ nhánh đến target, Grow có xác suất dừng 0,35 khi còn budget. `NEW/gp_dpdp_100_feasibility.py:122–154 initial_population` điều phối lịch, thử tối đa 100 lần để đạt đúng target depth và fallback sang Full; `NEW/gp_dpdp_100_pop100_train75_runner.py:466–505 save_g0` ghi duplicate nếu có, không ép uniqueness. G0 chiến dịch thực tế có 100 hash khác nhau; `NEW/dpdp_gp.py:186–191 random_tree`. Helper thư viện `initial_population:243–250` cho workflow nhỏ có hai cây seed tay rồi xen Full/Grow, không phải G0 đã ghim w16.

- **Cá thể** là AST/hash và metadata. **Priority rule** là ánh xạ số học cố định mà AST triển khai trên vector của candidate.
- **Một quyết định điều phối** là gán nhóm vào xe và chèn P/D ở một epoch từ snapshot xác định, hoặc để group pending khi không có candidate khả thi.
- **Lời giải tuyến đường hoàn chỉnh** là toàn bộ kế hoạch/chuỗi thực hiện thu được khi chạy policy trong simulator. AST mã hóa heuristic xây dựng lời giải, mỗi split/state có thể cho route khác.

## Ba cây đã được đánh giá

Trong biểu thức và sơ đồ, D=delta_distance_km, T=delta_tardiness_seconds, W=delta_waiting_seconds, S=new_order_slack_seconds, C=min_residual_capacity. Chỉ số member từ 0. Ghi Validation20 chỉ khi thấy receipt ghim NEW đúng hash; dấu — là chưa có điểm phù hợp. Test J thuộc run ghi trong mỗi mục.

### Tốt nhất G0 theo Train55

- Run A1, G0/M26, ID rollout Train official_g0_m26_train.
- SHA-256 a53fb4f861e6649c55fb46e42c6467a352b4270695b4c10b1e31cdb444033656. Depth 4, nodes 31. Terminal D=1, T=2, W=2, S=4, C=6, const=1. Function +=5, -=5, *=2, /=3.
- Train J **80939.26222222222222222222222**, Validation J **1078332.877777777777777777778 (V005, NEW Validation20)**, Test J **—**.
- Nguồn model và Train receipt: `ablation_instance9_matrix_parallel/runs/w16/A1/trees/g0_m26.json` và `ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/a53fb4f861e6649c55fb46e42c6467a352b4270695b4c10b1e31cdb444033656/rollout_summary.json`.

```json
{"args":[{"args":[{"args":[{"args":[{"const":1.797},{"feature":"delta_tardiness_seconds"}],"op":"-"},{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"-"},{"args":[{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"/"},{"args":[{"feature":"min_residual_capacity"},{"feature":"delta_distance_km"}],"op":"/"}],"op":"-"}],"op":"+"},{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"min_residual_capacity"}],"op":"*"},{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"-"},{"args":[{"args":[{"feature":"delta_waiting_seconds"},{"feature":"new_order_slack_seconds"}],"op":"*"},{"args":[{"feature":"delta_waiting_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"/"}],"op":"-"}],"op":"+"}
```

Biểu thức với phép chia bảo vệ và clip tại từng bước: `((((1.797 - T) - (S + C)) + ((S / C) - (C / D))) + (((T * C) - (S + C)) - ((W * S) / (W + C))))`.

```mermaid
flowchart TD
    n0["+"]
    n1["+"]
    n2["-"]
    n3["-"]
    n4["1.797"]
    n5["T"]
    n6["+"]
    n7["S"]
    n8["C"]
    n9["-"]
    n10["/"]
    n11["S"]
    n12["C"]
    n13["/"]
    n14["C"]
    n15["D"]
    n16["-"]
    n17["-"]
    n18["*"]
    n19["T"]
    n20["C"]
    n21["+"]
    n22["S"]
    n23["C"]
    n24["/"]
    n25["*"]
    n26["W"]
    n27["S"]
    n28["+"]
    n29["W"]
    n30["C"]
    n0 -->|L| n1
    n1 -->|L| n2
    n2 -->|L| n3
    n3 -->|L| n4
    n3 -->|R| n5
    n2 -->|R| n6
    n6 -->|L| n7
    n6 -->|R| n8
    n1 -->|R| n9
    n9 -->|L| n10
    n10 -->|L| n11
    n10 -->|R| n12
    n9 -->|R| n13
    n13 -->|L| n14
    n13 -->|R| n15
    n0 -->|R| n16
    n16 -->|L| n17
    n17 -->|L| n18
    n18 -->|L| n19
    n18 -->|R| n20
    n17 -->|R| n21
    n21 -->|L| n22
    n21 -->|R| n23
    n16 -->|R| n24
    n24 -->|L| n25
    n25 -->|L| n26
    n25 -->|R| n27
    n24 -->|R| n28
    n28 -->|L| n29
    n28 -->|R| n30
```

### Tốt nhất sau tiến hóa trong A1

- Run A1, G8/M5, ID rollout Train official_g8_m05_train.
- SHA-256 47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef. Depth 5, nodes 23. Terminal D=1, T=5, W=1, S=2, C=2, const=1. Function +=3, -=5, *=2, /=1.
- Train J **42994.74888888888888888888889**, Validation J **14190.61555555555555555555556 (V002, NEW Validation20)**, Test J **72.72**.
- Nguồn model và Train receipt: `ablation_instance9_matrix_parallel/runs/w16/A1/trees/evolved_g08_m05_47747697604f.json` và `ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef/rollout_summary.json`.

```json
{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"delta_tardiness_seconds"}],"op":"*"},{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"-"},{"args":[{"args":[{"feature":"new_order_slack_seconds"},{"args":[{"const":0.783},{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"delta_tardiness_seconds"}],"op":"+"}],"op":"-"}],"op":"+"},{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"delta_waiting_seconds"}],"op":"-"},{"feature":"min_residual_capacity"}],"op":"*"},{"feature":"delta_distance_km"}],"op":"-"}],"op":"/"}],"op":"-"}
```

Biểu thức với phép chia bảo vệ và clip tại từng bước: `(((T * T) - (S + C)) - ((S + (0.783 - (T + T))) / (((T - W) * C) - D)))`.

```mermaid
flowchart TD
    n0["-"]
    n1["-"]
    n2["*"]
    n3["T"]
    n4["T"]
    n5["+"]
    n6["S"]
    n7["C"]
    n8["/"]
    n9["+"]
    n10["S"]
    n11["-"]
    n12["0.783"]
    n13["+"]
    n14["T"]
    n15["T"]
    n16["-"]
    n17["*"]
    n18["-"]
    n19["T"]
    n20["W"]
    n21["C"]
    n22["D"]
    n0 -->|L| n1
    n1 -->|L| n2
    n2 -->|L| n3
    n2 -->|R| n4
    n1 -->|R| n5
    n5 -->|L| n6
    n5 -->|R| n7
    n0 -->|R| n8
    n8 -->|L| n9
    n9 -->|L| n10
    n9 -->|R| n11
    n11 -->|L| n12
    n11 -->|R| n13
    n13 -->|L| n14
    n13 -->|R| n15
    n8 -->|R| n16
    n16 -->|L| n17
    n17 -->|L| n18
    n18 -->|L| n19
    n18 -->|R| n20
    n17 -->|R| n21
    n16 -->|R| n22
```

```json
{"args":[{"feature":"delta_tardiness_seconds"},{"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"args":[{"feature":"delta_distance_km"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"+"},{"args":[{"feature":"delta_distance_km"},{"args":[{"feature":"delta_distance_km"},{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"const":0.157}],"op":"+"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"/"}],"op":"-"}],"op":"-"},{"feature":"new_order_slack_seconds"}],"op":"/"}],"op":"+"}
```

Biểu thức với phép chia bảo vệ và clip tại từng bước: `(T + (((T + (D + C)) - (D - (D / ((T + 0.157) + C)))) / S))`.

```mermaid
flowchart TD
    n0["+"]
    n1["T"]
    n2["/"]
    n3["-"]
    n4["+"]
    n5["T"]
    n6["+"]
    n7["D"]
    n8["C"]
    n9["-"]
    n10["D"]
    n11["/"]
    n12["D"]
    n13["+"]
    n14["+"]
    n15["T"]
    n16["0.157"]
    n17["C"]
    n18["S"]
    n0 -->|L| n1
    n0 -->|R| n2
    n2 -->|L| n3
    n3 -->|L| n4
    n4 -->|L| n5
    n4 -->|R| n6
    n6 -->|L| n7
    n6 -->|R| n8
    n3 -->|R| n9
    n9 -->|L| n10
    n9 -->|R| n11
    n11 -->|L| n12
    n11 -->|R| n13
    n13 -->|L| n14
    n14 -->|L| n15
    n14 -->|R| n16
    n13 -->|R| n17
    n2 -->|R| n18
```

## Terminal Set thực tế và phân bố

| Tên terminal | Công thức | Đơn vị | Miền và trạng thái |
|---|---|---|---|
| delta_distance_km | D_after−D_before | km | Có thể âm, 0 hoặc dương; không bound cố định qua mọi instance; ví dụ một giá trị âm rất nhỏ do float candidate/toàn fleet, dynamic; Q cũ và thử, ma trận OD |
| delta_tardiness_seconds | Σ_o max(0, latest_after(o)−due_o)−Σ_o max(0, latest_before(o)−due_o) | giây | Âm/0/dương theo sai khác lịch; không cap cố định trước TreeRanker candidate/toàn fleet, dynamic; admitted set, lịch và deadline |
| delta_waiting_seconds | Σ(start−arrival)_after−Σ(start−arrival)_before | xe·giây | Âm/0/dương theo dock queue; không cap cố định trước TreeRanker candidate/toàn fleet, dynamic; port, arrivals, service |
| new_order_slack_seconds | due_g−max arrival delivery của các item admitted thuộc order g, gồm group mới | giây | Âm khi muộn, 0 khi đúng hạn; upper bound phụ thuộc due/snapshot candidate/đơn, dynamic, due tĩnh, completion động |
| min_residual_capacity | min_k(Q_v−Σ_i quantity_i trên stack_k) | pallet chuẩn | [0,Q_v] về toán học trên feasible; floating-point có thể sai số gần 0 candidate/xe, dynamic; initial/current/future stack và capacity |

Cả năm được tính sau feasibility. D/T/W là difference trước và sau trên toàn đội; S theo đơn; C theo xe được thử. Có thêm const/ERC là lá, không phải feature thứ sáu. Số xe, ID xe, index chèn, giờ hệ thống, ID đơn không là terminal. Evaluator dùng raw float có clip và reject nonfinite, không normalize. Nguồn `ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py:18–22,174–226,245–250` và `ablation_instance9_e1/e0_isolated/NEW/dpdp_gp.py:13–17,146–182`.

Thống kê từ **R001/V001 Validation20**, một policy và một rollout chẩn đoán, không lặp dữ liệu qua các case/đối chiếu. 21 group có 561 candidates examined, 292 feasible có đủ features và 269 rejected không sinh feature. SD mẫu số N. Percentile tuyến tính tại (N−1)p, số 0 so chính xác, đo NaN/Inf riêng. Đơn vị và source đầy đủ trong CSV giao kèm. Nguồn `dvrpsim/evolution_analysis_20261201/E2_5/evidence/R001/captured_candidates.jsonl.gz`.

| Terminal | Min | Max | Mean | Median | SD | P1 | P5 | P95 | P99 | Zero | NaN | Inf |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D | -7.105427358e-15 | 82.8 | 17.61952055 | 14.55 | 21.2566427 | 0 | 0.21 | 75.5 | 82.109 | 3.42% | 0.00% | 0.00% |
| T | 0 | 47315 | 6256.493151 | 2179 | 9356.703081 | 0 | 0 | 25442 | 41931.83 | 41.78% | 0.00% | 0.00% |
| W | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 100.00% | 0.00% | 0.00% |
| S | -20681 | 11981 | 1605.537671 | 3719 | 6908.501975 | -18929.96 | -10576.5 | 10077.9 | 11581.48 | 0.34% | 0.00% | 0.00% |
| C | 0 | 14.75 | 9.178938356 | 13 | 5.993064762 | 0 | 0 | 14.5 | 14.75 | 28.42% | 0.00% | 0.00% |

Spearman average rank cho ties theo pairs hữu hạn. Waiting hằng 0 trong mẫu nên tương quan không xác định; fixture E0 riêng có waiting dương, do đó kết quả R001 không đủ để loại terminal khỏi search.

| Spearman | D | T | W | S | C |
|---|---|---|---|---|---|
| D | 1.0000 | 0.4164 | — | -0.3589 | -0.0916 |
| T | 0.4164 | 1.0000 | — | -0.7328 | -0.6413 |
| W | — | — | — | — | — |
| S | -0.3589 | -0.7328 | — | 1.0000 | 0.6317 |
| C | -0.0916 | -0.6413 | — | 0.6317 | 1.0000 |

## Quy tắc routing và sequencing

GP dùng một cây xếp hạng trên từng candidate (xe, vị trí pickup, vị trí delivery). Vì khóa argmin chứa cả ba, cây tác động đồng thời vehicle assignment và vị trí nhóm mới so với các visit đã có. Nó không có hai đầu ra độc lập, không chọn nhà máy pickup/delivery, không sắp lại thứ tự nhóm EDD hay thứ tự item bên trong nhóm. Simulator thực thi đường đã công bố, xử lý lịch và dock. `dpdp_insertion.py:37–67 split_observed_orders, :245–311 extract_features/candidates, :325–420 InsertionPolicy.decide` và `dpdp_gp.py:146 TreeRanker.__call__` trong NEW.

| Quyết định | Chủ thể |
|---|---|
| Nhóm theo original ID; sớm hạn trước, hòa theo release rồi ID | Heuristic `split_observed_orders:37–67` |
| Sort item theo quantity giảm dần, hòa ID, next-fit với capacity xe đầu trong fleet đồng nhất | Heuristic; item không chia nhỏ, nhất quán OD/due/release |
| Tập xe và insertion pairs | Heuristic `candidates:254–311` xét mọi xe sorted lexicographic |
| Chọn xe và thứ tự tương đối của pickup/delivery mới | Cây xếp score, policy lấy argmin lexicographic |
| Neo current, destination/ETA; giữ thứ tự tương đối visit cũ | Generator và guard |
| Travel, LIFO vật lý, thứ tự dock, service, cập nhật delivery timestamp | Simulator `DPDPVehicle` và `Vehicle` |

### Thuật toán

```text
snapshot := observe(đơn đã release, fleet, kế hoạch hiện tại)
A := delivered ∪ carrying ∪ item xuất hiện trong plans
validate(plans, A); baseline := forecast_metrics(plans,A)
for group in EDD/release/ID, tiếp đến group next-fit:
    if toàn bộ group đã admitted: continue
    if chỉ một phần admitted: invalid
    for v in sorted(fleet):
        Q := future(plans[v]); m := len(Q)
        s := 1 nếu destination đã thông báo, ngược lại 0
        for p = s,...,m:
            P := Q[:p] + pickup + Q[p:]
            for d = p+1,...,m+1:
                thử P[:d] + delivery + P[d:] trên xe v
                delivery item list là reverse(pickup item list)
                kiểm khả thi whole-fleet với A ∪ group
                nếu fail LIFO/capacity của đúng xe ở future_index < d:
                    bỏ các d tiếp theo cho cùng p đã có prefix lỗi
                nếu feasible: forecast, tính x, so (GP(x),v,p,d)
    nếu có winner: plans và baseline := winner, A := A ∪ group
    nếu không: defer; giữ order mở để thử epoch sau
validate(plans,A); trả future visits và status accepted cần thiết
```

Với `r_v=m_v−s_v+1`, số slot lý thuyết của xe là `r_v(r_v+1)/2`. Sau trial feasibility, chọn `argmin_{(v,p,d)∈F_g}(f_tree(x),v,p,d)`. Python tuple so ID dạng chuỗi, rồi pickup/delivery index tăng. Đồng score chính xác theo float dùng tie key, không ngưỡng epsilon tie. Epsilon chỉ thuộc phép chia GP. Những lần skip prefix vẫn tăng examined/rejected. Pickup và delivery là visit riêng kể cả cùng factory; hai lần visit vẫn tính docking. GP có defer khi thiếu candidate, không có hành động reject hay defer do GP tự chấm. Partial assignment của một nhóm canonical làm lỗi. `dpdp_insertion.py:262–311, :325–411`.

Contract v3 phân biệt pending, tentative, committed, delivered. Nó cho phép dịch chuyển công việc unpicked theo policy phù hợp nếu vẫn thỏa các invariant, nhưng GP insertion hiện giữ assignment và thứ tự visit cũ. Khóa current service, destination nhà máy/ETA và hàng đã cam kết không thể bị bỏ. `dpdp_contract.py:44 plans_from_raw, ExecutionCommitment.record:94–158`; `dpdp_feasibility.py:119–277 _validate`. Công việc được accept sau khi ghép tuyến, còn việc thực thi và cập nhật stack thuộc simulator.

## Scoring, ràng buộc, audit và ví dụ candidate ranking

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

## Toán tử trên route và cây

## Tuyến DPDP

GP pipeline có pair insertion. Đầu vào là snapshot, group pending và mọi future route. Từ `Q` trên xe v, phép chèn cho `Q[:p] · P · Q[p:d−1] · D · Q[d−1:]`. Current và destination đã khóa không bị thay, thứ tự tương đối visit cũ được giữ. Candidate phải qua whole-fleet validator; forecast tính lịch rồi cây chỉ xếp hạng. Số insertion pair là O(Σ_v(m_v+1)^2) cho một group, mỗi pair còn có route copy, kiểm toàn fleet, heap lịch và O(nodes) tính cây với candidate feasible. Không suy từ số vị trí chèn ra toàn bộ chi phí. Detailed trước/sau của hai move đã thực thi ở ví dụ T1. `NEW/dpdp_insertion.py:254–311, :325–420`.

| Operator baseline VNSME | Tác động lên route, điều kiện và nguồn |
|---|---|
| Insertion | `dispatchNewOrdersWithImproveCI:3255` / `dispatchNewOrdersWithCI:3593` chèn cặp P/D vào tuyến để tối ưu chi phí khi feasible; `dispatchOrder2Best:1411` chọn tuyến/vị trí chèn bằng chi phí Java. |
| Pair exchange/swap | `interCoupleExchange:1070–1251` lấy hai cặp pickup–delivery từ các tuyến, thử đổi cặp sang tuyến kia, chọn kết quả chi phí cải thiện. Ví dụ sơ đồ `R_a[…P_i…D_i…],R_b[…P_j…D_j…] → R_a[…P_j…D_j…],R_b[…P_i…D_i…]`; vị trí thực tế theo search. |
| Block exchange | `blockExchange:862–1069` thử đổi block route giữa xe, nhận move cải thiện và feasible. |
| Relocate | `blockRelocate:743–861` tách block từ một tuyến, gắn vào tuyến đích; `multiPDGroupRelocate:1252–1389` chuyển nhiều nhóm PD và thử chèn lại. |
| 2-opt/reordering | `improveCIPathBy2Opt:336–477` và `Reverse:546–696` biến đổi đoạn thứ tự trong tuyến có cặp PD, kiểm cấu trúc thay vì đảo mù mọi khách. |
| Removal/re-insertion | `redispatchProcess:176–265` sao lưu route, bỏ cặp mutable từ sau destination nếu có, re-dispatch, hoàn nguyên khi cost không cải thiện đủ 0,01; conditional caller trong `main:105–150`. |
| Hợp visit / search tùy nhánh | `MergeNode:3222–3254` gộp cùng factory ở baseline; `randomLocalSearch:1887` và `randomLocalSearchWithRelocateBlock:1979` có mã; không dùng sự hiện diện của hàm để suy đã được gọi trong campaign GP. |

Các hàm Java dẫn trên cùng đường dẫn `dvrpsim/third_party/vnsme/original/main_algorithm.java`. `variableNeighbourhoodSearch:267–334` gọi exchange, relocate và 2-opt theo vòng và search budget. `isFeasible:4139–4208` duyệt stack LIFO/capacity; adapter `dvrpsim/src/baselines/vnsme.py:284–end VNSMEPolicy`, Python guard và audit kiểm output phía simulator. Độ phức tạp toàn search Java phụ thuộc cấu trúc khối, candidate/cost loops, và mức dừng theo thời gian; chưa định lượng Big-O chặt cho các neighborhood trong audit. Không có evidence relocate/swap/exchange/2-opt/removal như move của GP policy. File `dvrpsim/dpdp_relocation.py:11 Relocation` xử lý đường dẫn artifact lịch sử, tên module không chỉ route move.

## Cây GP

Rank pool theo `(J, nodes, canonical AST)`; tournament size 3 có hoàn lại, mỗi draw lấy min. 1 elite theo vị trí. Mỗi vị trí còn lại chọn parent1, rút crossover, nếu gọi chọn parent2 bằng tournament khác. Crossover một con, chọn đều đường đến node trong mỗi cây gồm root, thay subtree receiver bằng subtree donor. Mỗi lần thử kiểm cap, tối đa 10 lần, hết lượt trả parent1. Sau đó rút mutation; chọn đều path trên cây đầu vào, thay bằng cây Grow có budget `min(2,max_depth−path_length)`; tối đa 10, hết lượt trả cây đầu vào (có thể đã crossover). Reproduction là copy khi cả hai cờ false. Accepted nhưng hash y nguyên vẫn có thể xảy ra. Không có reject duplicate offspring; hash/cache loại công chạy lặp và final selection dedup theo hash. `NEW/dpdp_gp.py:195–272`; `NEW/gp_dpdp_100_pop100_runner.py:609–667`.

Ví dụ A1 G7/M74 → G8/M5, mutation-only, subtree path `(0,0,1)`: `{"feature":"min_residual_capacity"} → {"feature":"delta_tardiness_seconds"}`. Trong biểu thức cha, nhánh trái chứa `T×C`; cây con chứa `T×T`, nhánh chia giữ nguyên. Nguồn `ablation_instance9_matrix_parallel/runs/w16/A1/official_training/breeding_g7_to_g8.json` mục `lineage_events[5]`, `dvrpsim/evolution_analysis_20261201/E2_3/A1_G8_M5_MUTATION_ANALYSIS.md` và `E2_4/A1_G8_M5_PARENT_CHILD_COMPARISON.md`. Cây con, hash cha và tác động trên candidate T1 có trong báo cáo này và handover. Branch reproduction/elite có thể bảo toàn AST dù có nhiều vị trí cùng hash.

## Số liệu lai ghép, diversity và cải thiện

Tất cả A1–C2 dùng Pop100, 10 thế hệ **được đánh giá** G0–G9, 9 transitions, tournament 3 có hoàn lại, 1 elite, GP seed 42 và simulator seed 0. Probabilities lần lượt crossover 0,8 và mutation 0,3. Cả hai có thể áp dụng trong một slot; copy thuần có xác suất danh nghĩa (1−0,8)(1−0,3)=0,14 trên slot không elite; 0,56 chỉ crossover, 0,24 cả hai, 0,06 chỉ mutation. RNG mutation được lấy sau những draw/attempt của crossover. `NEW/gp_dpdp_100_pop100_runner.py:609–667 breed_with_trace` và các `experiment_config.json`.

E2.3 replay thuần breeding đã có sẵn, không tiến hành lại trong audit này. 54 transitions có 100 offspring hashes và AST khớp mỗi transition, RNG after khớp toàn bộ. Trong 5.400 vị trí con, 54 elite và 733 reproduction, 2.947 crossover-only, 312 mutation-only, 1.354 combined. Vì vậy crossover gọi ở 4.301/5.346 slot không elite (80,45%), mutation gọi ở 1.666/5.346 (31,16%). 4.060/4.301 (94,40%) lời gọi crossover trả genotype khác đầu vào ngay sau crossover, tương ứng 75,94% slot có variation. Tổng change cuối so với parent1 là 2.788 crossover-only + 298 mutation-only + 1.349 combined = 4.435 vị trí; trường hợp combined không gán toàn bộ hiệu ứng cuối cho riêng operator. Crossover thử 4.629 lần, 328 bị loại (327 depth, 1 nodes theo classification replay), đủ 4.301 có lần accepted, 241 accepted giữ hash. Mutation có 1.612 lần accepted thực sự đổi hash, 54 không đổi. Fallback cả hai = 0 trong replay đã lưu. `dvrpsim/evolution_analysis_20261201/E2_3/OPERATOR_EFFECTIVENESS.csv`, `REPLAY_TRANSITIONS.csv`; E2.2 `OPERATOR_STATISTICS.csv`.

Tốc độ cải thiện dưới đây là ΔJ theo generation, lấy raw J trên cùng split. Mean có thể tăng khi best giảm. Max/mean nodes tăng mạnh ở một số run, phù hợp dấu hiệu bloat nhưng chưa tách các subtree trung tính. Duplicate position là `100−unique hash`; cache hit tính cả lặp lại qua generation, có mẫu số 1.000 requests. Một run/seed và một mức p không xác lập crossover cao hay thấp là tốt. Thiết kế tiếp theo giữ cùng G0/dataset/evaluator và đổi crossover theo các mức đăng ký trước, với lặp seed, ngân sách và metric cùng định nghĩa.

| Run | Operator | Yêu cầu | Có thử hợp lệ | Hợp lệ đổi hash | Hash giữ nguyên | Lượt thử | Lượt bị loại | Lỗi depth | Lỗi nodes | Fallback | Đổi hash / yêu cầu |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | crossover | 719 | 719 | 677 | 42 | 841 | 122 | 122 | 0 | 0 | 94.16% |
| A1 | mutation | 267 | 267 | 259 | 8 | 267 | 0 | 0 | 0 | 0 | 97.00% |
| A2 | crossover | 712 | 712 | 666 | 46 | 827 | 115 | 115 | 0 | 0 | 93.54% |
| A2 | mutation | 244 | 244 | 237 | 7 | 244 | 0 | 0 | 0 | 0 | 97.13% |
| C1 | crossover | 726 | 726 | 694 | 32 | 746 | 20 | 20 | 0 | 0 | 95.59% |
| C1 | mutation | 297 | 297 | 283 | 14 | 297 | 0 | 0 | 0 | 0 | 95.29% |
| C2 | crossover | 709 | 709 | 665 | 44 | 734 | 25 | 25 | 0 | 0 | 93.79% |
| C2 | mutation | 282 | 282 | 276 | 6 | 282 | 0 | 0 | 0 | 0 | 97.87% |
| Tất cả | crossover | 4301 | 4301 | 4060 | 241 | 4629 | 328 | 327 | 1 | 0 | 94.40% |
| Tất cả | mutation | 1666 | 1666 | 1612 | 54 | 1666 | 0 | 0 | 0 | 0 | 96.76% |

| Run | Unique thấp nhất | Unique G9 | Mean nodes G0 | Mean nodes G9 | Mean J G0 | Mean J G9 |
|---|---|---|---|---|---|---|
| A1 | 94 | 95 | 14.50 | 22.62 | 15,589,381.45 | 3,397,021.66 |
| A2 | 94 | 95 | 14.50 | 14.68 | 28,982,443.52 | 5,441,881.82 |
| C1 | 93 | 99 | 14.50 | 33.06 | 15,589,381.45 | 2,331,154.22 |
| C2 | 91 | 95 | 14.50 | 22.08 | 28,982,443.52 | 6,581,729.68 |


## Đổi thang đo

## Chỉ đổi terminal trước khi chấm cây

Giữ cùng snapshot, generator, validator vật lý và scorer. Với `x'_i=a_i x_i`, priority có thể đổi và chọn route khác, khiến trajectory và J thực hiện khác. Tập feasible của snapshot cố định giữ nguyên. Khi policy đã chọn khác, snapshot tiếp theo, tập candidate và landscape theo genotype có thể đổi. Phút/giờ dùng 1/60 hay 1/3600, km→m dùng 1000, pallet→tỷ lệ `C/Q_v`. Chuẩn hóa tuyến tính theo mean/std còn có phần dịch, clipping ngoại lai là phép phi tuyến. Mean/std hoặc min/max phải fit từ Train, có rule cho feature phương sai 0, freeze cho Validation/Test nếu dùng nghiên cứu.

Một phép đổi bảo toàn ranking nếu trên miền đang xét tồn tại một hàm tăng nghiêm ngặt chung `f(x')=g(f(x))`, ties cũng giữ và tie key không thay. Phép cộng/trừ giữa các feature có hệ số scale khác nhau làm thay trade-off, phép nhân kết hợp các hệ số của từng nhánh, phép chia có thể triệt hệ số nhau khi không cắt nhánh. Hằng raw không tự đổi. Nếu cùng chiều kích/luật scale và toàn cây đồng nhất bậc k, scale chung dương có thể nhân score với một hệ số dương trong miền chưa clip/bảo vệ. Bộ primitive hiện cho phép cộng km với giây, hay giây² với pallet. Các biểu thức vẫn có nghĩa số học nhưng không bảo đảm đồng nhất đơn vị. Điều kiện `abs(denominator)≤1e−9` và clip `±1e12` là ngưỡng raw; scale đổi có thể chuyển nhánh hoặc tạo tie mới, khuếch đại near-zero/round-off. `NEW/dpdp_gp.py:16–17,146–182`.

### Hai phép tính trên cây đã đánh giá

- **Bảo toàn trên miền con quan sát được.** A1 G0/M0 (Train J 142.068,266666…), hash `9cc61c31f89b7b777ad4c19d2953599c8d07d5973f4ef3f7446e82d76ad89795`, cây `((T+D)+(D+T))`. Trên nhóm đầu R001, 5 candidate có T=0. Đổi riêng D km→m cho `f'=1000 f` trong miền này, các score/giá trị trung gian dưới cap. Ví dụ D 15,1 vs 51,8 km cho 30,2 vs 103,6, thành 30.200 vs 103.600. Tie key như cũ. Cây vẫn nhạy khi T khác 0. `ablation_instance9_matrix_parallel/runs/w16/A1/trees/g0_m00.json`; `E2_5/evidence/R001/captured_candidates.jsonl.gz`.
- **Đổi top-1 tại chính snapshot T1 đã lưu.** A1 G8/M5 có `T² − (S+C) − pdiv(S+0.783−(T+T), (T−W)C−D)` với thứ tự AST trong báo cáo cây. Đổi đồng thời T/W/S giây→giờ, giữ D,C và const. Chấm offline 12 candidate; top-1 chuyển từ V_1:1:2 sang V_4:1:2. Đây là đổi input của cây trên cùng dữ liệu đã lưu, không phải kết quả rollout hoặc retraining.

## Đổi nhất quán toàn hệ thống

Nếu chỉ đổi biểu diễn vật lý, giữ nguyên semantics bằng cách chuyển cùng release/deadline, travel, service (kể cả s/pallet), horizon mô phỏng, slot 600 s, ETA/dock, floors/precision và ràng buộc tải. Wall timeout vẫn là thời gian thực, không đổi theo đơn vị mô phỏng. Giữ tương đương J bằng cách quy km và giây về canonical trước scorer, hoặc với đơn vị mới `t'=a_t t_seconds` và `d'=a_d d_km` dùng `J = D'_total/(a_d N)+10000 L'/(3600 a_t)`. Nếu dùng C/Q, với fleet capacity đồng nhất đó là scale dương chung; toàn hệ thống phải đổi quantity/capacity và nghịch đảo hệ số service theo lượng. Với capacity khác nhau, normalization theo xe có thể đổi thứ tự ngay cả luật chỉ dùng C.

Giữ cùng priority/trajectory ngay cả khi đổi đơn vị vật lý bằng cách khôi phục x canonical trước cây và bảo toàn precision/tie/threshold. Nếu đưa trực tiếp x' vào cây cũ thì ranking có thể đổi như bảng dưới, dù feasibility và công thức J có biểu diễn tương đương về toán học. Dịch đơn vị đúng còn cần đồng nhất parser/log và guard OD, nên sửa một hằng số riêng lẻ không đủ. `dpdp_problemdata.py:8–106`; `dpdp_main.py:112–167`; `verify_dpdp_score.py:83–108`.

Huấn luyện lại dưới thang mới có thể tìm cây với cấu trúc/const khác, nhưng quy mô ERC, giới hạn depth/nodes, guard chia, clip và sampling khiến search space hiệu dụng đổi. Hồ sơ hiện chỉ có chẩn đoán độ lớn terminal và đảo hạng trên trace, chưa có đối chứng train lại theo các thang đo hay bằng chứng generalization.

| Ứng viên | Score gốc | Score với T/W/S theo giờ |
|---|---|---|
| V_1:1:2 | -5,076.989000000 | -12.396222222 |
| V_4:1:2 | -4,564.485652174 | -12.924239130 |
| V_2:3:4 | 44,298,552.228749998 | -0.351207639 |

## Bằng chứng quan trọng và ranh giới kết luận


## Kiểm kê scope thực nghiệm

| Experiment | Run ID | Kết quả | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| Ma trận Train size/depth/nodes | A1 | Train J=42994.74888888888888888888889; Test J=72.72; Test trễ 0 s | VERIFIED | ablation_instance9_matrix_parallel/runs/w16/A1/official_training/training_result.json \| ablation_instance9_matrix_parallel/runs/w16/A1/official_training/resume_checkpoint.json |
| Ma trận Train size/depth/nodes | A2 | Train J=347821.1666666666666666666667; Test J=7049.964444444444444444444444; Test trễ 2509.0 s | VERIFIED | ablation_instance9_matrix_parallel/runs/w16/A2/official_training/training_result.json \| ablation_instance9_matrix_parallel/runs/w16/A2/official_training/resume_checkpoint.json |
| Ma trận Train size/depth/nodes | C1 | Train J=51594.55555555555555555555556; Test J=4057.897777777777777777777778; Test trễ 1432.0 s | VERIFIED | ablation_instance9_matrix_parallel/runs/w16/C1/official_training/training_result.json \| ablation_instance9_matrix_parallel/runs/w16/C1/official_training/resume_checkpoint.json |
| Ma trận · historical reuse | C2 / dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05 | Train J=340793.5711111111111111111111; Test J=14151.75777777777777777777778; Test trễ 5068.0 s | VERIFIED | dvrpsim/gp_runs/dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05/official_training/training_result.json \| dvrpsim/gp_runs/dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05/official_training/resume_checkpoint.json |
| Training temporal lịch sử | dpdp_100_orders_pop100_g10_seed42_r06 | Checkpoint COMPLETE; Test J=72.72 | COMPLETED | dvrpsim/gp_runs/dpdp_100_orders_pop100_g10_seed42_r06/official_training/training_result.json \| dvrpsim/gp_runs/dpdp_100_orders_pop100_g10_seed42_r06/experiment_config.json |
| Training temporal lịch sử | dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05 | Checkpoint COMPLETE; Test J=14151.75777777777777777777778 | COMPLETED | dvrpsim/gp_runs/dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05/official_training/training_result.json \| dvrpsim/gp_runs/dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05/experiment_config.json |
| Training temporal lịch sử | dpdp_100_orders_pop10_feasibility_seed42_r01 | Checkpoint COMPLETE; Test J=9765.888888888888888888888889 | COMPLETED | dvrpsim/gp_runs/dpdp_100_orders_pop10_feasibility_seed42_r01/official_training/training_result.json \| dvrpsim/gp_runs/dpdp_100_orders_pop10_feasibility_seed42_r01/experiment_config.json |
| Training temporal lịch sử | dpdp_100_orders_pop50_g10_seed42_r05 | Checkpoint COMPLETE; Test J=6793.302222222222222222222222 | COMPLETED | dvrpsim/gp_runs/dpdp_100_orders_pop50_g10_seed42_r05/official_training/training_result.json \| dvrpsim/gp_runs/dpdp_100_orders_pop50_g10_seed42_r05/experiment_config.json |
| Training temporal lịch sử | dpdp_instance10_pop100_train75_no_validation_depth8_seed42_r02 | Checkpoint COMPLETE; Test J=77292.49333333333333333333333 | COMPLETED | dvrpsim/gp_runs/dpdp_instance10_pop100_train75_no_validation_depth8_seed42_r02/official_training/training_result.json \| dvrpsim/gp_runs/dpdp_instance10_pop100_train75_no_validation_depth8_seed42_r02/experiment_config.json |
| E0 evaluator differential | e0_pilot_20261130_v2 | 3 cặp full PASS (2 hash); 1 prefix-only; 5 fixture schedule PASS | VERIFIED | ablation_instance9_e1/E0_ROLLOUT_COMPARISON.csv \| ablation_instance9_e1/E0_DECISION_COMPARISON.csv |
| E0 launch attempt | e0_pilot_20261130 | Dừng do thiếu sidecar trước simulation | BLOCKED | ablation_instance9_e1/e0_pilot_20261130/STOP.json |
| Benchmark 22/11 | rollout_compare_20261122/measurements | Các cặp giữ J và trace trong phạm vi đo; slow 33.359→16.588 s lượt 1 | VERIFIED | rollout_compare_20261122/measurements/REPORT.md \| ablation_instance9_e1/E0_PREVIOUS_EVIDENCE_SCOPE.json |
| Pop100 G0–G2 benchmark | rollout_compare_20261122/pop100_g0_g2 | 300 positions và 268 rollout mỗi bên; hashes/J/status/cache khớp theo comparison | VERIFIED | rollout_compare_20261122/pop100_g0_g2/comparison.json |
| E1 shortlist Validation | E1.1–E1.5 / OLD r06 | Cùng hash A1-like G8/M5; Valid J 14190.6156; Test 72.72; 50 cây ρ=-0.04120407 | VERIFIED | ablation_instance9_e1/E1_SELECTION_RESULTS.csv \| ablation_instance9_e1/E1_VALIDATION_RESULTS.csv |
| Init G0 và Train size | E2.1/E2.2 | Spearman 0.9904, Kendall 0.9407, top1 M26→M8; Full/Grow là subgroup mô tả | VERIFIED | dvrpsim/evolution_analysis_20261201/E2_2/G0_RANK_COMPARISON.csv |
| Decision trace/candidate ranking | E2.5 T1–T8 | T1 29 inversions, 12 feasible; T3 thay score giữ rank trên panel | VERIFIED | dvrpsim/evolution_analysis_20261201/E2_5/COMMON_STATE_CANDIDATE_SCORES.csv.gz \| dvrpsim/evolution_analysis_20261201/E2_5/REPORT.md |
| Controlled continuation | E2.5 I001/I002 | I001 225859.54→136200.10; I002 14190.62→32680.38 | VERIFIED | dvrpsim/evolution_analysis_20261201/E2_5/COUNTERFACTUAL_RESULTS.csv |
| Ablation operator/scale tiếp theo | E2.6 | Có plan, chưa có kết quả | NOT_RUN | dvrpsim/evolution_analysis_20261201/E2_5/E2_6_PLAN.md |
| Ablation mở rộng | E6 | E6 pending | NOT_RUN | ablation_instance9_e1/E6_PENDING_ROLLOUTS.csv |
| GP vs Random Search | Instance9 RS100/RS1000; GP100/GP1000 | 112 AST chuẩn bị (100 G0 +12 sample); chưa có measured RS fitness | NOT_RUN | gp_vs_random_search_instance9/GP_VS_RANDOM_SEARCH.csv \| gp_vs_random_search_instance9/SAMPLER_PILOT_12.json |
| Independent holdout và multi-seed | Final formal / preliminary draft | NOT_RUN; dataset UNASSIGNED | NOT_RUN | gp_dpdp_final_evaluation/MULTI_SEED_RESULTS.csv \| gp_dpdp_final_evaluation/INDEPENDENT_TEST_RESULTS.csv |
| Test45 chẩn đoán | r06_best_train_test45_r01 | J 235342.1; 45 đơn/84 item; audit PASS | VERIFIED | dvrpsim/gp_runs/r06_best_train_test45_r01/rollout_summary.json |
| Fixed tree current-code | r06_best_test_current_code_20261128 | J 72.72, audit PASS | VERIFIED | dvrpsim/gp_runs/r06_best_test_current_code_20261128/comparison_result.json |
| Worker benchmark | worker_benchmark_01 | 48 completed, 1/2/4 wall 176.326/106.453/61.936 s; paired score khớp | VERIFIED | ablation_instance9_matrix_parallel/WORKER_BENCHMARK.csv \| ablation_instance9_matrix_parallel/PARALLEL_CORRECTNESS_REPORT.md |
| Worker fast lịch sử | fast_benchmark_final_20261127 | 148.492/146.888/148.043 s; matches_reference_scores=true | VERIFIED | dvrpsim/gp_runs/fast_benchmark_final_20261127/results.json |
| Pilot w16 C1 | C1 pilot | PASS 16 members; receipts và restart verified | VERIFIED | ablation_instance9_matrix_parallel/C1_PILOT_RESULT.json |
| Cleanup evidence lịch sử | storage_cleanup_20261130 | Giảm 120840949760 allocated bytes; detailed Train evidence đã mất có chủ đích | COMPLETED | dvrpsim/storage_cleanup_20261130/BEFORE_AFTER.csv \| dvrpsim/storage_cleanup_20261130/VERIFICATION.json |
| Compact Storage V1 | smoke_20261201_source_scope | Smoke 96.24% logical, 95.81% allocated theo hồ sơ | PARTIAL | dvrpsim/compact_storage_v1/TEST_RESULTS.md \| dvrpsim/compact_storage_v1/EQUIVALENCE_VERIFICATION.json |
| Development GP v3 | v3_dev_smoke_20261110_r2 | 6 new rollouts, 8 re-audit cache hits, 14 valid evaluations | COMPLETED | dvrpsim/gp_runs/v3_dev_smoke_20261110_r2/training.json |
| Development pilot v3 | gp-cv3-pilot-train02to05-s20261111 | Preflight PASS; chưa thấy result chạy theo protocol pilot | NOT_RUN | dvrpsim/gp_runs/v3_relocation_preflight_20261111_r1/pilot_preflight_final.json |
| VNSME reference | v3_reference_canonical_2_6_20261110_r1 | Canonical J 95.74/97.44/100.92/3309.5467/105.04 theo acceptance | COMPLETED | dvrpsim/vnsme_runs/v3_reference_canonical_2_6_20261110_r1/combined_reference/summary.json |
| Workflow Instance35/64 | instance35_gp_evolution / instance64_temporal | Có implementation; phạm vi audit chưa xác định cặp final run/split có provenance tương đương campaign | UNKNOWN | dvrpsim/instance35_gp_evolution.py \| dvrpsim/instance64_temporal.py |
| Legacy dataset/baseline/VNSME branches | dataset_runs, baseline_runs, migration_runs, vnsme_runs | Có nhiều campaign và reference, dùng để truy vết lịch sử | PARTIAL | dvrpsim/docs/reports/dpdp/README.md \| dvrpsim/migration_evidence/verification.json |


## Câu hỏi mở, giới hạn và việc tiếp theo

| Nhiệm vụ | Hiện trạng | Bằng chứng đã có | Thiếu | Việc tiếp | Ưu tiên |
|---|---|---|---|---|---|
| Lược đồ tổng quát | VERIFIED cho campaign | NEW runtime, manifest, code pipeline 02 | Đồ thị toàn bộ workflow legacy/prototype không cùng protocol | Dùng sơ đồ 02 cho Instance 9, giữ phạm vi | P2 |
| Biểu diễn một lời giải và terminal | VERIFIED | AST, năm feature, T1 | Không có full feature của candidate rejected | Giữ census verdict, bổ sung telemetry nếu cần | P2 |
| Routing và sequencing | VERIFIED | InsertionPolicy/candidates/route hash | Chưa có policy học hai luật độc lập | Nêu như giả thuyết riêng nếu nghiên cứu | P2 |
| Đánh giá một lời giải | VERIFIED trong các rollout lưu | Score/replay receipt, T1 features và decision | Exhaustive Train55 candidate trace và equivalence hành vi trên tie thiếu | Khoá pilot trace Train nếu cần | P1 |
| Toán tử di chuyển | VERIFIED phạm vi | GP insertion, Java VNS neighborhoods, A1 mutation | Không có full Java per-move trace cho các GP run | Đo Java riêng nếu cần đối chứng | P2 |
| Mức độ lai ghép | VERIFIED theo replay; tối ưu BLOCKED | E2.3, 54 transitions, size/duplicates/mean | Không có đối chứng crossover rate | Pre-register mức rate, nhiều seed | P1 |
| Đặc trưng và đơn vị | VERIFIED theo source và R001 | Năm dòng CSV, 292 feasible, Spearman | Rejected thiếu feature; waiting hằng 0 trong R001, không đại diện | Panel dock contention và nhiều instance | P1 |
| Thích nghi theo thang | VERIFIED toán học/chấm lại; thực nghiệm NOT_RUN | Cây thật, top-1 đổi trên snapshot T1 | Chưa có rollout/training đối chứng thay thang | Test frozen policy rồi matched retraining | P1 |

## Điều chưa xác minh và lý do

1. **P0 · Chốt dữ liệu và provenance mới.** Kiểm eligibility theo source manifest và mức độ đã quan sát của mỗi candidate dataset. Thiết kế validation riêng cho Train75 và giữ holdout chưa mở đến khi đóng model/protocol. Ghi thống nhất source hashes, dependency, dataset/split/seed, timeout, guard, cache namespace, tie key, số request và rule dừng. Giữ riêng development Validation20 và exploratory Test25 lịch sử.
2. **P1 · Làm đối chứng GP/RS có thể diễn giải.** Dùng cùng G0 ghim theo seed, cùng evaluator/domain, dừng 100 và 1.000 request. Báo cả unique hash, actual rollouts, runtime tuần tự hoặc tài nguyên giống nhau, invalid/cost và top rule được khóa trước Test. Thiết kế phụ so ngân sách wall time/rollout sẽ cần quy tắc riêng. Chỉ tái sử dụng receipt khi exact fingerprint hoặc bridge đã được chấp nhận.
3. **P1 · Crossover rate và initialization.** So sánh p_x 0/0,4/0,8 trên nhiều GP seeds, cố định mutation .3, elite 1, tournament 3, cùng budget/evaluator và G0 trong một cặp. Thí nghiệm khác thay Full/Grow riêng, match tally target depth và distribution complexity đầu, lưu call/attempt/accepted/fallback/changed-hash, diversity và validation sau các mốc đã đăng ký. Tách effect depth cap và nodes cap; bổ sung phân tích intermediate nếu muốn tách crossover và mutation.
4. **P1 · Scale và hành vi.** E2.6 đề xuất panel chấm lại frozen GP dưới s/min/h, km/m, C/Q, robust scaling fit Train. So rank, top-1, ties, guard và clipping tại cùng state, có dock congestion. Nếu được phép về sau, chạy full policy/paired retraining với protocol chuẩn hóa rõ ràng, report feasibility và J canonical. Mỗi biến đổi cấu thành treatment riêng; baseline preserve raw.
5. **P1 · Lineage và audit mới.** Giữ receipt/rank/AST cho focal mutations, sampled cap events và fitness ties, trace before/after, cùng state score và matched continuation. Đăng ký trước selection rule và không coi cùng Train J như cùng policy. Thêm held-out ngoài Train75 trước khi rút kết luận ngoài train.
6. **P2 · Evaluator, checkpoint và storage.** Với bản sẽ đo, kiểm fixed-case diff exhaustive (prune on/off), positive dock waiting, boundary cap, cache/source drift/retry, fixture crash và worker count. Đo peak logical/allocated cùng budget/durability. Bảo vệ provenance và complete evidence của nhóm finalist; ghi rõ receipt compact không đủ physical replay.

Các bước trên là thiết kế tiếp theo. Audit này chỉ đọc run hiện có và tính số liệu từ artifact đã lưu.

## Chỉ mục source và symbol

| Nguồn từ root D:/LA | Hàm hoặc lớp | Dòng hoặc locator | Bằng chứng |
|---|---|---|---|
| ablation_instance9_e1/e0_isolated/NEW/dpdp_gp.py | Node; Limits; validate_tree; save_tree; load_tree | 13–135 | Một AST, bốn function nhị phân, serialization và validation |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_gp.py | TreeRanker.__call__ | 138–182 | Priority, phép chia bảo vệ và clip |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_gp.py | random_tree; crossover; mutate; breed | 186–272 | Các toán tử AST, retry và fallback |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py | split_observed_orders | 18–67 | Năm terminal, EDD và grouping |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py | Snapshot.observe; Snapshot.check; Snapshot.metrics | 85–204 | Snapshot chỉ thấy order đã release và đo toàn fleet |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py | min_residual; extract_features | 208–250 | Feature công thức và capacity |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py | candidates | 254–311 | All vehicle pair insertion, prune prefix |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_insertion.py | InsertionPolicy.decide | 325–420 | Argmin, tie, defer và kế hoạch xuất |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_feasibility.py | ValidationBatch; _validate | 76–277 | Capacity Decimal, lock, LIFO, precedence |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_schedule.py | predict_fixed_routes | 12–87 | Forecast dock/arrival/leave |
| ablation_instance9_e1/e0_isolated/NEW/run_dpdp_insertion.py | guard_raw_decision; RunModel | 80–205 | Guard, chọn policy và log |
| ablation_instance9_e1/e0_isolated/NEW/run_dpdp_insertion.py | main | 368–454 | Dựng và step simulator, hoàn tất/invalid |
| ablation_instance9_e1/e0_isolated/NEW/verify_dpdp_score.py | aggregate_score; verify | 83–201 | Score dựa log, kiểm delivery và distance |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_contract.py | plans_from_raw; ExecutionCommitment.record | 44–158 | Các cam kết v3 |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_v3_independent_audit.py | audit | 136–165 | Independent auditor mở trace và manifest |
| ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_feasibility.py | initial_population | 122–154 | Ramped Grow/Full target depth |
| ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_feasibility.py | split_source_orders | 205–235 | Split theo release span |
| ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_feasibility.py | summarize_stage | 495–563 | J chỉ khi summary hợp lệ |
| ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_feasibility.py | run_rollout; evaluate_cached | 601–728 | Supervisor, log scorer, audit và cache |
| ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_pop100_runner.py | key; breed_with_trace; verify_breed_trace | 609–667 | Tournament, crossover/mutation draws và lineage |
| ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_pop100_train75_runner.py | evaluation_payload; evaluation_fingerprints | 97–164 | Fingerprint evaluation và GP |
| ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_pop100_train75_runner.py | _selection_records; select_best_train_tree | 697–785 | Khóa best unique Train |
| ablation_instance9_e1/e0_isolated/NEW/gp_dpdp_100_pop100_train75_runner.py | run_main; collect_train_rollout | 836–1068 | Checkpoint train, variation, final Test |
| ablation_instance9_e1/e0_isolated/NEW/examples/case_studies/dpdp/dpdp_main.py | DPDPVehicle; build_dpdp_model | 30–169 | Vehicle LIFO, dock, release và updater |
| ablation_instance9_e1/e0_isolated/NEW/examples/case_studies/dpdp/dpdp_problemdata.py | read_dpdp_problem | 8–106 | CSV parser, docking/loading/unloading |
| ablation_instance9_e1/e0_isolated/NEW/src/dvrpsim/model.py | Model._routing; Model._enforce_decision | 265–430 | Vòng routing và publication |
| ablation_instance9_e1/e0_isolated/NEW/src/dvrpsim/elements/vehicle.py | Vehicle._wait_for_earliest_departure; _wait_for_earliest_service_start | 567–590 | Earliest constraints tổng quát |
| ablation_instance9_e1/e0_isolated/NEW/src/dvrpsim/utils/updaters.py | periodic_updater | 7–29 | Ngừng định tuyến sau order lifecycle |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_v3_trace.py | trace archive resolution | 14–42 | Gzip trace |
| ablation_instance9_e1/e0_isolated/NEW/dpdp_rollout_manifest.py | store_git_metadata; load_manifest | 32–76 | Shared Git metadata |
| ablation_instance9_e1/e0_isolated/OLD/dpdp_gp.py | validate_tree; TreeRanker | 13–182 | Hard caps và numeric policy |
| ablation_instance9_matrix_parallel/base_driver.py | activate; prepare | 26–100 | Kết nối source ghim và prepare split |
| ablation_instance9_matrix_parallel/parallel_driver.py | evaluate_train; main | 53–76 | Parallel evaluation |
| dvrpsim/gp_dpdp_100_pop100_runner.py | run_main | 1899–1987 | Compact sau checkpoint |
| dvrpsim/gp_dpdp_100_feasibility.py | compact_checkpointed_train_rollouts; _compact_train_rollout | 818–958 | Compact theo receipt, mất original evidence |
| dvrpsim/dpdp_gp_training_v3.py | aggregate_training; select_with_validation | 167–269 | Fitness ratio và Validation selection |
| dvrpsim/third_party/vnsme/original/main_algorithm.java | variableNeighbourhoodSearch; 2-opt; relocate; exchange | 267–1389 | Neighborhood VNSME |
| dvrpsim/third_party/vnsme/original/main_algorithm.java | redispatchProcess | 176–265 | Removal/reinsertion |
| dvrpsim/third_party/vnsme/original/main_algorithm.java | isFeasible | 4139–4208 | LIFO/capacity validation |
| gp_vs_random_search_instance9/random_search.py | tree; main | 26–83 | Chỉ chuẩn bị sampler |
| dvrpsim/gp_dpdp_100_pop100_instance10_runner.py | prepare_split; prepare_run; write_final_result | 20–172 | Instance10 partition, preparation và final |
| dvrpsim/dpdp_relocation.py | Relocation; load_relocation | 11–49 | Relocation theo đường dẫn artifact |
| dvrpsim/src/baselines/vnsme.py | VNSMEPolicy.decide | 284–310 | GP-style chưa áp dụng cho VNSME |
