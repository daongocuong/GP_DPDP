# Kiểm toán protocol

## Nguồn và trạng thái

Ma trận 12 run được liên kết với thư mục nguồn cụ thể trong `data/RUN_INVENTORY.csv`; protocol được flatten và so sánh trường-trường trong `data/PROTOCOL_COMPARISON.csv`. Hash nguồn ở `data/SOURCE_EVIDENCE.csv`. Các run đều có population G0–G9 và independent score audit thành công.

## C2 seed42

C2 seed42 được tái sử dụng từ r05 theo metadata seed42. Audit nguồn ghi cùng Train75/Test25, evaluator, G0 population, quy tắc Best Train và cây; khác biệt đã nêu là timing profile/retention (`gzip_verified_train`) và nguồn lịch sử. Vì vậy Development J được dùng để mô tả, nhưng số đo vận hành, wall time và dung lượng không được xem là so sánh trực tiếp với các run đầy đủ khác.

## Các trường cần đọc cẩn trọng

- GP seed khác theo run; simulator seed và các tham số GP được xác định từ protocol artifacts.
- Protocol hash khác nhau giữa cấu hình do train size/structural limits và lịch sử source; `PROTOCOL_COMPARISON.csv` cho thấy từng field cụ thể.
- Phân biệt thay đổi evaluator/fitness/selection/feasibility (có thể ảnh hưởng khoa học) với retention/cache/scheduling (vận hành). Không gộp các trường `MISSING` với giá trị bằng nhau.
- Thống kê dùng Development J, không dùng penalty fitness làm score lời giải hợp lệ.

## Giới hạn

Protocol JSON có thể chứa cấu hình nguồn và runtime nhưng không thay thế replay độc lập mọi quyết định. Audit này là đối chiếu artifact đã lưu; không khởi động lại run hay mở sealed holdout.
