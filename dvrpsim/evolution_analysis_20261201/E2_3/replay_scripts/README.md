# Tái lập E2.3

Chạy từ workspace bằng Python 3.14.4. Engine chỉ dùng thư viện chuẩn. Vẽ SVG và PNG dùng Matplotlib 3.10.9 trong môi trường phân tích riêng. Ví dụ PowerShell:

~~~powershell
$e23Deps = Join-Path $env:TEMP 'gp-dpdp-e23-plot-deps'
.\.venv\Scripts\python.exe -B -m pip install --target $e23Deps "matplotlib==3.10.9"
$env:PYTHONPATH = $e23Deps
$env:MPLCONFIGDIR = Join-Path $env:TEMP 'gp-dpdp-e23-mplconfig'
.\.venv\Scripts\python.exe -B dvrpsim/evolution_analysis_20261201/E2_3/replay_scripts/run_replay.py
~~~

Nếu chỉ dựng lại báo cáo và hình từ các đầu ra đã VERIFIED, chạy research.py thay cho run_replay.py.

- engine.py biên dịch riêng các hàm thuần được ghim theo source. Hàm GP chuẩn dùng làm đối chứng cho hàm có instrumentation.
- run_replay.py chạy pilot, các transition trọng tâm, hai lượt G0–G9, rồi ghi bảng verification, lineage, gzip log và kho SQLite.
- research.py, reporting.py và draw.py tổng hợp facts, subtree provenance, DAG, bảng hiệu quả operator và hình.
- Trong OPERATOR_ATTEMPTS.jsonl.gz, record transition chứa ranked population. Mỗi record breeding_event chứa run, generation_from, generation_to, member, cha, RNG calls, selections và attempts. rank_index và path đều bắt đầu từ 0. bit_draws gồm số bit yêu cầu và kết quả trả về, kể cả draw bị loại bên trong choice. Dữ liệu cuối mỗi event có digest RNG. Full RNG boundary đọc từ artifact lịch sử đã dẫn nguồn.
- SQLite trees/AST.sqlite có bảng ast(tree_sha256, canonical_ast). tree_sha256 là khóa duy nhất cho AST, subtree và candidate có thể bị reject. canonical_ast là JSON theo byte canonical. Ví dụ truy xuất chỉ đọc bằng Python:

~~~python
import sqlite3
from pathlib import Path

db_path = Path("dvrpsim/evolution_analysis_20261201/E2_3/trees/AST.sqlite")
with sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True) as db:
    ast_json = db.execute(
        "SELECT canonical_ast FROM ast WHERE tree_sha256 = ?", (tree_hash,)
    ).fetchone()[0]
~~~

retry_count đếm các lần thử sau attempt 1. trigger_depth và trigger_nodes là trạng thái tại điểm validator dừng, còn exceeds_depth và exceeds_nodes dùng kích thước toàn candidate. Các hash intermediate không được gán Train J. Scripts chỉ ghi trong E2_3, đọc nguồn lịch sử và bảng E2.1/E2.2.
