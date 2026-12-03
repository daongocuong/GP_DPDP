# Nghiệm thu GP–DPDP V2

## Nội dung đã thay đổi

V2 gồm 60 slide, trong đó 37 slide có hình, sơ đồ, bảng hoặc biểu đồ chuyên biệt (61,7%). Có 10 khối giả mã với Input, Output, số dòng và cấu trúc điều khiển thụt lề. Bốn file V1 được kiểm SHA-256 trước và sau, kết quả khớp.

| Slide | Nội dung và hình tương ứng |
|---:|---|
| 2–4 | Luồng GP–DPDP, hai khối tiến hóa/mô phỏng và đầu vào–đầu ra offline/online. |
| 5–17 | Tiểu mạng, ma trận, timeline release, phân nhóm, trạng thái, cây 23 nút và bảng terminal. |
| 18–29 | Rollout, decision slot, sinh candidate, kiểm stack, dự báo, chấm điểm, chọn phương án. Ma trận cặp chèn, tải, stack và hai Gantt làm hình đối chiếu. |
| 30–46 | Fitness, Full/Grow, ramp, tournament, elite, crossover, mutation, phả hệ thật và chọn cây. |
| 47–53 | Giây 1200, các tuyến thử, phép tính năm feature, đánh giá từ lá đến gốc và biểu đồ thứ hạng. |
| 54–60 | Số cặp theo độ dài tuyến, chi phí rollout, thời gian đo và phạm vi bằng chứng. |

## Kiểm tra dữ liệu và giả định trình bày

- Giá trị ma trận, ba mốc release, lịch V5, hai lỗi LIFO, điểm của cả bảy ứng viên và phương án thắng lấy từ dữ liệu và trace E0 của cùng kỳ. Giờ đến, bắt đầu và rời của bốn visit ở tuyến thắng được đối chiếu từng mốc.
- Cây TikZ được dựng theo thứ tự hai con của AST r06, gồm 11 nút primitive, 11 lá feature và 1 lá hằng. Hai crop ở slide 40 lấy từ ảnh có sẵn của A1. A1 G8/M5 có cùng AST với r06; thao tác mutation được gán cho lịch sử A1. PNG gốc được sao chép nguyên byte vào thư mục assets.
- Kỳ này không có chờ dock dương hoặc ứng viên vi phạm sức chứa. Gantt một dock bận, phép nạp vượt tải, nhóm 16 pallet và giá trị trong sơ đồ tournament là ví dụ minh họa có nhãn. Hai panel của biểu đồ xếp hạng dùng thang riêng. Biểu đồ độ phức tạp biểu diễn công thức đếm lý thuyết và đánh dấu hai trường hợp từ trace.
- Paper Zhang et al. được dùng cho cấu trúc hình, bảng và giả mã. Cơ chế online, feature, fitness và tiến hóa của deck theo source GP–DPDP. Các giới hạn về tái hiện nguồn OLD lịch sử, tương đương evaluator ngoài E0 và tổng quát hóa độc lập vẫn như V1.
- Công việc kiểm tra dùng các nguồn sẵn có và không chạy lại huấn luyện hoặc mô phỏng dài. Các file phương pháp nghiên cứu và cấu hình không được chỉnh sửa.

## Biên dịch và kiểm tra trực quan

Nguồn Beamer và PNG nằm trong V2. Để dựng lại, chạy XeLaTeX hai lượt từ thư mục V2 với DejaVu Sans, TikZ, PGFPlots, algorithmicx và adjustbox. Giữ đường dẫn tương đối assets/A1_SELECTED_AST.png.

Đã biên dịch XeLaTeX hai lượt và render từng trang ở 144 dpi. Rà từng slide và xem ở kích thước đầy đủ các trang sơ đồ, giả mã, Gantt và biểu đồ. Kiểm log tràn, dấu tiếng Việt, thứ tự trang, phạm vi bounding box và số slide. Log và ảnh render phục vụ kiểm tra được lưu ngoài thư mục bàn giao.

[Đối chiếu nguồn theo slide](SOURCE_EVIDENCE.md)

