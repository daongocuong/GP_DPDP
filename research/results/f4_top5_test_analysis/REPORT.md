# F4 Depth-matched: hậu kiểm Top5 trên Test25

## Phạm vi và giao thức

Đánh giá đủ **800 cặp cây Top5**: 160 lượt huấn luyện trên I01–I16, mutation 5%/10%, GP seed 42–46. Top5 chỉ gồm các cặp AST hợp lệ từ G0–G9; cả 160 `top5_selection_lock.json` đều ghi `validation_used=false` và `test25_used=false`. Rank 1 trùng hash S/R với champion đã công bố ở cả 160 lượt.

Không train lại GP. Dùng đúng Test25 payload, simulator seed 0, evaluator F4 đã chốt, commitment v3 và cùng hash vị trí xuất phát. **162 dòng candidate** được đối chiếu trực tiếp với kết quả Test25 champion đã lưu (160 rank 1 và hai ứng viên khác trùng cặp cây champion của lượt cùng instance); chấm **638 rollout mới** cho các cặp cây còn lại. Tất cả 800 dòng PASS audit. VNSME được đối chiếu bằng 16 Test25 score cùng payload/vị trí xuất phát và ngân sách tìm kiếm **1 giây mỗi dispatch**: tái sử dụng 4 score đã lưu và chạy 12 mới, tất cả PASS.

Test25 chỉ được dùng cho phân tích hậu nghiệm theo yêu cầu. Không dùng kết quả này để đổi hay chọn lại champion chính thức. J thấp hơn là tốt hơn; `J = distance_km / 5 + total_tardiness_seconds × 10000 / 3600`. Các cột quãng đường và trễ vẫn được phân tích riêng để giải thích J.

## Kết quả Top2–Top5 so với champion

Mỗi rank có 160 so sánh ghép với champion cùng run. “Vượt champion” nghĩa là Test25 J thấp hơn nghiêm ngặt. Mức cải thiện J có dấu dương khi ứng viên tốt hơn.

| Rank | Vượt champion | Mean cải thiện J | Median cải thiện J | Zero-delay | Vượt VNSME | Mean quãng đường (km) | Mean tổng trễ (giây) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Top2 | 34/160 (21.25%) | 9164.959736 | 0.000000 | 105/160 (65.62%) | 21/160 (13.12%) | 260.176 | 1804.662 |
| Top3 | 41/160 (25.62%) | 8305.101861 | 0.000000 | 106/160 (66.25%) | 22/160 (13.75%) | 263.372 | 2113.981 |
| Top4 | 38/160 (23.75%) | 7061.565958 | 0.000000 | 104/160 (65.00%) | 18/160 (11.25%) | 264.038 | 2561.606 |
| Top5 | 45/160 (28.12%) | 9618.335778 | 0.000000 | 106/160 (66.25%) | 21/160 (13.12%) | 263.348 | 1641.219 |

Gộp Top2–Top5, **158/640 (24.7%)** ứng viên có Test25 J thấp hơn champion; 270/640 hòa và phần còn lại kém hơn. Mean cải thiện J của nhóm này là **8537.490833**, median **0.000000**. Trong 160 run, ít nhất một cây Top2–Top5 tốt hơn champion ở **65/160 (40.6%)**. Khi lấy cây tốt nhất trong Top5 của từng run để mô tả hậu nghiệm, J tốt hơn champion trong **65/160** run; đây không phải lựa chọn champion mới.

| Mutation | n Top2–Top5 | Vượt champion | Hòa champion | Mean cải thiện J | Mean Δ km | Mean Δ trễ (giây) | Zero-delay | Vượt VNSME |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 5% | 320 | 81/320 (25.31%) | 123 | 21377.798993 | 7.533 | -7696.550 | 64.69% | 42/320 (13.12%) |
| 10% | 320 | 77/320 (24.06%) | 147 | -4302.817326 | 4.408 | 1548.697 | 66.88% | 40/320 (12.50%) |

## 43 lượt có Train J bằng nhau ở cả Top5

Trong 43 nhóm này, Train J không phân biệt được năm ứng viên. Trên Test25, có **4/43** nhóm mà ít nhất một ứng viên Top2–Top5 thấp J hơn champion; champion vẫn đồng hạng tốt nhất với một cây khác ở **39/43** nhóm. Khoảng Test25 J lớn nhất trừ nhỏ nhất trong Top5 có median **0.000000** và mean **756.172403**. Có 2/43 nhóm có khác biệt zero-delay giữa các cây.

Các trường hợp đồng Train J: I01/M05/S42, I01/M10/S42, I01/M10/S43, I02/M05/S44, I03/M05/S43, I03/M10/S45, I04/M10/S42, I04/M10/S44, I04/M10/S45, I04/M10/S46, I05/M05/S42, I05/M10/S42, I05/M05/S43, I05/M10/S43, I05/M10/S44, I05/M10/S46, I06/M05/S42, I06/M10/S43, I06/M10/S44, I06/M10/S46, I07/M05/S42, I07/M10/S42, I07/M05/S43, I07/M10/S43, I07/M05/S44, I07/M05/S45, I07/M10/S45, I08/M10/S42, I08/M05/S44, I08/M05/S45, I08/M05/S46, I09/M05/S45, I11/M10/S42, I11/M10/S44, I11/M05/S46, I12/M10/S42, I12/M05/S46, I14/M05/S43, I15/M05/S43, I15/M10/S44, I16/M05/S42, I16/M05/S43, I16/M05/S45.

Đây là bằng chứng trực tiếp rằng khi fitness Train hòa, tie-break hiện tại đôi khi xếp một cây trước mà Test25 J của nó cao hơn cây khác trong Top5. Nó cho thấy **candidate pool đã chứa một cây tốt hơn theo hậu kiểm Test25 ở các nhóm trên**; nó không chứng minh cây đó sẽ tốt trên dữ liệu mới hơn Test25 và không được dùng để thay champion.

Trong 43 nhóm đồng Train J, cả năm ứng viên có Test25 J giống hệt nhau ở **35/43** nhóm.

## Champion, Top5-best và VNSME theo instance

VNSME dùng cùng Test25, simulator seed 0 và ngân sách tìm kiếm 1 giây mỗi dispatch. Mỗi instance có 10 run GP (hai mutation × năm seed); tỷ lệ thắng theo ứng viên là mô tả trên các cặp run, còn VNSME có một score cho từng instance.

| Instance | Mean champion J (10 run) | Mean best-in-Top5 J (10 run) | Run có cây thay thế thắng champion | VNSME J | Ứng viên Top5 thắng VNSME |
|---|---:|---:|---:|---:|---:|
| I01 | 50.674000 | 50.660000 | 1/10 | 37.46 | 0/50 |
| I02 | 263.746444 | 26.592000 | 3/10 | 22.16 | 0/50 |
| I03 | 20293.155333 | 8875.637333 | 8/10 | 36.02 | 1/50 |
| I04 | 40.784000 | 39.950000 | 2/10 | 32.8 | 0/50 |
| I05 | 1387.289333 | 37.028000 | 1/10 | 30.06 | 0/50 |
| I06 | 314.278889 | 151.518889 | 4/10 | 24.36 | 0/50 |
| I07 | 51.406000 | 50.886000 | 2/10 | 39.4 | 0/50 |
| I08 | 130.488222 | 129.266222 | 4/10 | 22.8 | 8/50 |
| I09 | 291.639556 | 55.748000 | 4/10 | 29.56 | 0/50 |
| I10 | 13842.793556 | 8568.547778 | 8/10 | 48.4 | 0/50 |
| I11 | 635.738222 | 66.718000 | 2/10 | 77.46 | 43/50 |
| I12 | 178097.187556 | 1254.911778 | 5/10 | 6984.5 | 46/50 |
| I13 | 2192.914444 | 253.705333 | 6/10 | 53.66 | 0/50 |
| I14 | 2970.273333 | 965.008222 | 2/10 | 61.22 | 3/50 |
| I15 | 2610.439111 | 42.956000 | 7/10 | 25.56 | 0/50 |
| I16 | 4506.334000 | 1351.835556 | 6/10 | 61.64 | 1/50 |

Trên 160 champion, J thấp hơn VNSME ở **20/160** cặp instance-run, bằng ở 0 và cao hơn ở 140. Trong toàn bộ 800 candidate, 102/800 có J thấp hơn VNSME cùng instance. So sánh này không cân bằng ngân sách tính toán: VNSME dùng 1 giây tìm kiếm mỗi dispatch, GP dùng cây đã tiến hóa và không được train lại ở bước hậu kiểm.

## Thành phần J và độ trễ

| Nhóm | n | Mean J | Median J | Worst J | Mean km | Mean trễ (giây) | Mean đơn trễ | Zero-delay |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| official_champion | 160 | 14229.946375 | 61.830000 | 1765165.886667 | 256.763 | 5104.294 | 0.681 | 106/160 (66.25%) |
| Top2-Top5 alternatives | 640 | 5692.455542 | 61.440000 | 566348.368889 | 262.733 | 2030.367 | 0.584 | 421/640 (65.78%) |
| best Top5 in each run (post-hoc) | 160 | 1370.060569 | 54.390000 | 45436.100000 | 256.206 | 474.775 | 0.250 | 130/160 (81.25%) |
| VNSME | 16 | 474.191250 | 36.740000 | 6984.500000 | 206.894 | 155.812 | 0.062 | 15/16 (93.75%) |

Các thống kê theo rank nằm trong [component_summary.csv](component_summary.csv). Bảng đầy đủ từng ứng viên có Test25 J, late orders, tổng thời gian trễ, quãng đường, chênh lệch so với champion và VNSME trong [top5_vs_baselines.csv](top5_vs_baselines.csv). Zero-delay nghĩa là tổng tardiness bằng 0 giây; nó khác với trường hợp J thấp hơn nhưng vẫn có trễ.

Vì J nhân trễ với hệ số lớn, vài lượt trễ cực đoan có thể chi phối mean và Std. Báo cáo vì vậy kèm median, worst J, số đơn trễ, tổng giây trễ và quãng đường. [instance_summary.csv](instance_summary.csv) và [run_best_candidate.csv](run_best_candidate.csv) cho phép xem trường hợp theo từng instance/run.

Gộp 640 ứng viên Top2–Top5, quãng đường trung bình tăng **5.970 km**, nhưng tổng thời gian trễ giảm **3073.927 giây** và số đơn trễ giảm **0.097 đơn mỗi candidate** so với champion. Zero-delay là **65.78%** so với **66.25%** ở champion. Median cải thiện J bằng 0, nên mức tăng mean chủ yếu do một số lượt giảm các khoản trễ rất lớn; kết quả điển hình thường hòa điểm.

## Kết luận: GP chưa tìm hay chọn sai?

- Trong **65/160 run**, GP đã lưu trong Top2–Top5 ít nhất một cây có Test25 J thấp hơn champion rank 1. Các run còn lại không có ứng viên Top2–Top5 tốt hơn trên Test25; điều này chỉ giới hạn trong năm cây lưu từ G0–G9.
- Vì rank 1 trùng đúng champion và mọi candidate trong Top5 đã được lưu trước khi Test25 được chấm, các trường hợp thắng ở trên cho thấy **tìm kiếm đã tìm ra một ứng viên tốt hơn theo Test25 nhưng Train-based ranking không đặt nó ở đầu**. Ở những run không có alternative tốt hơn, kết quả không phân biệt được GP chưa tìm ra cây tốt hơn, hay cây tốt hơn đã bị loại khỏi Top5.
- Tại 43 nhóm Train J đồng hạng, Test25 vẫn tách được các cây: có 4/43 nhóm mà cây không phải rank 1 cho J thấp hơn. Điều này củng cố hạn chế của Train J/tie-break, nhưng đây là phân tích hậu nghiệm.
- Không thay champion. Dùng Test25 để tái chọn trong cùng tập 800 cây sẽ gây leakage; một cách chọn mới cần validation theo thời gian độc lập ở lần nghiên cứu kế tiếp và chỉ mở test ngoài một lần.

## Biểu đồ

- [Tỷ lệ Top2–Top5 thắng champion theo mutation](rank_win_rates.svg)
- [Candidate Test J so với champion Test J, trục log](candidate_vs_champion_j.svg)
- [Kết quả của 43 nhóm đồng Train J](tied_train_j_test_outcomes.svg)
- [Quãng đường và độ trễ trung bình theo rank](distance_and_tardiness_by_rank.svg)

## Tệp dữ liệu và giới hạn

- [800 kết quả Test25](top5_test25.csv) · [So sánh với champion và VNSME](top5_vs_baselines.csv)
- [Tóm tắt theo rank/mutation](candidate_rank_summary.csv) · [Gộp Top2–Top5 theo mutation](mutation_summary.csv) · [Theo instance](instance_summary.csv)
- [Best cây mỗi run](run_best_candidate.csv) · [43 run đồng Train J](all_train_j_tied_43.csv) · [Thành phần objective](component_summary.csv)
- [800 AST Top5](top5_candidate_inventory.jsonl) · [Manifest đánh giá](evaluation_manifest.json)

Chỉ năm candidate được lưu cho từng run được đánh giá; không suy luận về cây GP chưa nằm trong Top5. Top5 được xếp theo Train J và tie-break của selection lock; Test25 không được dùng để sửa thứ hạng chính thức. VNSME có budget riêng 1 giây mỗi dispatch và không đại diện cho cùng ngân sách CPU với GP.
