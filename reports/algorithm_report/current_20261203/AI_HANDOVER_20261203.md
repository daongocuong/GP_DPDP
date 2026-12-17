# Bàn giao

Đọc REPORT_20261203.pdf, REPORT_20261203.tex và REPORT_20261203.md trong thư mục này. Chỉ các run A1, A2, C1, C2 thuộc phạm vi hiện tại. C2 là r05 lịch sử. Các chỉ mục inventory chứa cả bản ghi lịch sử, dùng cột disposition hoặc scope để lọc.

Nguồn thống kê là GENERATION_METRICS_CURRENT.csv và OPERATOR_CURRENT.csv được lọc từ E2.2/E2.3. Thận trọng với SOURCE_EVIDENCE.csv, các dòng HISTORICAL_REVIEW_REQUIRED cần đối chiếu lại trước khi trích dẫn.

Biên dịch từ thư mục báo cáo bằng xelatex REPORT_20261203.tex hai lần. Tái tạo bảng và hình bằng build_current.py từ root workspace, cần matplotlib và các artifact gốc.

## Cập nhật thực nghiệm không training (03/12/2026)

E2, E3.1, E3.2 và E1 sơ bộ đã được thực hiện sau bản báo cáo ban đầu. Bản đầy đủ, số liệu và giới hạn mới nhất nằm ở [báo cáo bổ sung](NO_TRAINING_RESULTS_20261203.md); bản slide ngang là [PDF](NO_TRAINING_RESULTS_20261203.pdf) và [TeX](NO_TRAINING_RESULTS_20261203.tex).

- E2: 252 snapshot, 3.738 candidate khả thi, sáu cây cố định; RAW khớp 252/252.
- E3.1: bốn treatment scaling, đo thay đổi ranking và top-1 trên cùng candidate set.
- E3.2: 15/15 full rollout Validation20 hoàn thành; feasibility/route và independent score audit PASS.
- E1 sơ bộ: phân tích 3.600 vị trí offspring từ A1/A2/C1/C2, không training mới.
- E1 chính thức và E3.3: NOT_RUN.

Các trạng thái PARTIAL/NOT_RUN ở phần kế hoạch bên dưới mô tả thời điểm trước đợt thực nghiệm này; dùng bảng cập nhật và CSV mới trong phụ lục để trích dẫn kết quả hiện tại.

