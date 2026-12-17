# Tái lập E2.4

E2.4 dùng Python 3.14.4 và evaluator NEW đã khóa theo SHA. Panel, plan và protocol được đóng băng trước rollout. Thư mục evidence hiện có chứa các rollout đã hoàn tất và receipt gốc.

Từ D:/LA, có thể dựng lại phân tích mà không chạy simulator:

~~~powershell
$e24PlotDeps = Join-Path $env:TEMP 'gp-dpdp-e24-plot-deps'
.\.venv\Scripts\python.exe -B -m pip install --target $e24PlotDeps "matplotlib==3.10.9"
$env:PYTHONPATH = $e24PlotDeps
$env:MPLCONFIGDIR = Join-Path $env:TEMP 'gp-dpdp-e24-mplconfig'
.\.venv\Scripts\python.exe -B dvrpsim/evolution_analysis_20261201/E2_4/analysis_scripts/analyze.py
~~~

- experiment.py prepare đọc provenance, kiểm split với loader đã ghim, xây panel và lưu LOCKED_PROTOCOL.json. Bước này dùng cho thư mục nghiên cứu mới.
- experiment.py run dùng đúng interpreter ablation_instance9_e1/e0_isolated/NEW/.venv/Scripts/python.exe. Thực thi tuần tự sau khi kiểm hash plan, model, dataset và runtime. Hàng đợi chỉ chứa Validation20. Lượt đã hoàn tất có receipt được kiểm hash khi đi lại harness.
- analyze.py kiểm receipt, trace, manifest và score độc lập rồi nối lại tất cả alias. reporting.py và render.py tạo báo cáo, bảng và hình từ kết quả đã lưu.
- Tất cả trường delta lấy con trừ cha hoặc AST sau trừ trước. Chỉ số J, distance, tardiness càng nhỏ càng tốt. Ô trống nghĩa là dữ liệu không áp dụng hoặc không có bằng chứng. Cột request_id nối alias và kết quả thực.
- Train J của intermediate có giá trị khi cùng canonical hash hiện diện trên Train55 lịch sử với score nhất quán và bằng chứng đi kèm. Các phân tích dùng Validation J đã đo. AST hash là duy nhất theo fingerprint môi trường, các vị trí lặp chỉ là alias của cùng phép đánh giá.
