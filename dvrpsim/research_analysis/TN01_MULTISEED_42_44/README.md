# TN01 Multi-seed GP–DPDP — Instance 9

Phân tích offline 12 run A1/A2/C1/C2 × GP seed 42/43/44. Báo cáo dùng Development Test25 đã được quan sát trong nghiên cứu; đây không phải Independent Test.

## Tái tạo

Từ `D:\LA`, chạy:

```powershell
& 'D:\LA\.venv\Scripts\python.exe' 'D:\LA\dvrpsim\research_analysis\TN01_MULTISEED_42_44\scripts\analyze_tn01.py'
& 'D:\LA\.venv\Scripts\python.exe' 'D:\LA\dvrpsim\research_analysis\TN01_MULTISEED_42_44\scripts\plot_tn01.py'
& 'D:\LA\.venv\Scripts\python.exe' 'D:\LA\dvrpsim\research_analysis\TN01_MULTISEED_42_44\scripts\build_manifest.py'
```

Script chỉ đọc các run nguồn và ghi các bảng/AST được trích xuất vào thư mục phân tích. Không chạy training hoặc rollout mới. Quantile dùng nội suy tuyến tính tại `(n−1)p`; độ lệch chuẩn dùng sample SD (`ddof=1`).

## Nội dung

- `REPORT.md`, `EXECUTIVE_SUMMARY.md`, `PROTOCOL_AUDIT.md`, `A1_CROSS_SEED_ANALYSIS.md`, `RESEARCH_FINDINGS.md`, `NEXT_EXPERIMENTS.md`
- `data/`: kết quả run, score audit, 120-generation metrics, best tree mỗi generation, population Feature frequency, convergence/operator diagnostics, pairwise/factorial statistics, protocol, top-10 tree, tie audit, evidence.
- `trees/`: AST JSON của 12 cây được chọn; `SELECTED_TREES.csv` ghi hash, expression, depth/node và operator/feature/ERC counts.
- `figures/`: hình được sinh từ artifact thật; các hình route/decision divergence chỉ sinh nếu có trace đồng bộ, hiện được đánh dấu UNKNOWN.
- `scripts/analyze_tn01.py`, `scripts/plot_tn01.py`, `scripts/build_manifest.py`: trích xuất/tính bảng, vẽ hình, lập manifest.
- `ARTIFACT_MANIFEST.csv`: hash SHA-256 và kích thước các tệp kết quả.

Không chứa sealed holdout, bản sao rollout đầy đủ, hoặc dữ liệu giả định. Dữ liệu thiếu được đánh dấu `UNKNOWN`, `MISSING`, `NOT_RUN` hoặc `NOT_ESTIMABLE`.

Execution audit cuối: 9,737 đường dẫn artifact nguồn đã mở/hash; 23 bảng CSV; 22 loại hình (66 PNG/SVG/PDF); 12/12 score match; tổng 113 file kết quả, 4,997,942 bytes. Route sequence và decision candidate ranking không đủ dữ liệu để vẽ.
