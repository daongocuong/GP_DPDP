# FAST2-A

Đoạn này chứa harness replay, profiling, benchmark và parity evidence. Mọi lượt dùng các cây đã lưu, partition cố định và simulator pinned. Không train GP.

## Chạy lại

Cần CPython 3.13.17 x64, SimPy, orjson, psutil, gói Windows release NEW10 có work/bench và hai native binary cùng build manifest. Nếu virtualenv release bị chuyển chỗ, chạy Python 3.13.17 gốc với Lib/site-packages của venv trong PYTHONPATH.

Từ thư mục gốc repository, đặt $bench tới work/bench và $built tới thư mục có binary và manifest. Dùng output mới trong workspace.

```powershell
$r = 'research/results/fast2_a'
python "$r/stage_main.py" . $built runtime/fast2a-main
foreach ($mode in @('main-new10', 'main-fast2-a')) {
    python "$r/replay.py" --bundle $bench --main-stage runtime/fast2a-main --mode $mode --single-rollout --out "runtime/results/benchmark_$mode"
    python "$r/replay.py" --bundle $bench --main-stage runtime/fast2a-main --mode $mode --warm-repeat --out "runtime/results/warm_$mode"
}
python "$r/summarize.py" runtime/results
```

`--smoke --parity-trace` so sánh hai cặp cây trên I17. `--profile --profile-decisions 24 --parity-trace` đo prefix trên bốn instance. Có thể build binary đo nội bộ bằng `build_native_profile.py` trong shell đã nạp MSVC, Windows SDK, setuptools và pybind11. Truyền thư mục build cho `--native-profile`. `profile_sqlite.py` đo ledger với DB mới.

## Evidence

- [Báo cáo](REPORT.md) gồm kết quả benchmark, profiling, parity và hướng FAST2-B.
- [Benchmark rows](benchmark.csv) và [tổng hợp](benchmark_summary.json) ghi mỗi lần chạy cùng số worker, CPU và dispatch wait.
- [Parity](parity.json) phân biệt rollout hoàn chỉnh với prefix profile. Mỗi JSON theo ca chứa tree hashes, evaluator hashes, ứng viên, audit và kết quả.
- [Semantic batch parity](semantic_batch_parity.json) chuẩn hóa order IDs cục bộ rồi so toàn bộ native inputs, outputs và R rank trace trên I41/I49/I57.
- [Profiling](profiling.csv), native profile JSON và [SQLite profile](sqlite_profile.json) lưu các pha riêng.
- [Provenance](provenance.json), [saved tree pairs](saved_tree_pairs.json) và [I57 legacy reproduction](priority/termination.json) ghi nguồn và đầu vào.
