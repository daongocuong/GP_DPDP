# Phát hiện nghiên cứu

| Câu hỏi | Trạng thái | Kết luận hiện tại | Bằng chứng / giới hạn |
|---|---|---|---|
| A1 tốt hơn C1? | PRELIMINARY | A1 mean J thấp hơn nhẹ; thắng 2/3 seed và thua seed44. | Paired comparison; n=3, Development đã quan sát. |
| A1 seed42 đặc biệt thuận lợi? | VERIFIED observation; HYPOTHESIS cause | J 72.72 thấp xa hai seed còn lại; nguyên nhân initialization/evolution chưa xác minh. | A1 seed analysis, G0/G1… metrics. |
| Vì sao A1 seed44 J cao? | VERIFIED decomposition; UNKNOWN mechanism | Distance và tardiness contributions có trong score audit; decision-level cause chưa xác định. | Thiếu matched-snapshot diagnostic. |
| Train55 tốt hơn Train75? | PRELIMINARY | Train55 thắng 2/3 seed ở depth5 và 3/3 seed ở depth8. | Paired deltas; không tổng quát hóa. |
| Depth5 hay depth8? | PRELIMINARY | Depth5 thắng 2/3 seed ở cả Train55 và Train75; depth8 thắng seed44. | Bị giới hạn bởi 3 seed và interaction. |
| Có tương tác yếu tố? | PRELIMINARY | DID mô tả trong `FACTORIAL_EFFECTS.csv`; độ lớn/độ ổn định chưa xác nhận. | n=3, không kiểm định xác nhận. |
| Seed tác động ra sao? | VERIFIED | G0, evolution metrics và cây cuối khác theo seed. | Population snapshots và tree hashes. |
| Best Train có phải chọn cây tốt? | UNKNOWN | Chưa đo được correlation/rank vì chỉ cây đã chọn có Development score. | Top-10 plan chưa chạy. |
| Feature nào liên quan biến động? | HYPOTHESIS | AST counts được mô tả; không đại diện feature importance hành vi. | Cần perturbation/ablation replay. |
| Overfitting/stagnation/premature convergence? | PRELIMINARY / UNKNOWN | Stagnation có thể mô tả từ best-so-far; overfitting không xác nhận trên Development đã quan sát. | Thêm holdout độc lập và thêm seed. |
| Cần rollout chẩn đoán nào? | VERIFIED plan | Shared snapshot replay cho A1; Development cho Top-10 unique nếu nghiên cứu cho phép. | Không chạy; xem additional evaluation plan. |
| Sau seed45–51? | HYPOTHESIS | Giữ protocol cố định, hoàn tất seed45–51, rồi báo cáo paired outcomes; đánh giá holdout theo protocol riêng. | Các seed tương lai chưa chạy. |

Không có tuyên bố ý nghĩa thống kê; không sử dụng B1/B2.
