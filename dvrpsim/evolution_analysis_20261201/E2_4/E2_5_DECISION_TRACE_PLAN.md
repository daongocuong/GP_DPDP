# E2.5 đề xuất · Đối chiếu hành vi định tuyến từ trace đã lưu

Ưu tiên đọc trace trên cùng split, seed, evaluator SHA và initial state. Sắp theo đồng hồ mô phỏng, tập item được release, vehicle snapshot và route commitments. Tìm quyết định đầu tiên có cùng trạng thái đầu vào nhưng khác route xuất bản. Tách quyết định đầu tiên khỏi hậu quả lan truyền ở các epoch sau.

| Ưu tiên | Cặp | Câu hỏi |
|---|---|---|
| 1 | A1 G7/M74 V001 → G8/M5 V002 | Δtardiness -76.202 giây. Tìm epoch đổi gán xe, thứ tự giao và các order được chuyển từ muộn sang đúng hạn. |
| 2 | Depth cap, V051 → V052 và V051 → V053 | So route sau mutation từ cùng AST trung gian đã đánh giá. |
| 2 | Node cap, V056 so với V057 | Kiểm điểm lệch do hai kết quả crossover. C1 post-crossover và con cuối có cùng hash, còn C1 con cuối và P1 có cùng full trace. |
| 2 | lineage_A1_G2/M15, V005 → V007 | Train giảm J trong khi Validation tăng J. Kiểm độ nhạy theo tải và thời hạn. |
| 3 | lineage_A1_G2/M15, V005 → V007 | Biến động xấu nhất trong panel endpoint so P1 theo ΔValidation J. |

Bắt đầu bằng full decision_trace.jsonl, decisions.json, commitments, simulation log và các bảng distance/tardiness theo xe/đơn. Nếu cần biết điểm của từng candidate bị loại, trước hết kiểm trường sẵn có của trace. Khi trường này thiếu, phân loại giả thuyết là chưa xác minh và xác định một instrumented study riêng.

E2.4 chỉ lập kế hoạch E2.5. [Hiệu ứng theo cặp](OPERATOR_VALIDATION_EFFECTS.csv) · [Receipts và trace SHA](EVALUATION_RECEIPTS.jsonl).
