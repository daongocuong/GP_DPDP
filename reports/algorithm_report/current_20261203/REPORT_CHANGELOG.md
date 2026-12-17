# Thay đổi phạm vi sau khi loại nhóm B

B1/B2 không còn trong RUN_INVENTORY.csv, GENERATION_METRICS.csv và REPLAY_TRANSITIONS.csv hiện tại. Thư mục w16 chỉ còn A1/A2/C1. C2 dùng đường dẫn r05 gốc. Một số bảng, hình và tài liệu tổng hợp cũ vẫn có B và được phân loại lịch sử hoặc ngoài phạm vi.

Thống kê hiện hành được tính lại theo A1/A2/C1/C2. Các hình fitness, diversity, mean nodes, mean depth được dựng lại từ 40 hàng generation còn lại. Các hình so sánh sáu run, cây B hoặc ca B1/C1 được đánh dấu OUT_OF_SCOPE. Source evidence và inventory lịch sử chứa đường dẫn đã mất được đánh dấu cần rà soát. Không suy diễn giá trị từ artifact đã xóa.

Các cặp A/C thay đổi đồng thời depth và cap nút. Cần đối chứng bổ sung để cô lập từng yếu tố. C2 là historical reuse. Kết quả một seed mô tả các quỹ đạo đã lưu.

Các bản trước trong reports/algorithm_report/20261203 giữ vai trò lịch sử. Báo cáo hiện tại ở thư mục này.

## Cập nhật thực nghiệm không training (03/12/2026)

E2, E3.1, E3.2 và E1 sơ bộ đã được thực hiện sau bản báo cáo ban đầu. Bản đầy đủ, số liệu và giới hạn mới nhất nằm ở [báo cáo bổ sung](NO_TRAINING_RESULTS_20261203.md); bản slide ngang là [PDF](NO_TRAINING_RESULTS_20261203.pdf) và [TeX](NO_TRAINING_RESULTS_20261203.tex).

- E2: 252 snapshot, 3.738 candidate khả thi, sáu cây cố định; RAW khớp 252/252.
- E3.1: bốn treatment scaling, đo thay đổi ranking và top-1 trên cùng candidate set.
- E3.2: 15/15 full rollout Validation20 hoàn thành; feasibility/route và independent score audit PASS.
- E1 sơ bộ: phân tích 3.600 vị trí offspring từ A1/A2/C1/C2, không training mới.
- E1 chính thức và E3.3: NOT_RUN.

Các trạng thái PARTIAL/NOT_RUN ở phần kế hoạch bên dưới mô tả thời điểm trước đợt thực nghiệm này; dùng bảng cập nhật và CSV mới trong phụ lục để trích dẫn kết quả hiện tại.

