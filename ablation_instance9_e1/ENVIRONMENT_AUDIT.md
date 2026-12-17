# Environment audit trước Ablation Study — GP–DPDP Instance 9

**Thời điểm kiểm tra:** 2026-11-30 09:43 Asia/Bangkok  
**Project:** `D:\LA\dvrpsim`  
**Thư mục nghiên cứu độc lập:** `D:\LA\ablation_instance9_e1`

Đây là thư mục cấp ngang với project, không nằm trong `gp_runs`. Báo cáo này và các artifact E1 đang có được lưu tại đây. Không quét đệ quy `gp_runs`; việc kiểm tra run chỉ dùng đường dẫn cụ thể và danh sách thư mục con cấp một.

## Kết quả xác minh

### Tiến trình và run đang hoạt động

- Đã đọc danh sách tiến trình Windows qua `Win32_Process`, gồm PID, PPID, tên, thời gian tạo và command line; đối chiếu process tree cho tiến trình trainer/Python. Lần kiểm tra cuối không tìm thấy tiến trình `python`, `pythonw`, `python3`, `py`, `trainer`, `worker` hoặc command line của `gp_dpdp_100_pop100`, `train_dpdp_gp`, `seed42_r05`, hay tên run Instance 9 liên quan.
- `Get-Process` cũng không thấy Python/trainer/worker. Process tree chỉ chứa process ứng dụng hiện tại và các shell kiểm tra, không có cây trainer quan sát được.
- `wsl --list --running` báo không có WSL distribution đang chạy.
- **Kết luận giới hạn:** tại thời điểm kiểm tra, không thấy run GP–DPDP nào hoạt động trong process namespace Windows/WSL quan sát được. Không thể xác minh process ở máy/môi trường khác; vì vậy theo ràng buộc người dùng, tiếp tục **bảo vệ r05 như thể nó đang Train với 16 worker**. Không được xem việc không thấy process hoặc lock là cho phép sửa run hay khởi chạy rollout.

### Cấu hình worker, lock, checkpoint và heartbeat

- `gp_runs\dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05\protocol.json` xác nhận `train_workers: 16`, executor `ProcessPoolExecutor/spawn`, cơ chế theo dõi process qua Windows Job PID list. Đây là **số worker được cấu hình**; không tìm thấy process để xác nhận số worker thực tế đang chạy.
- Không tồn tại `active_run.lock` tại `r05\active_run.lock` hoặc `r05\official_training\active_run.lock`. Đã kiểm tra cùng hai vị trí nông này tại các thư mục con trực tiếp của `gp_runs`; không có lock nào được tìm thấy. Không duyệt cây con sâu.
- `official_training\worker_progress.json` là artifact tiến độ gần nhất tìm được: generation 9, 70 unique rollout đã submit và hoàn tất, 70 hợp lệ, 0 lỗi; timestamp `2026-11-27T17:09:59.767223Z` (2026-11-28 00:09:59 +07). Đây là progress snapshot cũ, không phải heartbeat trực tiếp.
- `official_training\resume_checkpoint.json` tồn tại, ghi generation 9; file được sửa lần cuối khoảng 2026-11-28 00:10:33 +07. Không có trường trạng thái hoặc timestamp cập nhật live ở cấp cao nhất.
- `official_training\training_result.json` và `resume_result.json` cùng ghi `status: COMPLETED`, 10 generation, 1.000 member position; `completed_at_utc: 2026-11-27T17:10:33.418237Z` (2026-11-28 00:10:33 +07). `gp_test_attempt.json` ghi GP Test đã chạy một lần và hoàn tất với J `14151.75777777777777777777778`.
- Thư mục r05 được sửa lần cuối `2026-11-28 00:10:33 +07`. Tổ hợp artifact cho thấy run lưu trên đĩa đã hoàn tất tại thời điểm đó. Nó không giải thích được thông tin nói có process mới đang chạy; không có process hiện tại để xác định đó là run nào.

### CPU, RAM và ổ D

Snapshot lúc 09:43:46 +07 ngày 30/11/2026:

| Tài nguyên | Kết quả |
|---|---:|
| CPU | 12 core vật lý, 16 logical processor; load snapshot 19% |
| RAM | 15,63 GiB tổng; 3,00 GiB còn trống |
| Ổ D (NTFS) | 251,61 GiB tổng; 81,15 GiB còn trống |

Load CPU là một snapshot, có thể thay đổi ngay sau lúc đo. RAM còn trống thấp, nên không phù hợp để bắt đầu tác vụ tính toán nặng trong khi trạng thái tiến trình người dùng chưa rõ. Không có tác vụ nặng nào được chạy trong audit.

## Run lịch sử và thư mục nghiên cứu

| Run | Kết quả kiểm tra |
|---|---|
| `dpdp_100_orders_pop100_g10_seed42_r06` (Instance 9, 55/20/25) | Tồn tại tại `D:\LA\dvrpsim\gp_runs\...`; artifact đầy đủ cho audit/E1 đã lưu ngoài run. |
| `dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05` (Instance 9) | Tồn tại. Config ghi 16 worker; artifact training/test ghi COMPLETED ngày 27–28/11. Theo quy tắc an toàn, đây là **run cần bảo vệ như đang hoạt động** cho đến khi người dùng xác nhận trạng thái khác. |
| `dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r02` (Instance 9) | Không tồn tại ở đường dẫn trực tiếp trong `gp_runs`. Chưa có artifact r02 Instance 9 để audit lịch sử. |
| `dpdp_instance10_pop100_train75_no_validation_depth8_seed42_r02` | Tồn tại nhưng là Instance 10, không được dùng thay cho Instance 9 r02. |

Báo cáo audit Instance 9 trước đó nằm ở [`AUDIT_AND_E1.md`](AUDIT_AND_E1.md) trong `D:\LA\ablation_instance9_e1`. Các dữ liệu phục vụ ablation đã chuẩn bị cùng thư mục gồm `members_g0_g9.csv`, `top50_unique.csv`, `split_membership.csv`, `pending_validation.csv`, `conditional_test_candidates.csv`, `e1_plan.json` và script trích xuất chỉ đọc `extract_e1.py`.

## Trạng thái và việc tiếp theo an toàn

**Đã xác minh:** cấu hình r05 là 16 worker; artifact r05 trên đĩa ghi training và Test đã hoàn thành; lock live không có ở hai vị trí dự kiến; snapshot process Windows/WSL không thấy trainer/Python; r06/r05/Instance 10 r02 tồn tại; Instance 9 r02 không thấy; CPU/RAM/ổ D đã lấy snapshot; thư mục nghiên cứu độc lập đã xác định.

**Chưa xác minh được:** có process 16 worker nào chạy ngoài namespace Windows/WSL quan sát được hay không; liệu có run đang hoạt động ở môi trường khác; số worker thực tế của một process hiện hành; trạng thái mới hơn artifact r05 ngày 28/11; vị trí/artifact của Instance 9 r02 lịch sử.

**Run cần bảo vệ:** `D:\LA\dvrpsim\gp_runs\dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05`. Mặc dù snapshot process không thấy nó và artifact đã ghi COMPLETED, giữ nguyên source, cache, checkpoint, lock, data, rollout và output trong run này; không can thiệp process.

**Có thể tiếp tục an toàn:** đọc/đối chiếu các file metadata đã biết của r06/r05; hoàn thiện kế hoạch và bảng phân tích E1 bằng kết quả đã lưu; kiểm tra hash artifact với streaming/read-only code trong thư mục nghiên cứu độc lập; soạn cấu hình thí nghiệm và danh sách rollout còn thiếu mà không thực thi. Không chạy Validation, Test, simulation, benchmark hoặc Training cho đến khi người dùng xác nhận riêng. Không tự động khởi chạy nếu phát hiện process kết thúc.
