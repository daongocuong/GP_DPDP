# Bàn giao GP–DPDP ngày 03/12/2026

Mở [báo cáo trình chiếu PDF](REPORT_20261203.pdf) hoặc [nguồn Beamer](REPORT_20261203.tex). [Bản Markdown](REPORT_20261203.md) giữ diễn giải chi tiết. Mười mục dùng T1 làm ví dụ xuyên suốt, với các ô cho kết quả thí nghiệm mới ở §10. Đường dẫn tới nguồn trong các bảng là đường dẫn từ root workspace.

## Ký hiệu khi chỉnh sửa

Dùng ký hiệu trong paper [Horváth–Tamási](../../../1-s2.0-S2192437625000081-main.pdf). Giữ $s=(t_s,\Phi_s,\Psi_s)$, $\Phi_{s,v}=(\mathcal C_{s,v},\theta_{s,v})$, $\theta^j_{s,v}$, $x=(\widetilde\Phi_x,\widetilde\Psi_x)$ và $at,st,ft,dt$. Với mục tiêu, dùng $f=\lambda f_1+f_2$ của [Hao et al.](../../../2202.01256v1.pdf), với $\lambda=10\,000/3\,600$ khi thời gian tính bằng giây và trường lưu là J. Ký hiệu bổ sung gồm AST $\tau$, điểm $\rho_\tau$, candidate $c=(v,p,d)$ và terminal $(D,T,W,S,C)$. Các hình lịch sử còn dùng alias Δdist, Δtard, Δwait, slack và cap theo đúng thứ tự đó.

## Nối lại với nguồn

- [Kiểm kê hình](FIGURE_INVENTORY.csv) có một hàng mỗi file. Các lần xuất cùng một hình dùng chung figure_id. SHA-256 băm theo byte. Trường UNKNOWN giữ nguyên khi nguồn chưa xác nhận.
- [Kiểm kê cây](GP_TREE_INVENTORY.csv) ghi vị trí campaign, vị trí archive lịch sử, file AST và ánh xạ hình vào AST khi có. File hash và canonical AST hash là hai trường khác nhau. Với hình nhiều panel, có thể có nhiều hàng trỏ cùng file, theo các cây được liên kết.
- [Hình đã chọn](FIGURE_SELECTION.csv) nối số hình với ảnh nhúng, SVG/PDF gốc và dữ liệu. Dùng vector gốc khi dựng LaTeX. [Bản đồ hình](TASK_FIGURE_MAPPING.csv) bao phủ chín nhiệm vụ.
- [Nguồn bằng chứng](SOURCE_EVIDENCE.csv) ghim nguồn công thức, thống kê, operator và can thiệp. [Chỉ mục tài nguyên](RESOURCE_INDEX.csv) định vị bảng, script, AST và metadata ngoài khối rollout.
- [Chỉ mục 99 frame](HISTORICAL_SLIDES.csv) định vị hình/sơ đồ/bảng theo frame của Beamer V1/V2. [Danh sách hình cần bổ sung](FIGURES_TO_ADD_20261203.md) ghi điều kiện sử dụng.

## Các điểm cần giữ khi tiếp tục

- G7/M0 là winner A1 ở G7. Cha trực tiếp của G8/M5 là **G7/M74**. So lineage và hash trước khi gán cạnh cha–con. T1 thuộc Validation20. Hình 7 thuộc Test25 và dùng từ điển mã nhà máy riêng.
- A1–C2 có hai workload Train. C2 dùng lại r05. So diễn biến J trong cùng split. Validation20 nằm trong Train75. Test25 đã được quan sát trong các nghiên cứu trước.
- E1 lịch sử xét chọn cây Top-K trên r06. E1 mới xét tỷ lệ crossover. E2.2–E2.5 là tên các gói bằng chứng lịch sử. Giữ tên gói khi trích dẫn.
- E3.1 có rescore T1 từ vector lưu sẵn. E3.2/E3.3 cần receipts hợp lệ của thí nghiệm tương ứng trước khi ghi kết quả.

## Tái dựng kiểm kê và hai hình mới

Để biên dịch slide ngang 16:9, chạy **xelatex REPORT_20261203.tex** hai lần từ thư mục chứa tệp TeX. Giữ thư mục assets/tex đi kèm; các hình trong đó là bản PDF vector dùng riêng cho Beamer.

Từ root chạy **python reports/algorithm_report/20261203/build_inventory.py**. Script cần rg, Pillow, PyMuPDF và Matplotlib. Nó đọc danh sách tệp, manifest, CSV và SQLite ở chế độ chỉ đọc. Output nằm cùng báo cáo. Giữ các gói gốc trong workspace để truy xuất provenance. Tác vụ dựng hoạt động độc lập với trainer và simulator.
