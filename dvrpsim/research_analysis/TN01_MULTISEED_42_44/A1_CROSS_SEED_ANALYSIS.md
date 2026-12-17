# A1: đối chiếu seed 42, 43, 44

| GP seed | Development J | Best Train G0 | Best Train G9 | Selected depth / nodes |
|---:|---:|---:|---:|---:|
| 42 | 72.72 | xem `RUN_RESULTS.csv` | xem `RUN_RESULTS.csv` | AST và CSV cây |
| 43 | 4070.284444… | xem `RUN_RESULTS.csv` | xem `RUN_RESULTS.csv` | AST và CSV cây |
| 44 | 22417.575555… | xem `RUN_RESULTS.csv` | xem `RUN_RESULTS.csv` | AST và CSV cây |

`SELECTED_TREES.csv` cung cấp AST JSON, canonical tree hash, expression, depth, node count, toán tử, Feature D/T/W/S/C và ERC. `GENERATION_METRICS.csv` cho phép so sánh Best/Mean/Median theo G0–G9. G0 seed khác nhau về hash và chất lượng; seed42 có J Development thấp nhất, nhưng không thể quy sự chênh lệch chỉ cho cây cuối hoặc tần suất Feature.

## Phân rã lời giải

Quãng đường và tổng trễ độc lập được ghi tại `RUN_RESULTS.csv`; `SCORE_AUDIT.csv` xác nhận công thức benchmark. A1 seed44 có 6/25 order trễ (đúng hạn 76%); trễ trung bình mỗi order trễ là 1339.83 giây, lớn nhất 2681 giây ở order `2333310099`, tiếp theo là order `2326550098` trễ 2057 giây. `ORDER_TARDINESS.csv` có toàn bộ order-level trễ; `VEHICLE_DISTANCE.csv` có distance theo xe. Compact result không giữ thứ tự điểm dừng/xe phụ trách từng order hay predicted/actual ETA, nên lịch chèn và diễn biến route chi tiết UNKNOWN.

## Decision trace

Ba cây chỉ có rollout trên Development theo trajectory riêng. Không có trace đầy đủ về snapshot state, candidate set, feature vector và score của cả ba policy trên cùng trạng thái để tìm divergence đầu tiên. Sau khi trajectory khác nhau, state không còn ghép cặp. Do đó nguyên nhân quyết định đầu tiên: **UNKNOWN**. Diagnostic tối thiểu đề xuất: replay ba AST trên cùng snapshot đầu tiên có candidate set hợp lệ chung, lưu feature vector, raw GP score, candidate rank, chosen vehicle/insertion, dự báo distance/tardiness/slack; không chạy trong nhiệm vụ này.
