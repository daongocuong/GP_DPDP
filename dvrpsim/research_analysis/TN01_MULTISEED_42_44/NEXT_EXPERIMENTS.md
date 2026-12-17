# Kế hoạch nghiên cứu tiếp theo

1. Hoàn thành seed45–51 với protocol, evaluator, split, commit order và seed handling đã khóa; ghi receipt và independent score audit cho từng run.
2. Diagnostic replay ba policy A1 trên cùng snapshot/candidate set sớm nhất để phân biệt ranking divergence với các quyết định sau khi route đã khác.
3. Nếu được phê duyệt theo kế hoạch nghiên cứu, chạy Development evaluation cho các cây Top-10 unique trong `data/ADDITIONAL_EVALUATION_PLAN.csv`; deduplicate toàn cục theo tree hash. Chưa chạy rollout nào ở đây.
4. Tính rank correlation Train–Development chỉ khi đủ cây có cả hai score; luôn phân tầng theo Train55/Train75.
5. Kiểm tra feature bằng perturbation hoặc ablation có kiểm soát, giữ snapshot và candidate set cố định; occurrence count không thay thế đo ảnh hưởng.
6. Giữ sealed holdout đóng cho đến khi selection protocol hoàn tất; không gọi Development25 là validation độc lập.

Ưu tiên trước mắt là matched-snapshot A1 replay và kiểm tra nguồn event/order-level cho seed44. Thời gian chạy, số request, retention và chi phí triển khai phải được báo riêng khỏi chất lượng nghiệm.
