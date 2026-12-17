# Toán tử trên tuyến và trên cây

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
