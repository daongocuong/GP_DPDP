> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# GP–DPDP E2.4 · Validation phả hệ và genetic operators

Ngày 01/12/2026 (Asia/Bangkok) · Instance 9 · simulator seed 0 · evaluator NEW.

| # | Câu hỏi | Trạng thái | Kết quả |
|---:|---|---|---|
| 1 | Mutation A1 cải thiện Validation J? | **VERIFIED** | 225.859,54 → 14.190,62, giảm 93,72%. Hai lượt lặp khớp. |
| 2 | Distance hay tardiness chi phối? | **VERIFIED** | Distance đổi 16,5 km, tardiness đổi -76.202 giây. Tardiness chi phối ΔJ. |
| 3 | Chất lượng Validation của cha? | **VERIFIED** | J 225.859,54 · 283,8 km · 81.289 giây, feasibility PASS. |
| 4 | Tiến bộ liên tục hay bước cuối? | **VERIFIED** | Recipient chain có 4 bước giảm và 3 bước tăng J. G0→cha đổi 204.724,54, cha→con đổi -211.668,92. |
| 6 | Train tốt hơn nhưng Validation kém hơn? | **VERIFIED** | 5 endpoint event A1 DAG so với P1; lineage_A1_G1/M2 có ΔTrain -1.476.894,28 và ΔValidation 71.798,65. |
| 7 | Cây phức tạp hơn và Validation kém hơn? | **VERIFIED** | 4 event A1 DAG tăng nodes và tăng Validation J so P1; lineage_A1_G1/M2 tăng 2 nodes và 71.798,65 J. |
| 9 | Event nào cần đọc trace? | **HYPOTHESIS** | Ưu tiên A1 G7/M74→G8/M5, hai ca cap và event Train tốt hơn nhưng Validation xấu đi. |
| 10 | Cần đổi feature, fitness hay operator? | **PARTIAL** | Có bằng chứng về hiệu ứng cục bộ. Chưa đủ holdout độc lập, seed hoặc trace đối chiếu để định hướng thay đổi thuật toán. |

[Ma trận bằng chứng](HYPOTHESIS_EVIDENCE_MATRIX.csv).

## Stage 1 · Phép thay terminal A1

A1 G7/M74 → G8/M5 giảm **93,72%** Validation J, nhờ tardiness giảm **76.202 giây** dù distance tăng **16,5 km**. Cả hai score được tái lập với trace SHA giống từng primary. [So sánh và full AST](A1_G8_M5_PARENT_CHILD_COMPARISON.md).

## Stage 2 · Best Train và Best-so-far theo thế hệ

Bảng CSV giữ cả hai chế độ xếp thứ hạng theo Decimal Train J, nodes và canonical AST. Các cây trùng hash dùng một receipt trong cùng evaluator fingerprint. Biểu đồ tách đơn vị và scale giữa Train55 và Validation20. [CSV](GENERATION_VALIDATION.csv) · [SVG](plots/GENERATION_VALIDATION.svg) · [PNG](plots/GENERATION_VALIDATION.png).

| Run | Validation G0 → G9 | Train↓ V↓ | Train↓ V↑ | Train↑ V↓ | Train↑ V↑ | Có tie |
|---|---|---|---|---|---|---|
| A1 | 1.078.332,88 → 14.190,62 | G1, G8 | — | — | — | G2, G3, G4, G5, G6, G7, G9 |
| C1 | 1.078.332,88 → 14.962,46 | G3, G5, G6 | G2 | — | — | G1, G4, G7, G8, G9 |

A1 tại G2 giữ nguyên Train J so G trước nhưng đổi genotype và đổi Validation J 1.792.039,22. Cùng Train J có thể che khác biệt khi so trên Validation20.

## Stage 3 · DAG đầy đủ A1

Đã đo 48 vị trí tổ tiên tính cả cây đích, 53 cạnh cha. Cạnh donor được gắn trạng thái vật liệu còn lại từ replay. Recipient chain của selected tree có các bước sau.

| Vị trí | Operator | Train J | Validation J | Δ Validation từ P1 | Receipt |
|---|---|---:|---:|---:|---|
| G0/M58 | G0 | 257.031,54 | 21.135,00 | — | [V042](evidence/V042/receipt.json) |
| G1/M18 | crossover_only | 597.163,60 | 116.437,13 | 95.302,13 | [V036](evidence/V036/receipt.json) |
| G2/M36 | crossover_only | 477.432,17 | 64.361,68 | -52.075,45 | [V026](evidence/V026/receipt.json) |
| G3/M73 | crossover_only | 85.900,30 | 325.431,78 | 261.070,10 | [V021](evidence/V021/receipt.json) |
| G4/M21 | mutation_only | 85.900,30 | 325.431,78 | 0,00 | [V019](evidence/V019/receipt.json) |
| G5/M22 | crossover_only | 85.900,30 | 80.821,42 | -244.610,37 | [V017](evidence/V017/receipt.json) |
| G6/M67 | mutation_only | 85.900,30 | 57.087,88 | -23.733,53 | [V015](evidence/V015/receipt.json) |
| G7/M74 | crossover_plus_mutation | 74.360,41 | 225.859,54 | 168.771,66 | [V001](evidence/V001/receipt.json) |
| G8/M5 | mutation_only | 42.994,75 | 14.190,62 | -211.668,92 | [V002](evidence/V002/receipt.json) |

Tổng ΔValidation J dọc recipient chain là -6.944,38. Bước giảm lớn nhất trên chuỗi là G5/M22 với ΔJ -244.610,37; bước cuối giảm 211.668,92. Chuỗi có cả bước cải thiện lẫn suy giảm khi các subtree được tạo hoặc chuyển tiếp. Mức delta của một bước là so với cha trực tiếp trên split đã khóa. [DAG SVG](lineage_graphs/A1_VALIDATION_LINEAGE.svg) · [Nodes/cạnh và provenance](LINEAGE_VALIDATION.csv).

## Stage 4–5 · Cap và hiệu quả theo event

[Depth cap G1/M5](DEPTH_CAP_VALIDATION_ANALYSIS.md) · [Node cap G9/M94](NODE_CAP_VALIDATION_ANALYSIS.md) · [Paired effects](OPERATOR_VALIDATION_EFFECTS.csv). Bảng giữ delta Training và Validation khi cả hai điểm có bằng chứng. Các event crossed có riêng đối chiếu với parent1 và parent2; event combined có dòng intermediate nếu đã đánh giá. Các đếm của DAG là số event theo vị trí. Cặp hash giống nhau có thể xuất hiện ở nhiều event. Điểm E1 OLD được giữ ngoài bảng E2.4 do không tương thích source. [Biểu đồ delta Train và Validation](plots/OPERATOR_VALIDATION_EFFECTS.svg).

| Event endpoint so P1 | Cặp hash riêng | Validation J giảm | Tăng | Giữ nguyên |
|---|---:|---:|---:|---:|
| crossover_only | 18 | 4 | 8 | 6 |
| crossover_plus_mutation | 6 | 4 | 1 | 1 |
| elite | 1 | 0 | 0 | 1 |
| mutation_only | 3 | 2 | 0 | 1 |
| reproduction | 7 | 0 | 0 | 7 |

Bảng đếm theo cặp hash có thứ tự trong mỗi nhóm operator. Đây là panel có chủ đích và các cặp còn chia sẻ tổ tiên.

[Chi phí và lưu trữ](STORAGE_REPORT.md) · [Kế hoạch trace E2.5](E2_5_DECISION_TRACE_PLAN.md) · [Mã tái lập](analysis_scripts/README.md). Kết quả chỉ áp dụng cho panel đã khóa, một simulator seed và development split. E2.4 đã dừng trước Test, training và sửa thuật toán.
