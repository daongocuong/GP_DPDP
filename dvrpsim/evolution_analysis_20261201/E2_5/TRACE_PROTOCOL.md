# E2.5 · Protocol trace và can thiệp

Khóa trước simulator ngày 01/12/2026. Lịch gồm **14 full executions** trên development Validation20, trong đó 12 replay thu candidate và tối đa 2 can thiệp T1. Ngân sách 20. Không có request Train hoặc Test. Các receipt và byte trace E2.4 được kiểm trước khi lập kế hoạch. [Plan](EVALUATION_PLAN.csv) · [Khóa](evidence/LOCKED_REPLAY.json).

NEW dùng runner, Python, dataset, fleet, scoring và contract ghim từ E2.4. Wrapper chạy trong tiến trình riêng và ghi các ứng viên feasible mà generator gốc yield, kèm snapshot hash, feature và forecast. Không ghi bảng điểm giả cho các phương án bị feasibility loại. Snapshot hash gồm vehicle state, routes, mốc visit, item/loads, kế hoạch đã chèn trong cùng epoch, thứ tự fleet và dock capacity. Layout dữ liệu tĩnh dùng hash khóa E2.4. Snapshot capture phục vụ đối chiếu, không tự coi là SimPy checkpoint.

Replay thường phải khớp byte decision_trace, các trường selected action/score/feature, số examined/rejected/feasible mỗi epoch và điểm audit độc lập. Nếu sai, dừng và giữ evidence. T1 thực hiện trước. Cùng một snapshot/candidate set chỉ chấm hai AST ngoại tuyến sau khi xác minh action của policy thực. Score nhỏ hơn ưu tiên, phá hòa theo vehicle ID, pickup index, delivery index. Ranks tuyệt đối dùng tie-key; tương quan điểm xử lý đồng hạng riêng. Cùng timestamp sau phân kỳ không chứng minh trạng thái giống nhau.

Intervention bắt đầu lại từ cùng initial state, so prefix decision trace và các group đã xử lý trước mốc. Tại 60600 giây, order 1648150066, group 1, chỉ cho policy nhận một candidate feasible đã được policy bên kia chọn ở cùng snapshot. Generator vẫn duyệt toàn bộ. Dùng parent policy cho I001 và child policy cho I002 trước và sau mốc. Gate kiểm đúng snapshot hash, candidate và một marker can thiệp; score cuối phải qua full independent audit. Effects là trường hợp đơn lẻ, không cộng dồn.

T2–T8 dùng lại capture nếu cùng receipt. Train55 của T3–T5 chỉ đọc evidence lịch sử nếu còn. Dữ liệu mới chỉ ghi vào E2_5, giữ candidate logs dạng gzip, AST tham chiếu hash E2.4, snapshot đầy đủ tại mốc trọng tâm, và full trace. Chạy tuần tự một Windows Job mỗi execution.
