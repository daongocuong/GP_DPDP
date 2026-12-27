# GP-DPDP • I49, seed 42, chẩn đoán timeout G0

Câu hỏi chính là vì sao cùng 2.250 đơn Train75, 100 xe, simulator seed 0, F4 và 12 worker mà một số cá thể hoàn tất trong vài phút, còn 17 cá thể vượt một giờ. Đọc [kết quả](findings.md), [đường thực thi](source_diff/execution.md) và [hướng tối ưu có kiểm tra parity](recommendations.md).

## Phạm vi và cách đọc

- [population_g0.csv](population_g0.csv) có một hàng cho mỗi vị trí **đánh số từ 0**. [trees_g0.json](trees_g0.json) giữ nguyên AST S/R. Phép chia trong expression tuân theo protected division của runner. [rollout_attempts.csv](rollout_attempts.csv) giữ 220 bản ghi từ ledger. Đối chiếu bằng eval_key. Các kết quả đánh giá đều từ ledger gốc.
- Nhóm A hoàn thành ở 600 giây. Nhóm B gặp timeout trong giai đoạn 600 giây rồi hoàn thành ở 3.600. Nhóm C vẫn bị kiểm duyệt phải ở 3.600 giây. Trường runtime chỉ có cho lượt hoàn thành. last_worker_s là thời gian quan sát đến khi thoát. Ngưỡng kiểm duyệt danh định riêng ở censor_limit_s. NA biểu thị dữ liệu vắng mặt hoặc đại lượng không xác định.
- [group_statistics.csv](group_statistics.csv) phân vị nội suy tuyến tính, sd tổng thể, n theo trường có dữ liệu. [runtime_analysis.csv](runtime_analysis.csv) Spearman dùng hạng trung bình khi đồng hạng, trên 83 lượt hoàn thành và trong từng nhóm có runtime. Biến timeout_at_3600 là chỉ báo C trong cả 100. [runtime_survival.csv](runtime_survival.csv) là bảng product-limit mô tả theo quan sát cuối mỗi cá thể. Không gộp lần thử trước thành mẫu độc lập. Các lượt ở hai thời điểm và tải máy khác nhau.
- [feature_frequency.csv](feature_frequency.csv) tách feature, literal, phép toán và shape theo vai trò. Shape giữ phép toán và thứ tự, thay tên feature bằng f và hằng bằng constant. [tree_similarity.csv](tree_similarity.csv) gồm 4.950 cặp, Jaccard đa tập cây con có nút gốc là toán tử, giữ nguyên lá và giá trị. Khi cả hai cây chỉ là lá, chỉ số này là NA.
- [environment.json](environment.json), [nguồn](source_diff/files.csv) và [diff](source_diff/main_to_fixedm20.diff) ghi phiên bản. So sánh [trước](integrity_before.json) và [sau](integrity_after.json) trên dữ liệu logic của ledger và byte checkpoint JSON. Bản sao SQLite tạo bằng API backup để lấy cả giao dịch đã commit trong WAL. Không lấy hash byte của riêng tệp .sqlite làm đại diện cho trạng thái có WAL.

## Telemetry

- [Danh sách replay](diagnostic_replay/selection.json) gồm toàn bộ C, cùng 5 vị trí mỗi nhóm A và B lấy hạng gần 0%, 25%, 50%, 75%, 100% theo runtime. Mẫu có chủ đích, không dùng để suy rộng tỷ lệ cho các seed khác.
- diagnostic_replay/events_NN.jsonl.gz lưu start, decision và tick, số đo tích lũy tới lần flush. Tệp groups_NN.jsonl.gz lưu từng nhóm hoàn tất. NN là position. Đọc bằng gzip.open với chế độ rt. Wall, CPU, sim tính bằng giây. rss_mb tính bằng MiB. Chỉ các chỉ số tài nguyên và đếm được xuất. Không có nội dung đơn hàng.
- Tại decision, appeared là số mã đơn gốc đã xuất hiện. accepted đếm mã có item đã nhận vào hệ thống trước khi simulator áp quyết định vừa trả về. pending là hiệu hai tập đó. delivered yêu cầu tất cả item của đơn đã giao. deferred đếm mã được policy trì hoãn ở kỳ này. orders và stops là hai mảng theo cùng thứ tự 100 xe, đếm mã đơn có điểm giao trên phần tuyến tương lai và số visit tương lai. active_vehicles là số xe còn visit, load_sd là độ lệch chuẩn số đơn tương lai. Đó là ảnh chụp hàng đợi công việc, không phải tổng số xe từng sử dụng.
- Tick nhắm mỗi 10 giây theo đồng hồ thực, phát ở biên nhóm hoặc event. Trong tick, epoch và sim có thể đã sang kỳ mới, trạng thái đội xe lấy từ decision hoàn tất gần nhất. Khi C++ giữ GIL, tick có thể muộn. Stack dùng faulthandler theo chu kỳ 10 giây độc lập. [Mẫu Windows](profiling/windows_samples.csv) gồm CPU tích lũy suốt đời tiến trình, working set và bộ đếm I/O tiến trình, có khoảng trống ở đầu và giữa các đợt. wall_approx_s tham chiếu thời gian sửa tệp start. RAM null ở đợt đầu do kiểu handle Windows, sau đó dùng pointer đúng kích thước. Không nội suy.
- [rollouts.csv](profiling/rollouts.csv) dùng quan sát cuối bền vững, gồm cả khi đang dở decision. [matched.csv](profiling/matched.csv) và [trung vị](profiling/matched_medians.csv) dùng đúng kỳ hoàn tất tại mốc sim hoặc mẫu cuối tại hay trước mốc wall, chỉ khi quan sát bao phủ mốc đó. Kiểm tra cột n và wall thực. [group_windows.csv](profiling/group_windows.csv) gom 100 nhóm liên tiếp. [adjacent_switches.csv](profiling/adjacent_switches.csv) lọc hai nhóm kề có cùng route_max, feasible lệch tối đa 10%, tỷ lệ accelerated từ ít nhất 80% về 0.
- Bộ đếm thời gian lồng nhau. event_s bao gồm callback đã kết thúc. decision_s gồm snapshot, kiểm tra, chọn và xuất quyết định. group_s gồm sinh và chấm finalist. enumeration_s và feature_inclusive_s đều chứa batch_s. metrics_s có phần forecast, snapshot_s có predict_s. trace_write_s đo ghi trace decision. Không cộng các cột này. Số đo có thể lệch biên khi dừng giữa một batch. Chi phí gọi Python và chuyển đổi pybind nằm trong batch_s. us_per_feasible lấy tổng thời gian batch chia số khả thi, kể cả chi phí cố định và kiểm tra phương án bị loại.
- forecast_candidates là bộ đếm logic bằng số phương án khả thi. forecast_s đo các lần đi qua Snapshot.forecast. Nhánh compact có lời gọi closure trực tiếp. Số vòng simulation nội bộ C++, thời gian thuần S, LIFO và forecast riêng từng ứng viên không được binary công bố. Giữ nguyên binary. R_score_s lấy gp_scoring_seconds từ quyết định hoàn tất. Thời gian ghi log, cập nhật tuyến nội bộ và I/O toàn bộ không có bộ đếm tách hoàn toàn. Stack cung cấp vị trí Python gần nhất với native, không giải mã bên trong C++.
- [stack_samples.csv](profiling/stack_samples.csv) đếm khung đầu mỗi mẫu. Dòng Timeout trong tệp stacks là nhãn đồng hồ của faulthandler. NA là mẫu không đọc được frame. [single_vs_parallel.csv](profiling/single_vs_parallel.csv) đối chiếu cửa sổ cùng nhóm ở đợt một worker. port_excess là max(số xe ghé riêng biệt cộng lần ghé mới trừ số cổng), tính theo điều kiện bảo thủ trong Graph.batch. Xem [các điểm chuyển](profiling/single_switches.csv).

## Tái lập trên Windows

Yêu cầu workspace riêng đã có nguồn FixedM20, benchmark hợp lệ, môi trường Python và snapshot như environment.json. Các script dùng thư mục gốc của workspace, thư mục repo con và thư mục riêng diag49_private ở cấp workspace. Giữ log riêng ngoài repo. Thực thi từ thư mục chứa README này với Python của môi trường GP. Stage yêu cầu thư mục riêng mới. Chỉ các bước stage và verify cần đọc ledger gốc. Replay chỉ sử dụng payload Train75 đã xác nhận SHA và các ma trận, đội xe.

```powershell
python -B scripts/extract.py --stage
python -B scripts/provenance.py
python -B scripts/statistics_g0.py
python -B scripts/replay.py
$env:I49_PROFILE_PAIR='1'
python -B scripts/replay.py
Remove-Item Env:I49_PROFILE_PAIR
python -B scripts/contrast.py
python -B scripts/extract.py --verify
python -B scripts/validate.py
```

Chạy scripts/resources.ps1 ở cửa sổ thứ hai trong lúc replay chính đang hoạt động để lấy bộ đếm bên ngoài. scripts/contrast.py đọc tệp resources.csv từ bước đó. Không chạy đồng thời hai supervisor. Từng lượt có thư mục riêng, bỏ qua thư mục đã có, không tự retry. Mã công bố gồm bản sửa metadata và handle RAM sau đợt đầu. Các giới hạn của lần thu thực tế được ghi trong findings.md.
