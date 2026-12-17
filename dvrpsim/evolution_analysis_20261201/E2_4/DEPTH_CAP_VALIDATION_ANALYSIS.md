# Depth cap 5 so với 8 · G1/M5

Mỗi hàng là điểm đã đo trên cùng Validation20 bằng NEW. AST trung gian có receipt riêng hoặc dùng chung fingerprint với AST đã xuất hiện trong panel. Chỉ có Train J khi tìm được score lịch sử cùng tree hash trên Train55 nguồn tương thích.

| Case | Vai trò | Member / SHA prefix | Depth / nodes | Train J đã lưu | Validation J | Distance (km) | Tardiness (giây) | Receipt |
|---|---|---|---:|---:|---:|---:|---:|---|
| depth_A1_G1/M5 | parent1 | G0/M68 | 4 / 31 | 892.879,49 | 189.632,00 | 298,9 | 68.246 | [V050](evidence/V050/receipt.json) |
| depth_A1_G1/M5 | parent2 | G0/M77 | 4 / 25 | 136.756,28 | 25.979,12 | 298,4 | 9.331 | [V040](evidence/V040/receipt.json) |
| depth_A1_G1/M5 | post_crossover | 985b42dbfc68 | 4 / 31 | — | 141.942,30 | 322,6 | 51.076 | [V051](evidence/V051/receipt.json) |
| depth_A1_G1/M5 | final_child | G1/M5 | 5 / 33 | 90.484,68 | 29.317,03 | 265,7 | 10.535 | [V052](evidence/V052/receipt.json) |
| depth_B1_G1/M5 | parent1 | G0/M68 | 4 / 31 | 892.879,49 | 189.632,00 | 298,9 | 68.246 | [V050](evidence/V050/receipt.json) |
| depth_B1_G1/M5 | parent2 | G0/M77 | 4 / 25 | 136.756,28 | 25.979,12 | 298,4 | 9.331 | [V040](evidence/V040/receipt.json) |
| depth_B1_G1/M5 | post_crossover | 985b42dbfc68 | 4 / 31 | — | 141.942,30 | 322,6 | 51.076 | [V051](evidence/V051/receipt.json) |
| depth_B1_G1/M5 | final_child | G1/M5 | 6 / 35 | 232.999,80 | 78.019,77 | 307,2 | 28.065 | [V053](evidence/V053/receipt.json) |

| Case | So sánh | Δ Train J | Δ Validation J | Δ Validation km | Δ Validation tardiness, giây |
|---|---|---:|---:|---:|---:|
| depth_A1_G1/M5 | endpoint_vs_parent1 | -802.394,81 | -160.314,97 | -33,2 | -57.711 |
| depth_A1_G1/M5 | endpoint_vs_parent2 | -46.271,60 | 3.337,90 | -32,7 | 1.204 |
| depth_A1_G1/M5 | crossover_vs_parent1 | — | -47.689,70 | 23,7 | -17.170 |
| depth_A1_G1/M5 | crossover_vs_parent2 | — | 115.963,17 | 24,2 | 41.745 |
| depth_A1_G1/M5 | mutation_vs_post_crossover | — | -112.625,27 | -56,9 | -40.541 |
| depth_B1_G1/M5 | endpoint_vs_parent1 | -659.879,69 | -111.612,23 | 8,3 | -40.181 |
| depth_B1_G1/M5 | endpoint_vs_parent2 | 96.243,52 | 52.040,65 | 8,8 | 18.734 |
| depth_B1_G1/M5 | crossover_vs_parent1 | — | -47.689,70 | 23,7 | -17.170 |
| depth_B1_G1/M5 | crossover_vs_parent2 | — | 115.963,17 | 24,2 | 41.745 |
| depth_B1_G1/M5 | mutation_vs_post_crossover | — | -63.922,52 | -15,4 | -23.011 |
| depth_paired_G1/M5 | final_b_minus_a | 142.515,12 | 48.702,74 | 41,5 | 17.530 |

Cả hai dùng cùng P1/P2 và cùng AST sau crossover. Kết quả crossover được đo một lần. Hai phép mutation Grow tạo AST khác với depth 1 và 2 của subtree. Bảng trên tách delta sau crossover và delta mutation từ cùng intermediate. Child cap 8 trừ cap 5 có ΔValidation J **48.702,74**. Crossover giảm J so với P1 và tăng J so với donor P2. Hai mutation đều giảm J so với crossover intermediate. Cả hai con cuối vẫn có J cao hơn donor P2 trên Validation20. Kết quả G1/M37 cho Train75 để BLOCKED ngoài Train.

[AST từng bước](trees/DEPTH_CAP_AST.svg) · [PNG](trees/DEPTH_CAP_AST.png) · [Biểu đồ theo bước](plots/CAP_VALIDATION.svg) · [Bảng hiệu ứng](OPERATOR_VALIDATION_EFFECTS.csv) · [Cơ chế replay](../E2_3/FIRST_DIVERGENCE_ANALYSIS.md).
