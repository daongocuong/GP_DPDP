# Tái lập E2.2

Chạy tại thư mục gốc workspace bằng Python 3.14.4. Môi trường phân tích dùng NumPy 2.5.5, SciPy 1.17.1 và Matplotlib 3.10.9. Có thể dùng môi trường riêng hoặc thư mục dependency tạm. Ví dụ PowerShell:

~~~powershell
$e22Deps = Join-Path $env:TEMP 'gp-dpdp-e22-plot-deps'
.\.venv\Scripts\python.exe -B -m pip install --target $e22Deps "numpy==2.5.5" "scipy==1.17.1" "matplotlib==3.10.9"
$env:PYTHONPATH = $e22Deps
$env:MPLCONFIGDIR = Join-Path $env:TEMP 'gp-dpdp-e22-mplconfig'
.\.venv\Scripts\python.exe -B dvrpsim/evolution_analysis_20261201/E2_2/analysis_scripts/analyze.py
~~~

- analyze.py đọc inventory E2.1, kiểm source pins, nối member với AST, Train summary, breeding log và RNG boundary. Nguồn GP được đọc tĩnh để trích tên terminal/primitive.
- render.py sinh 15 cặp PNG/SVG và các AST được chọn. Hình dùng backend Agg và vẽ từng node của AST gốc.
- summarize.py sinh báo cáo và ma trận kết luận. E2_3_REPLAY_PLAN.md là kế hoạch đọc kèm.
- Các số thập phân J gốc được giữ ở CSV. Tham chiếu file dữ liệu trong CSV/JSON dùng đường dẫn từ workspace. Parent IDs trong phạm vi run. Các ô rỗng ở G0 là trường breeding không áp dụng. Trạng thái REPLAY_REQUIRED đánh dấu phần cần kiểm bằng replay.
- Chương trình chỉ ghi đầu ra E2.2. Trình tự đọc artifact và trích số liệu không khởi động GP trainer, evaluator, simulator hay tiến trình replay.
