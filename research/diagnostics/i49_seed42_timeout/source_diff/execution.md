# Đường thực thi trên Windows

Đối chiếu với [main tại thời điểm fetch](https://github.com/daongocuong/GP_DPDP/tree/a9c9fddfe14f0b4a87b948fd4ee645c3e289c9a6). Tên file và số dòng dưới đây theo snapshot đang thực thi. `files.csv` ghi SHA-256 byte gốc, `main_to_fixedm20.diff` so sánh văn bản đã chuẩn hóa BOM, xuống dòng và ẩn đường dẫn cục bộ. 35 tệp gồm mã chạy, mã mô phỏng được khóa, overlay và nguồn build. Khác biệt nội dung tập trung ở run.py, round_a_runner.py, f4_depthmatched_operator.py và extra_guard.py. Các SHA của main, cấu hình gốc và commit mô phỏng ngoại tuyến có vai trò khác nhau, xem environment.json. Binary native đã khớp SHA manifest. Kiểm tra mã C++ và Cython cũng khớp hash nguồn build.

## Đồng hồ và giới hạn

| Vị trí | Hành vi |
|---|---|
| run_i49_m20.py, invoke và main | Lấy khóa file, kiểm tra trạng thái đã hoàn tất, chọn resume theo runs. Truyền 12 worker. subprocess.run không giới hạn thời gian toàn seed. |
| e04_support.py 530–605 | Dùng perf_counter sau khi chuẩn bị bài toán, trước init. elapsed_seconds khi PASS tính cả mô phỏng, audit và verify, kết thúc trước khi dựng signature. Giá trị 120 giây và 7 ngày mô phỏng được truyền tới hàm đã bọc. model.wall_deadline chỉ dùng trong nhánh VNSME của routing_callback. |
| round_a_runner.py 275–277, 297, 331–350 | guarded_step thay tham số bằng 600 giây thực và 365 ngày mô phỏng. extra_guard.bind cài lại adapter để hàm bọc cuối đi qua instrument. |
| extra_guard.py 37–49 | Kiểm tra tham số đầu vào 600, đặt cả _speed_guard và giới hạn chuyển cho hàm gốc là 3.600 với I49–64 trong bản đã sửa. Mốc trước đó là 600. |
| speed.py 115–119 và 201–211 | Lấy deadline từ _speed_guard khi decide. Kiểm tra đầu mỗi group. Nhãn lỗi F4_GUARD_600 là literal dù giới hạn thực đã đổi. |
| run_dpdp_insertion.py 255–266 | Kiểm tra wall time trước env.step, kiểm tra trần thời gian mô phỏng độc lập. Một callback hoặc batch đang chạy có thể vượt mốc trước khi kiểm tra lại. Hai kiểm tra 406 và 418 thuộc CLI riêng. E04 gọi trực tiếp vòng lặp rồi audit và verify. |
| round_a_runner.py 575, 1004 | 120 giây là timeout khóa SQLite, 1 giây là nhịp chờ FIRST_COMPLETED. dispatch_seconds=600 là thời gian giữa hai quyết định trong mô phỏng. |
| scripts/replay.py | Tiến trình giám sát độc lập áp ngân sách thực 300 giây từ lúc bắt đầu đo từng replay, kể cả audit. Tiến trình con Windows có PID riêng dưới venv. Sai số dừng theo nhịp kiểm tra và lịch CPU. |

## Ledger và resume

- round_a_runner.py 899–963 tạo khóa từ context, F4, seed, thứ tự hash S/R, instance, Train75, simulator seed, contract và commit. Nội dung context ở 450–475 gồm hash runner, core, support, input và manifest native. extra_guard.py không nằm trong khóa đó. Hai mức timeout được ghi riêng theo lịch sử thực thi.
- 982–1093 loại khóa lặp trong batch, tra evaluations, submit các khóa thiếu. PASS qua kiểm tra audit, AST, số đơn, item, SHA payload và điểm J rồi commit. FAIL lưu failures và rollout_calls. elapsed_seconds của FAIL tính từ submit đến khi tiến trình cha thu lỗi nên gồm chờ, giao tiếp và thời gian chạy. active_futures có thể lớn hơn số worker. longest là cực đại gồm tuổi tác vụ đang chờ. done gồm cả lỗi cuối. ETA dựa trên số tác vụ đã thu trong batch.
- MAX_RETRIES=2. OSError, TimeoutError, BrokenProcessPool và MemoryError được xếp vào lỗi hạ tầng, chỉ retry trong train khi số lỗi cũ của khóa dưới 2. Resume vẫn submit khóa thiếu. Lần 4 sau nâng timeout đã dùng hết retry tự động do lịch sử 3 lần lỗi. G0 dừng sau khi thu các lỗi cuối. Cá thể thiếu kết quả không có J.
- 629–639, 1203–1211, 1300–1387 lưu checkpoint theo run, quần thể có thứ tự, trạng thái RNG và best. Kiểm tra config_hash, phục hồi quần thể, kiểm tra vị trí và tái dùng kết quả theo eval_key. Tiến sang thế hệ kế sau khi có kết quả đầy đủ. finalize_guard.py kiểm tra đủ vị trí, context và lỗi chưa giải quyết.

## Cách chạy candidate

worker_init nạp NEW10, speed, extra_guard, hold và xác minh vị trí cùng hash hai extension. Ở nhánh F4, speed.install thay make_candidate_source. Mỗi group gọi speed.encode rồi Graph.batch của f4batch. C++ duyệt xe, vị trí pickup rồi delivery sau phần khóa, kiểm tra tải và LIFO bằng prefix. Một lần break có thể cộng cả đoạn phương án vào bộ đếm loại. Số examined vì vậy là số cặp logic được hạch toán.

native/f4batch.cpp 105–115 đếm số xe phân biệt ghé mỗi nhà máy và cộng hai điểm mới. Khi số đếm vượt sức chứa cổng ở bất kỳ nhà máy nào, independent thành false cho cả batch. Điều kiện này bảo thủ, chưa khẳng định có hàng chờ thực. native/segments.inc 14–41 còn yêu cầu L ≥ 24, pickup khác delivery, không force_full và các điều kiện thời gian, điểm ghép, đích khóa. Bộ đếm accelerated tăng trên từng ứng viên đi qua segments.

f4batch.cpp 245–309. Với ứng viên khả thi ngoài nhánh segments, dựng lại trial, ghép điểm, thử tái sử dụng lịch xe khác hoặc chạy simulation khi cần, tính lại khoảng cách và duyệt đơn để lấy đặc trưng. C++ chấm S và giữ một finalist mỗi xe. speed.py 146–173 dựng đặc trưng R, scale F4, chuyển finalist cho InsertionPolicy.decide chấm R và tie-break. SelectedMetrics chỉ materialize cho phương án được truy cập. next_adapter.py 157–231 dùng fast_forecast cho dự báo compact và accounting. Snapshot.observe dùng predict_fixed_routes. Kiểm tra kế hoạch toàn đội trước và sau ở dpdp_insertion.py 325–410.

Nếu nhóm không có phương án, policy ghi deferred và xét lại ở kỳ sau. speed.install_epoch có thể công bố lại tuyến khi không còn yêu cầu mới hoặc deferred. Sau khi tất cả yêu cầu đã đến, không còn deferred hoặc pending và mọi item đã được cam kết, hold.py 54–83 giữ tuyến, khởi động xe rảnh còn việc, vẫn ghi trace, chạy sự kiện và kiểm tra giao hàng. Số kỳ Hold lớn có thể xuất hiện sau khi đã chọn xong toàn bộ nhóm.
