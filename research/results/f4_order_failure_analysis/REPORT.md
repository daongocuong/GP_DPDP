# Phân tích đơn trễ của F4 r04 và Adaptive

Phạm vi là 25 cặp instance và GP seed tại commit `b02ee39`. Replay 50 champion Test25 với simulator seed 0, snapshot và native backend của từng lượt. Tất cả khớp hash cây S/R, hash tập đơn, vị trí xuất phát, J, km, số đơn trễ và tổng giây trễ đã lưu. Trình replay quan sát phương án do evaluator sinh và tính dự báo riêng cho finalist. Không train lại GP hay thay đổi bộ chọn.

## Đơn trễ và mức lặp lại

| Instance | F4 r04 | Adaptive |
|---|---:|---:|
| I02 | 1 | 0 |
| I03 | 6 | 0 |
| I08 | 4 | 4 |
| I09 | 3 | 2 |
| I10 | 9 | 9 |
| Tổng | 23 | 15 |

38 lần trễ thuộc 21 đơn khác nhau theo khóa instance và order ID. Có 8 đơn trễ lặp lại giữa các lượt, trong đó 7 đơn trễ ở cả hai phương pháp. Đơn I10 `2253360096` xuất hiện nhiều nhất, với 7 lần. F4 r04 trễ ở seed 43, 44, 45. Adaptive trễ ở seed 42, 43, 44, 46. Trễ tối đa 4.799 giây. I03 `2214000048` trễ ở 3 seed F4 r04 và không trễ ở 5 seed Adaptive.

[test_orders.csv](test_orders.csv) gồm 890 quan sát đơn theo lượt. [late_orders.csv](late_orders.csv) liệt kê 38 lần trễ, deadline, thời điểm đến, xe và thời điểm chèn, kể cả nhiều xe hoặc nhiều lần chèn khi đơn có nhiều nhóm item. Thời gian tính bằng giây trên đồng hồ mô phỏng. Deadline qua nửa đêm theo verifier gốc. Một đơn hoàn tất khi item cuối cùng đến điểm giao theo quy tắc chấm gốc. [recurrence.csv](recurrence.csv) ghi toàn bộ seed trễ của mỗi đơn.

## Bằng chứng từ replay

[decision_trace.csv](decision_trace.csv) ghi từng nhóm liên quan đến đơn trễ, tuyến trước khi chèn, số phương án khả thi trước cây S, số phương án bị loại theo lý do, các finalist sau cây S và dự báo giao của phương án cây R chọn. Trace gồm lần chèn nhóm của chính đơn trễ và những lần chèn nhóm khác làm thay đổi dự báo của đơn đó.

- **Lựa chọn của R.** 16 quan sát đơn trễ có ít nhất một lần chèn nhóm của chính đơn mà finalist được chọn dự báo trễ, trong khi một finalist khác dự báo đúng hạn. Ví dụ I10 Adaptive seed 42, đơn `2304290097` được chèn lúc 83.400 giây. Có 20 phương án khả thi và 5 finalist, trong đó một finalist dự báo đúng hạn. R chọn V_4, dự báo đến lúc 98.136 so với deadline 97.469. Replay đến đúng 98.136, trễ 667 giây. Điều này xác nhận có lựa chọn tốt hơn về deadline tại thời điểm đó. Cần chạy phản thực tế để biết cả rollout và J sẽ đổi thế nào.
- **Trạng thái tuyến và các lần chèn sau.** 16 quan sát đơn trễ có ít nhất một lần chèn nhóm khác chuyển dự báo của đơn đã nhận từ đúng hạn sang trễ. Ví dụ I03 r04 seed 45, khi chèn đơn `2129500046` lúc 77.400 giây, dự báo đơn `2007420044` chuyển từ 85.452 lên 87.444 giây, vượt deadline 86.862. Trace ghi nhóm và trạng thái tuyến liên quan. Các nhóm bằng chứng có thể trùng nhau.
- **Giới hạn của shortlist và cơ chế sinh phương án.** 6 quan sát có ít nhất một lần chèn nhóm của chính đơn mà phương án chọn dự báo trễ và toàn bộ finalist cũng dự báo trễ. Ví dụ I10 Adaptive seed 42, với đơn `2253360096`, 17 phương án khả thi cho ra 5 finalist. Cả 5 đều dự báo trễ. V_3 được chọn lúc 82.800, đến lúc 98.340, deadline 96.816. Native runner trả finalist của S trên mỗi xe, không trả dự báo từng phương án trước khi S lọc. Chưa thể kết luận S đã loại một phương án đúng hạn hay trạng thái tuyến và ràng buộc khiến không có phương án đúng hạn ngay từ đầu.
- Không có lần defer nào được ghi cho 38 quan sát đơn trễ. Điều này không loại trừ ảnh hưởng gián tiếp của các đơn khác đã chiếm tuyến.

## Đối chiếu VNSME

I03, I09 và I10 có Test25 VNSME lưu trong archive với hash đơn và vị trí xuất phát trùng. Cả ba đều có 0 đơn trễ, với J lần lượt 36,02, 29,56 và 48,40. Vì tổng số đơn trễ bằng 0, các đơn trễ của GP trong cùng tập đều đúng hạn ở các lượt VNSME này. Archive không có timing hay xe của từng đơn VNSME để đối chiếu quyết định chèn. I02 và I08 không có kết quả VNSME tương đương trong archive. Xem [vnsme.csv](vnsme.csv).

## Population, Top5 và Train75

[train_selection.csv](train_selection.csv) và [train_selection_candidates.csv](train_selection_candidates.csv) đọc ledger Train75 ở chế độ chỉ đọc. Mỗi ứng viên là một cặp AST duy nhất. F4 r04 so số đơn trễ và J ở seed 0. Adaptive so tổng số lần đơn trễ qua ba scenario và Mean J trong nhóm đã đánh giá đủ. Cột seed 0 trên toàn population là kiểm tra phụ vì ứng viên ngoài shortlist chưa có Mean J.

| Phương pháp | Lượt có ứng viên ít trễ hơn nhưng fitness J cao hơn | Số ứng viên | Lượt có trường hợp trong Top5 | Số ứng viên Top5 |
|---|---:|---:|---:|---:|
| F4 r04 | 5/25 | 118 | 3/25 | 7 |
| Adaptive | 4/25 | 23 | 3/25 | 10 |

Đây là các trường hợp ứng viên ít trễ hơn nhưng xếp dưới champion khi so theo fitness đã lưu. Không suy ra rằng ứng viên đó ít trễ hơn trên Test25. Đợt này chỉ replay Test25 của champion và không chọn lại champion.

Pearson giữa số đơn trễ champion Train75 seed 0 và Test25 trên 25 lượt là **0,406** ở F4 r04 và **0,601** ở Adaptive. Ở I10, hệ số lần lượt là **0,219** và **−0,346**, với 5 seed. Nhiều nhóm có một biến không đổi nên Pearson không xác định. Hệ số gộp chịu ảnh hưởng của khác biệt giữa các instance và không chứng minh khả năng dự đoán trễ trong từng instance. Xem [train_test_correlation.csv](train_test_correlation.csv).

## Tái tạo trên máy local

Đặt repo trong workspace Windows có các snapshot tại D:/LA. Chạy từ thư mục gốc repo. Script chạy từng champion trong process riêng, dùng tối đa 6 worker và ghi CSV vào thư mục báo cáo.

```powershell
& 'D:\LA\environments\gp_dpdp\Scripts\python.exe' -B '.\research\results\f4_order_failure_analysis\analyze.py'
```

