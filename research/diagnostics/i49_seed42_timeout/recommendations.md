# Hướng tối ưu bảo toàn kết quả

Đây là các phép thử tiếp theo, chưa áp dụng vào runner hay native.

## Ưu tiên 1. Đo kỹ nhánh dự báo tổng quát

1. Dùng các group sát điểm chuyển ở position 41 (1.356–1.359), 42 (1.467–1.469) và 12 (720–722) làm ca hồi quy. Ghi chính xác lý do mất quick theo từng xe, số lần thử reuse, số lần unchanged_others thất bại, simulation đầy đủ, heap event và số phần tử quét để tính feature. Cần bản build chẩn đoán riêng để tách phần C++ hiện bị gộp trong batch_s.
2. Đo riêng số nanosecond trong dựng trial, coalescing, kiểm tra prefix, dự báo lịch, tổng hợp đặc trưng và chấm S. Đặt bộ đếm ở cùng cấp hoặc ghi exclusive time để tránh đếm lặp. So sánh bản có và không có instrumentation trên cùng input.
3. Thử tái sử dụng prefix lịch và tài nguyên cổng bất biến. Chỉ tái sử dụng khi chứng minh thứ tự FCFS, thời điểm tới, thời điểm phục vụ và thứ tự sự kiện đồng thời không đổi. Khi thiếu chứng cứ, dùng đường tổng quát hiện tại. Không suy ra hai tuyến độc lập chỉ từ số xe đang chạy.

## Ưu tiên 2. Giảm chi phí cho mỗi phương án khả thi

- Thử dùng lại vùng nhớ cho trial, cache phần tuyến và ma trận đã mã hóa trong phạm vi snapshot. Khóa theo phiên bản kế hoạch, trạng thái hàng, công suất cổng, thời gian và quyết định khóa. Vô hiệu hóa khi coalescing thay đổi biên.
- Đo khả năng tái tính riêng các phần tử bị thay đổi trong delta distance, waiting và thống kê slack. Giữ thứ tự cộng dấu phẩy động và chính sách protected division, saturation, tie-break. Đối chiếu cả trường hợp đồng điểm.
- Với workload dồn xe, đo riêng phần đuôi sau cam kết. Chi phí log mỗi kỳ Hold có thể lấn át replay. Nếu giảm log, cần giữ bằng chứng có thể tái tạo và kiểm chứng toàn bộ sự kiện giao hàng.

## Kiểm tra parity trước khi chấp nhận

Dùng lại AST và dữ liệu Train75 cố định. So từng nhóm theo thứ tự xe, p, q, lý do loại, số feasible, từng vector S, ứng viên thắng từng xe, vector R, lựa chọn cuối, lịch FCFS, cam kết và thứ tự quyết định. Đối chiếu decision_signature_sha256, J, km, trễ từng đơn, late_orders và audit độc lập. Tách đo thời gian với cùng số worker và cùng giới hạn. Với C chưa có chữ ký toàn lượt, bắt đầu bằng đối chiếu prefix ở mốc mô phỏng giống nhau, sau đó cần kết quả tham chiếu hoàn chỉnh trước khi tuyên bố parity toàn lượt.

Không có dữ liệu để thay cơ chế chọn cá thể, giới hạn số vị trí chèn, gán penalty hay loại các feature xuất hiện nhiều ở C. Độ chênh J giữa A và B cho thấy việc loại theo runtime có thể ảnh hưởng kết quả chọn lọc. Với dữ liệu đang kiểm duyệt, chưa thể ước lượng tin cậy thời gian hoàn thành của 17 cá thể.
