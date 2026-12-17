> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# GP–DPDP E2.5 · Decision trace và candidate ranking

01/12/2026 · Instance 9 · development Validation20 · evaluator NEW · simulator seed 0.

Audit 57 receipt, thực hiện **12 diagnostic replay và 2 controlled continuation**, trong ngân sách 20 full executions. Replay thường khớp byte trace và toàn bộ action/score/feature được lưu. Hai can thiệp khớp prefix và group SHA rồi qua feasibility/score audit. [Protocol](TRACE_PROTOCOL.md) · [Kế hoạch khóa](EVALUATION_PLAN.csv) · [Audit trace](TRACE_AVAILABILITY.csv).

| # | Kết luận | Trạng thái | Bằng chứng |
|---:|---|---|---|
| 1 | Phép thay leaf | **VERIFIED** | Path 0.0.1 đổi T×capacity thành T×T trong nhánh trái. Nhánh chia giữ nguyên. |
| 2 | Action đầu khác | **VERIFIED** | 16:50, order 1648150066, group 1. Score và ranking đã khác lúc 15:10. |
| 3 | Ranking cùng state | **VERIFIED** | 12 feasible, 29 inversion. Phương án parent hạng 1→12, phương án child hạng 4→1. |
| 4 | Xe và chỉ số chèn | **VERIFIED** | T1 V_2:3:4 → V_1:1:2. T7 giữ V_1 và đổi hai chỉ số. |
| 5 | Tardiness | **VERIFIED** | 1644360065 −25.020 s, 1648150066 −22.005 s, 1857550075 −18.917 s, 1737360073 −12.264 s; 1813490074 +2.004 s. Tổng −76.202 s. |
| 6 | Distance | **VERIFIED** | Chấm theo GP: phương án +2,2 km forecast tránh 6.657 s forecast tardiness và được child xếp cao hơn. |
| 7 | Fitness ties | **VERIFIED** | T4/T5 cùng Train J nhưng action và Validation khác. T3 cùng rank/quỹ đạo trên panel dù score khác. Train trace equivalence BLOCKED. |
| 8 | Kích thước feature và guard | **PARTIAL** | Độ lớn của T×T chi phối score focal. Không có protected division/clipping tại điểm đầu đổi action. |
| 9 | Tính trung tính | **PARTIAL** | T1 khi T=0 thì leaf không đổi score. T3 đổi score nhưng giữ rank/top-1 trên state đã thử. |
| 10 | Cơ chế cho thí nghiệm | **VERIFIED** | Đảo hạng vì phép toán/scale và fitness tie khác hành vi ngoài Train có bằng chứng trực tiếp. Cải tiến production chưa được kiểm. |

[T1 đầy đủ](A1_MUTATION_BEHAVIOR_ANALYSIS.md) · [Fitness ties](FITNESS_TIE_BEHAVIOR_ANALYSIS.md) · [Ma trận nguyên nhân](HYPOTHESIS_EVIDENCE_MATRIX.csv).

## Các ca T1–T8

| Case | Validation J a → b | Action đầu khác (giờ / order / group) | Inversions tại mốc | Top-1 lệch theo nguồn a / b |
|---|---:|---|---:|---:|
| T1 | 225.859,54 → 14.190,62 | 16:50:00 / 1648150066 / 1 | 29 | 4/21 · 4/21 |
| T2 | 64.361,68 → 325.431,78 | 14:30:00 / 1428120056 / 0 | 10 | 14/21 · 19/21 |
| T3 | 325.431,78 → 325.431,78 | Không thấy | — | 0/21 · 0/21 |
| T4 | 325.431,78 → 80.821,42 | 16:50:00 / 1648150066 / 0 | 4 | 6/21 · 7/21 |
| T5 | 80.821,42 → 57.087,88 | 17:10:00 / 1709580069 / 0 | 8 | 3/21 · 2/21 |
| T6 | 29.317,03 → 78.019,77 | 14:30:00 / 1428120056 / 0 | 10 | 18/21 · 18/21 |
| T7 | 99.483,34 → 28.323,04 | 14:40:00 / 1433340057 / 0 | 4 | 9/21 · 11/21 |
| T8 | 14.190,62 → 14.962,46 | 14:40:00 / 1433340057 / 0 | 5 | 5/21 · 5/21 |

Source a/b vẫn được giữ riêng sau phân kỳ. Mỗi phép chấm dùng cùng candidate set của một group state. [Alignment](DECISION_ALIGNMENT.csv) · [Ranking](RANKING_COMPARISON.csv) · [First divergence](FIRST_ACTION_DIVERGENCE.json).

## Can thiệp T1

I001 ép action của child rồi tiếp tục parent policy, J giảm 225.859,54 → 136.200,10. I002 ép action của parent rồi tiếp tục child policy, J tăng 14.190,62 → 32.680,38. Các hiệu ứng thuộc hai continuation khác nhau. [Bảng counterfactual](COUNTERFACTUAL_RESULTS.csv) · [Trade-off SVG](plots/T1_DISTANCE_TARDINESS_TRADEOFF.svg).

## Dữ liệu và bước tiếp

1348 dòng epoch, 336 dòng group/state và 160 dòng order. [Candidate CSV gzip](COMMON_STATE_CANDIDATE_SCORES.csv.gz) · [Order](ORDER_TARDINESS_COMPARISON.csv) · [Route](ROUTE_BEHAVIOR_COMPARISON.csv) · [Source và tái lập](analysis_scripts/README.md).