# T3–T5 · Fitness tie và hành vi

Train J của các cặp bằng 85.900,304444… trên Train55. Train traces của bốn cây không còn ở đường dẫn lịch sử. Action equivalence trên Train55 giữ **BLOCKED**. [Kiểm kê Train](evidence/TRAIN55_TRACE_AVAILABILITY.json).

| Case | Cặp | Validation J a → b | Trace khớp byte | Action đầu khác |
|---|---|---:|---|---|
| T3 | V021 → V019 | 325.431,78 → 325.431,78 | True | Không thấy |
| T4 | V019 → V017 | 325.431,78 → 80.821,42 | False | 16:50:00, order 1648150066 |
| T5 | V017 → V015 | 80.821,42 → 57.087,88 | False | 17:10:00, order 1709580069 |

T3 có cùng route trace và outcome trên Validation20. Chấm trên 21 group state và 289 feasible candidate từ V021 cho 289 score khác, 0 đảo hạng và 0 top-1 khác; V019 xác nhận cùng pattern. Tử của nhánh chia đổi, scalar score đổi nhưng thứ tự theo full tie key giữ nguyên. Có 152 protected division ở mỗi rollout. Chưa đủ bằng chứng tương đương hàm ngoài panel.

T4 đổi xe ở group 0 của 1648150066 lúc 16:50. T5 đổi cả xe lẫn vị trí chèn lúc 17:10. Cùng Train J là bằng chứng endpoint cùng điểm. Validation20 trực tiếp cho thấy các policy có thể định tuyến khác. [Ranking](RANKING_COMPARISON.csv) · [Alignment](DECISION_ALIGNMENT.csv).
