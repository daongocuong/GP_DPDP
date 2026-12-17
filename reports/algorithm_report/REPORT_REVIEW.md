# Tự đánh giá báo cáo GP–DPDP

## Phạm vi

Bản trình chiếu gồm 39 slide khổ 16:9. Sáu phần lần lượt giải thích kiến trúc và đầu ra, biểu diễn, thuật toán online, huấn luyện GP, một kỳ quyết định có dữ liệu thực và phân tích chi phí. Các nguồn theo từng slide được ghi trong [SOURCE_EVIDENCE.md](SOURCE_EVIDENCE.md).

Luồng chính mô tả bộ chèn và evaluator NEW với execution contract v3. Bảng cấu hình giữ riêng r06, r05, Instance 10 r02 và các nhánh ablation. Giao thức V2 được dùng để giải thích thay đổi fitness, khởi tạo và xử lý rollout lỗi. Độ sâu tính từ gốc 0. Chỉ số p/d tính từ 0 và d nằm trên tuyến đã chèn pickup.

## Kiểm tra nội dung

- Phân biệt rõ kế hoạch/lịch thực thi DPDP, candidate chèn và cây xếp hạng. Giả mã dùng đúng EDD và nhóm next-fit, khóa visit hiện tại/đích, LIFO, bộ dự báo dock, chấm rồi cập nhật baseline sau từng nhóm. Giải thích việc không có candidate hợp lệ bằng trạng thái chờ và kiểm hoàn tất toàn rollout.
- Năm feature dựa trên các đại lượng trước và sau chèn. Các đại lượng về thời gian dùng giờ đến ở visit giao. Điểm cây dùng phép chia bảo vệ và chặn biên, còn J dùng chi phí thực thi của toàn rollout. Các trường hợp lỗi số, cấu trúc cây sai, timeout và không còn cha hợp lệ được trình bày tại bước tương ứng.
- Đối chiếu ví dụ epoch 3 với một đoạn trace có tên cụ thể và cây r06 chính thức. Chạy lại riêng hàm chấm cây trên bảy vector lưu sẵn, cả bảy điểm khớp chính xác. Đối chiếu bốn feature dựa trên metrics với số gốc, feature sức chứa của phương án thắng với phép tính tải 1.25 pallet, và khóa thắng với quyết định công bố. Bí danh nhà máy, hai cây minh họa toán tử và các chữ số làm tròn phục vụ trình bày.
- Chi phí theo visit, item, dock, stack và số nút là cận phân tích. Số giây chỉ dùng báo cáo đo 32 cây đã có, với phạm vi đo ghi trên slide. Số vị trí quần thể khác số rollout thực tế do cache, timeout và retry.
- Không sửa cây, dữ liệu, mã GP–DPDP hoặc cấu hình chạy. Không chạy lại huấn luyện hay rollout. Các kiểm tra mới chỉ gồm tính toán trên trace và nghiệm thu tài liệu.

## Những điểm còn giới hạn

| Câu hỏi của giảng viên | Mức độ có thể kết luận |
|---|---|
| Có thể tái hiện r06 với đúng mã lịch sử không? | Có cấu hình khóa, metadata và evaluator OLD khôi phục cho E0. Byte chính xác của orchestration OLD còn thiếu trong audit, nên chưa thể chứng nhận tái hiện toàn bộ tiến hóa lịch sử. |
| NEW có bảo toàn kết quả với mọi cây và snapshot? | E0 khớp ba cặp hoàn tất, trong đó có cây lặp. Cặp còn lại chỉ có tiền tố đối chiếu. Phạm vi là Train55, cấu trúc chung. Không suy rộng sang Test25, Train75, cây ngoài miền OLD hỗ trợ hay toàn bộ huấn luyện và resume. |
| Dự báo dock có luôn khớp mô phỏng vật lý? | Công thức forecast được đối chiếu trực tiếp. Báo cáo E0 có fixture chờ dock dương, trong khi các rollout E0 không có chờ dương. Chưa có chứng cứ cho mọi tình huống sự kiện đồng thời. |
| Có thể khẳng định khả năng tổng quát hóa? | Test25 Instance 9 đã được dùng trong các phân tích thăm dò. Báo cáo không suy từ một seed, ablation hoặc hạn chế Top-K sang đánh giá độc lập. Giao thức đánh giá cuối lưu tại dự án còn ở dạng dự thảo. |
| Đổi cả dữ liệu huấn luyện, trần cây và cách chọn thì quy nguyên nhân thế nào? | Các cấu hình được định danh riêng. E1 khảo sát chọn cây trên quần thể r06, A1–C2 khảo sát Train size và trần cây trên evaluator NEW. Không quy chênh lệch mọi run lịch sử cho một yếu tố. |

## Nghiệm thu trình chiếu

- XeLaTeX chạy hai lượt để ổn định số trang. PDF có đúng 39 trang, kích thước 453.54 × 255.12 pt, tỷ lệ 16:9.
- Render đủ 39 trang bằng Poppler ở 144 dpi. Kiểm ảnh cho từng slide, kiểm thêm trang có giả mã, cây, công thức dài và bảng ứng viên ở độ phân giải render. Đã sửa xuống dòng giả mã và khoảng hở sơ đồ cây, sau đó biên dịch lại.
- Kiểm log XeLaTeX và bounding box văn bản của toàn bộ trang. File bàn giao chỉ gồm nguồn Beamer, PDF và hai bảng ghi kiểm chứng. Ảnh và log kiểm tra nằm ở thư mục tạm.

