# GP–DPDP · Thư viện phương pháp và hình Giai đoạn 1

- [Báo cáo khoa học](STAGE1_REPORT.md) và [bàn giao độc lập](AI_HANDOVER_STAGE1.md).
- [Danh mục 36 hình](FIGURE_MANIFEST.csv) gồm ID ổn định, caption, scope, nguồn và đường dẫn SVG/PDF/PNG.
- [Bảng nghiệm thu](TASK_COMPLETION.csv) và [chỉ mục bằng chứng](SOURCE_EVIDENCE.csv).
- Dữ liệu tái sử dụng trong `data/` gồm bốn cá thể, thống kê, xếp hạng candidate T1, và Test25 visits từ log.
- Nguồn chỉnh sửa trong `scripts/`. Mỗi hình được tạo bằng Matplotlib; sửa nội dung hoặc bố cục bằng script hay biên tập SVG. PDF giữ vector và font. Hình theo tỷ lệ 16:9.

## Tái sử dụng trong Beamer

Dùng XeLaTeX hoặc LuaLaTeX với font hỗ trợ tiếng Việt như DejaVu Sans.
Từ thư mục chứa `latex/` và `figures/`, nạp module ở preamble.

```latex
\usepackage{fontspec,amsmath,amssymb,graphicx,algpseudocode}
\setsansfont{DejaVu Sans}[ItalicFont={DejaVu Sans},ItalicFeatures={FakeSlant=0.2}]
\algrenewcommand\textproc{\textsf}
\input{latex/notation.tex}
\input{latex/methodology.tex}
\input{latex/algorithms.tex}
\input{latex/examples.tex}
\input{latex/figure_references.tex}
```

Nếu file tuần nằm nơi khác, chỉnh đường dẫn `\input` và khai báo `\newcommand{\GPDPDPFigureRoot}{<path-to-research_stage1_20261203>}` trước khi nạp `figure_references.tex`. Dùng path tương đối hoặc tuyệt đối phù hợp quy trình biên dịch. Độ rộng giới hạn theo `\linewidth` và mặc định chiều cao `.72\textheight`.

```latex
% Nội dung có thể dùng trong bất kỳ frame nào
\GPDPDPRoutingRule
\GPDPDPfigure[.66\textheight]{t1_pair_insertion}
\GPDPDPfigurecaption{t1_pair_insertion}
```

Caption trên hình đã ghi nguồn. Khi hình dùng cả frame, tăng chiều cao tùy theme. Mỗi khối thuật toán dài nên có frame riêng hoặc dùng `\small`. `methodology.tex` có khối framework, biểu diễn, functions, terminals, routing, insertion count, scoring, evolution và scale. `examples.tex` có bốn AST dưới dạng công thức tách subtree. `algorithms.tex` có các khối epoch, insertion và evolution. Các tệp là module nội dung, không đặt class hay cấu hình theme.

## Tái tạo từ artifact

Giữ cấu trúc package dưới repo gốc để các script tìm thấy artifact so với thư mục cha. Python 3.11+ và Matplotlib 3.10+ dùng cho dựng hình. Các script chỉ đọc workspace ngoài thư mục Stage 1.

```sh
python -B scripts/read_artifacts.py
python -B scripts/make_figures.py
python -B scripts/build_reports.py
python -B scripts/verify_package.py
```

Mỗi bản PDF, SVG và PNG dùng chung cấu hình Matplotlib. Nguồn đo T1 và Test25 tách riêng. Các hình capacity, LIFO, precedence và dock contention là ví dụ lý thuyết được ghi nhãn. Hình khóa destination dùng V_1 của T1, với p=0 chỉ để minh họa vị trí ngoài miền sinh. Các tệp lưu sẵn có thể dùng để viết report hoặc dựng slide mà không cần chạy các script.
