# Deadline-aware Lexicographic Selection

Thí nghiệm hậu nghiệm trên 50 champion đã khóa từ F4 r04 và Adaptive tại b02ee39, tiếp nối phân tích tại f304972. Mỗi cấu hình có 50 lượt trên cùng Test25, simulator seed 0, vị trí xuất phát và cây AST. E0 đọc điểm đã xác minh. **200/200 lượt mới E1–E4 đã qua audit**. Script kiểm tra hash cây, hash Test25, vị trí, simulator seed, độ trễ từ log và công thức J. Cây và snapshot training gốc giữ nguyên.

## Thứ tự chọn

| Cấu hình | Ưu tiên tại S | Ưu tiên tại R |
|---|---|---|
| E0 | Điểm GP | Điểm GP |
| E1 | Điểm GP | Finalist có dự báo đơn mới đúng hạn |
| E2 | Điểm GP | Ít đơn trễ phát sinh nhất |
| E3 | Ít đơn trễ phát sinh nhất trên từng xe | Điểm GP |
| E4 | Ít đơn trễ phát sinh nhất trên từng xe | Ít đơn trễ phát sinh nhất |

Đơn phát sinh trễ là đơn gốc có dự báo trước chèn đến đúng hạn nhưng dự báo sau chèn vượt deadline. Đơn mới được tính một lần nếu dự báo trễ, kể cả khi cùng order ID đã có nhóm khác được nhận trước đó. Đúng hạn bao gồm đến đúng deadline. Khi bằng mức ưu tiên, dùng nguyên điểm GP và tie-break của runner. E1, E2 và E4 lọc theo mức ưu tiên R rồi chuyển các finalist còn lại cho bộ chọn R hiện hành. J cuối vẫn bằng km chia số xe cộng 10000/3600 lần tổng giây trễ.

## Kết quả trên 50 champion

Số đơn trễ và km cộng qua 50 lượt. Std là độ lệch chuẩn mẫu. Zero-delay đếm số lượt có tổng trễ bằng 0. Cột thời gian là median giây mỗi lượt.

| Cấu hình | Mean J | Std J | Worst J | Đơn trễ | Giây trễ | Km | Zero-delay | Giây/lượt |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E0 | 4.111,61 | 8.175,76 | 44.405,10 | 38 | 73.216 | 11.012,7 | 27/50 (54%) | 0,355 |
| E1 | 4.201,25 | 9.590,31 | 52.004,04 | 25 | 74.826 | 11.062,2 | 33/50 (66%) | 0,533 |
| E2 | 2.725,80 | 7.445,37 | 30.949,09 | 10 | 48.254 | 11.254,8 | 43/50 (86%) | 0,542 |
| E3 | 3.556,88 | 6.686,25 | 32.500,15 | 26 | 63.258 | 10.637,6 | 31/50 (62%) | 0,562 |
| E4 | 2.569,57 | 6.956,41 | 30.949,09 | 10 | 45.470 | 10.863,6 | 43/50 (86%) | 0,568 |

E2 và E4 đều xử lý đúng hạn 28 quan sát đơn từng trễ ở E0 và không phát sinh quan sát đơn trễ mới. E4 có Mean J và tổng giây trễ thấp nhất. E3 có Std J thấp nhất, nhưng số đơn trễ và worst J cao hơn E4. E1 giảm số đơn trễ trong khi tăng tổng giây trễ, Std và worst J. E4 cải thiện J ở 24 lượt, xấu đi ở 2 và giữ nguyên ở 24. E2 lần lượt là 17, 3 và 30. Đọc số liệu theo từng nhóm champion và instance trong [summary.csv](summary.csv).

E4 đưa số đơn trễ F4 r04 từ 23 xuống 4, với tổng giây trễ từ 49.438 xuống 13.747. Với nhóm Adaptive, số đơn trễ giảm từ 15 xuống 6, nhưng tổng giây trễ tăng từ 23.778 lên 31.723. Hiệu quả về số đơn và mức trễ của các đơn còn lại cần đọc cùng nhau.

## Cải thiện và thất bại mới

- I03 F4 r04 seed 43 giảm từ J 44.405,10 xuống 36,42 ở E1, E2 và E4. Cả ba đơn trễ của E0 trở thành đúng hạn.
- I10 F4 r04 seed 45 ở E1 hết trễ cho 4 đơn nhưng phát sinh 3 đơn trễ mới. Các đơn 2102190087, 2212500091, 2217410092 trễ 9.773, 1.690 và 3.043 giây. J tăng từ 27.823,50 lên 52.004,04.
- E3 phát sinh 2 đơn trễ mới. I03 Adaptive seed 42 có đơn 2214000048 trễ 2.784 giây. I03 r04 seed 43 có đơn 2210010047 trễ 815 giây.
- I10 Adaptive seed 46 ở E2 và E4 hết trễ cho 2 trong 3 đơn của E0. Đơn còn trễ 2253360096 tăng từ 864 lên 11.112 giây. J tăng đúng 21.600 vì tổng độ trễ tăng 7.776 giây và quãng đường giữ nguyên. Ưu tiên đếm đơn trễ cho từng quyết định không đảm bảo tổng giây trễ giảm sau cả rollout.

[order_changes.csv](order_changes.csv) lưu thay đổi từng đơn, kể cả đơn hết trễ, đơn trễ mới và đơn vẫn trễ. [decision_trace.jsonl](decision_trace.jsonl) ghi thời điểm, tuyến trước chèn, phương án và lựa chọn của các lượt mới. Với E1, E2 và E4, trường r_options ghi cả finalist trước khi lọc R. Dự báo trong trace mô tả quyết định tại chỗ, không phải hiệu ứng nhân quả của việc đổi một quyết định riêng lẻ.

## Đối chiếu backend và runtime

E1 và E2 dùng nguyên native S. E3 và E4 dùng module C++ riêng từ mã native F4 với forecast đầy đủ cho từng phương án khi tính ưu tiên. Đối chiếu toàn bộ **18.114 phương án S** của E3/E4. Python dựng lại tuyến, gọi forecast qua API snapshot của evaluator và tự tính số đơn phát sinh trễ. Python cũng tính điểm GP từ vector feature thô native và tái tạo finalist từng xe. Không có sai khác về số đơn phát sinh trễ hay finalist. API forecast của snapshot vẫn dùng `fast_forecast`. Đây là kiểm chứng chọn phương án native so với Python, chưa phải đối chiếu toàn bộ simulator thuần Python hoặc xác minh độc lập từng feature thô S. R dùng cùng một triển khai Python trên finalist native và tie-break hiện hành.

Runtime E0 là thời gian scorer đã lưu từ các đợt trước. Runtime E1–E4 đo bằng scorer cùng điểm bắt đầu và kết thúc, sử dụng 6 process đồng thời, có thêm quan sát forecast, và E3/E4 có kiểm tra parity. Tổng thời gian scorer theo cấu hình E0/E1/E2/E3/E4 lần lượt 20,13 / 27,19 / 27,46 / 27,96 / 28,02 giây. Số này phản ánh chi phí trong từng đợt ghi nhận. Chưa có benchmark tốc độ thuần trên cùng điều kiện.

Đây là đánh giá trên Test25 đã quan sát ở failure analysis. Các kết quả hỗ trợ đánh giá độ ổn định và đánh đổi về độ trễ trong tập này. Mọi champion chính thức vẫn lấy từ lần huấn luyện đã khóa.

## Tái tạo trên Windows

Dùng Python 3.13 x64 và các snapshot gốc trong `D:\LA\experiments\training`. Từ Developer PowerShell với MSVC 14.44 và môi trường Python có setuptools và pybind11, build module tại thư mục native, sau đó chạy study từ gốc repo.

```powershell
Push-Location research/results/f4_deadline_aware_selection/native
& 'D:\LA\environments\gp_dpdp\Scripts\python.exe' setup.py build_ext --inplace
Pop-Location
& 'D:\LA\environments\gp_dpdp\Scripts\python.exe' -B research/results/f4_deadline_aware_selection/study.py
```

Binary được dùng trong đợt công bố có SHA-256 `937845b9b73d8c1ce92ff5d50a61952b54887e786b2789367bc43cfec66ca354`. [rollouts.csv](rollouts.csv) chứa số kiểm tra parity và thời gian từng lượt.
