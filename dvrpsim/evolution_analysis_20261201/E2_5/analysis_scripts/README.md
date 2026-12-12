# Tái lập E2.5

Từ D:/LA, dùng Python 3.14.4. Phần thống kê và hình cần NumPy 2.5.5, SciPy 1.17.1, Matplotlib 3.10.9 trong một môi trường phân tích riêng.

~~~powershell
$deps = Join-Path $env:TEMP 'gp-dpdp-e25-plot-deps'
.\.venv\Scripts\python.exe -B -m pip install --target $deps "numpy==2.5.5" "scipy==1.17.1" "matplotlib==3.10.9"
$env:PYTHONPATH = $deps
$env:MPLCONFIGDIR = Join-Path $env:TEMP 'gp-dpdp-e25-mplconfig'
.\.venv\Scripts\python.exe -B dvrpsim/evolution_analysis_20261201/E2_5/analysis_scripts/analyze.py
~~~

Lệnh trên chỉ đọc replay đã xác minh và E2.4. Replay được thực hiện bằng interpreter đã ghim của NEW, với hai lệnh prepare và run của replay.py. Hàng đợi đã hoàn tất có verification.json theo execution ID. Không cần chạy simulator để dựng lại báo cáo.

- replay.py kiểm mọi receipt E2.4, khóa kế hoạch và xác minh baseline trace/selected score. instrument.py bọc đúng generator gốc trong process nghiên cứu. Gzip capture có state SHA, candidate list và số lượng rejects, cùng full snapshot cho mốc trọng tâm.
- ranking.py chấm hai cây trên mỗi danh sách candidate đã capture. Spearman và Kendall τ-b lấy raw scores, đặt trống khi phương sai bằng 0. Rank có full tie key. Inversion là cặp thứ tự đảo trong full total order. Candidate ID chỉ có nghĩa cùng group state.
- physical.py dựng lịch thực tế từ simulation.log, kiểm distance và tardiness với independent score gốc. Chờ dock là service request đến service start. Service là start đến finish. Carried travel là các chặng sau pickup trước arrival giao. Tổng per-order có thể chia sẻ cùng visit giữa các order.
- analyze.py, reporting.py và plots.py tạo bảng và hình. Các CSV ghi rõ source state, phase và delta child trừ parent. Alias a/b có thể cùng state SHA. Các vector synthetic chỉ dùng để kiểm số học.
- evidence/Rxxx lưu diagnostic replay từ E2.4 Vxxx. evidence/I001 và I002 lưu can thiệp thực nghiệm. E2.4 lưu receipt Validation và tham chiếu score Train lịch sử. Các full replay mới đều Validation20.
