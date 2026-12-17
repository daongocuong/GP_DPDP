> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Final research report — kết luận theo bằng chứng hiện có

Ngày 2026-11-30. **Chưa thực hiện đánh giá độ ổn định và tổng quát hóa chính thức.** Ablation chưa có run mới hoàn tất; Random Search chưa có fitness; E0 vẫn INCONCLUSIVE; E1 Top10/20/50 còn pending. Vì người dùng yêu cầu thực hiện sau ablation và Random Search, chưa chuyển sang Training/Test mới. Không commit, push, xóa artifact hoặc can thiệp trainer.

Kiểm tra Windows/WSL không thấy trainer phù hợp, nhưng chưa xác minh được trạng thái tiến trình 16 worker. Các ràng buộc bảo vệ vẫn áp dụng. Đã đọc 14 báo cáo Markdown trong ba thư mục nghiên cứu trước; RESEARCH_INPUTS.json ghi đường dẫn và SHA của từng file.

FINAL_PROTOCOL.md và FINAL_EXPERIMENT_MATRIX.csv đang ở trạng thái **DRAFT_BLOCKED**. Chưa chọn được cấu hình proposed dựa trên ablation hoàn tất; chưa có dataset được chứng nhận độc lập. Tên deliverable FINAL không hàm ý đã có kết quả final.

## Trả lời bảy câu hỏi nghiên cứu

| Câu hỏi | Bằng chứng | Kết luận được phép |
|---|---|---|
| 1. GP cải thiện qua evolution? | EVOLUTION_ANALYSIS: r06 Best G0 80939.2622 xuống 42994.7489, giảm 46.8802%; r05 451684.8733 xuống 340793.5711, giảm 24.5506%. Cây được chọn r06 xuất hiện G8/M5, r05 G7/M75. | Có cải thiện Best Train quan sát được trong từng run seed42 và workload riêng. Chưa chứng minh các toán tử tiến hóa tốt hơn Random Search hoặc kết quả ổn định qua seed. |
| 2. GP tốt hơn Random Search? | GP_VS_RANDOM_SEARCH_REPORT ghi 112 cây đã lưu nhưng chưa có fitness RS; reuse GP chưa được chấp nhận. | Chưa đủ bằng chứng về Train, tốc độ hoặc Test. |
| 3. Validation giúp lựa chọn cây? | E1_SELECTION_RESULTS: Best Train và Best Validation Top5 cùng hash 47747697…, Test J 72.72; còn thiếu 45 Validation. | Trong Top5 r06 đã kiểm, Validation không đổi winner. Không thể suy thành Validation vô ích; chưa hoàn tất TopK rộng và đối chiếu held-out. |
| 5. Maximum depth/nodes ảnh hưởng thế nào? | Source xác nhận OLD không nhận cây r05 depth7, NEW mở depth8/None; ma trận A/B/C chưa hoàn tất. | Đã chứng minh khác miền tìm kiếm, chưa xác định ảnh hưởng performance hoặc tương tác. |
| 6. Kết quả tốt ổn định qua nhiều GP seed? | Nghiên cứu lịch sử đang xét chỉ có seed42; chưa có các run 43/44 hoặc 42–51. | Chưa có mean, SD, IQR hoặc CI nhiều seed để kết luận. |
| 7. Cây tổng quát hóa trên dữ liệu chưa dùng chọn cấu hình? | Test25 đã được xem nhiều lần; target độc lập chưa qua eligibility audit; chưa có transfer mới. | Chưa chứng minh. Phải tách huấn luyện lại trên instance mới với chuyển giao trực tiếp cây đã khóa. |

Raw Train J của 55 và 75 đơn không phải cùng workload. Historical Test J r06 72.72 và r05 14151.7578 không tạo thành paired ablation hoặc independent final test. Không dùng hai số này như hai independent replicates để vẽ boxplot hoặc tính CI.

## Những gì đã chuẩn bị

FINAL_PROTOCOL mô tả gates, danh sách seed, lựa chọn cây, budget, chronological split, reset đội xe, baseline và cách tách chi phí. Cấu hình proposed, dataset IDs và source/runtime freeze còn chờ hoàn tất các bước trước.

FINAL_EXPERIMENT_MATRIX có 104 hàng kế hoạch điều kiện: preliminary seeds42–44 và formal42–51, các vai trò phương pháp và hai câu hỏi retraining/transfer. Đây không phải 104 run độc lập cần khởi động ngay. Formal chỉ bổ sung seed45–51 khi preliminary tương thích protocol; baseline deterministic được reuse theo instance, không nhân thành nhiều replicates.

MULTI_SEED_RESULTS và INDEPENDENT_TEST_RESULTS có schema J, distance, tardiness, runtime, latency và provenance; mọi hàng hiện NOT_RUN. Không điền 0 hoặc historical score vào kết quả độc lập chưa thực hiện.

STATISTICAL_ANALYSIS quy định paired effects, uncertainty đúng cấp dataset, xử lý invalid và các bảng/hình cần xuất. Chưa có dữ liệu để vẽ boxplot, convergence curve hoặc paired plot chính thức; không tạo hình bằng điểm giả.

## Công việc còn chặn thực thi

Cần hoàn tất development ablation và Random Search/evaluator gates; xác minh trainer và tài nguyên; khóa reference/proposed/RS/baseline trước independent Test; chứng nhận lịch sử sử dụng instance và workflow final data.

Source hiện niêm phong Instance7,8,15,16. Trong nhiệm vụ này không đọc nội dung, đổi tên đường dẫn hoặc sửa loader để bypass. Đây chỉ là các ứng viên có thể dành cho final, chưa phải bằng chứng dữ liệu độc lập. Sau khi khóa tiêu chí tuyển chọn mới tạo split manifest và kiểm demand, slack, release time, factories theo workflow phù hợp; không dùng Test để tune cấu hình.

Sau đó mới chạy preliminary3 seed, đo tài nguyên, kiểm resume/retention và cân nhắc formal10 seed theo budget đã định. Không tự khởi chạy khi phát hiện trainer kết thúc. Mọi kết luận superiority hoặc generalization hiện vẫn là giả thuyết chờ bằng chứng thực nghiệm.
