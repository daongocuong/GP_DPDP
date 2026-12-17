# Tóm tắt điều hành

Phân tích gồm 12 run hoàn thành: bốn cấu hình A1/A2/C1/C2 và ba GP seed 42, 43, 44. Dữ liệu seed 42 nằm ở matrix parallel (riêng C2 lấy từ r05); seed 43 và 44 ở hai campaign TN01 tương ứng. Development Test25 đã được quan sát trong nghiên cứu, vì vậy các kết luận là mô tả hoặc preliminary.

## Kết quả đã kiểm chứng

- 12/12 run có training result, population G0–G9, protocol và selected tree. 120 generation được tổng hợp.
- 12/12 Development J tái tính bằng Decimal theo `J = distance_km/5 + 10000 × tardiness_seconds/3600` khớp điểm trong independent score record.
- A1 có mean J thấp hơn C1 một chút; A1 thấp hơn C1 ở seed42/43 nhưng cao hơn rõ ở seed44. A1 seed 42 là kết quả tốt nhất của A1, seed 44 là kém nhất. Đây là quan sát trên ba seed, chưa phải bằng chứng tổng quát.
- Trường hợp J trùng 20435.051111… của A2 seed44 và C2 seed43 là cùng giá trị chính xác đến chuỗi Decimal đã lưu; tree hash khác nhau. Tương đương hành vi chưa được chứng minh.

## Diễn giải

Kết quả sơ bộ thuận lợi cho Train55 và giới hạn depth5 trong ma trận này, nhưng cỡ mẫu seed nhỏ, các config chỉ khác một số yếu tố theo cặp, và Development đã được dùng trong nghiên cứu. Các run seed42 C2 có lịch sử r05, retention và timing profile khác; khác biệt cần được tính đến khi so sánh runtime/storage.

Chưa thể xác định nguyên nhân hành vi của A1 seed44, kiểm định chiến lược Best Train qua top-10, hoặc tương quan Train–Development: chưa có Development rollout cho các cây Top-10 và chưa có replay decision trên snapshot/candidate set chung. Không có rollout mới nào được chạy.
