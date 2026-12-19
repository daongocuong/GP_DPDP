# Train75 và Test25 trên F4 depth-matched

## Phạm vi và phương pháp

Phân tích ghép **160 cặp Train75/Test25 đã lưu**, gồm I01–I16, mutation 5% và 10%, GP seed 42–46. Cả 160 champion đều có audit PASS, và hash hai cây S/R khớp giữa hồ sơ train và test. Không chạy lại GP hay chấm lại simulator.

Train J được đối chiếu với Test J bằng Pearson và Spearman. Spearman xử lý quan hệ thứ hạng và giảm ảnh hưởng của độ lệch lớn. Các nhóm được tính riêng theo instance (n=10), mutation (n=80), seed (n=32), mutation×seed (n=16), và instance×mutation (n=5). Nhóm cuối nhỏ, có nhiều điểm đồng hạng, nên các hệ số của nhóm đó chỉ mang tính mô tả.

| Nhóm | n mỗi hệ số | Pearson | Spearman |
|---|---:|---:|---:|
| Tất cả các cặp | 160 | -0.009 | 0.419 |
| Mutation 5% | 80 | -0.027 | 0.364 |
| Mutation 10% | 80 | 0.471 | 0.464 |
| Sau khi trừ trung bình trong từng instance×mutation | 160 | -0.024 | 0.121 |

Pearson trên J gốc gần bằng 0, nhưng Pearson trên log1p(J) là **0.364**. Một số lượt Test có trễ rất lớn kéo đuôi phân phối dài. Spearman cho thấy Train J có xu hướng giữ được một phần thứ tự chung, song phần lớn tín hiệu này mất khi so sánh các seed trong cùng instance và cùng mutation.

## Theo instance, mutation và seed

Spearman theo instance dao động từ **-0.328 đến 0.565**, mỗi instance gộp hai mutation và năm seed. Spearman theo seed dao động từ **0.345 đến 0.487**, mỗi seed gộp 16 instance và hai mutation. Các kết quả đầy đủ có Pearson, Spearman và n cho từng nhóm trong [correlations.csv](correlations.csv).

### Correlation per instance

| Instance | n | Pearson | Spearman |
|---|---:|---:|---:|
| I01 | 10 | -0.24035614 | -0.26969984 |
| I02 | 10 | -0.27313184 | -0.32826899 |
| I03 | 10 | -0.03443794 | -0.00611624 |
| I04 | 10 | 0.35716506 | 0.56535216 |
| I05 | 10 | -0.81605446 | 0.17338209 |
| I06 | 10 | 0.51028757 | 0.55151515 |
| I07 | 10 | 0.69036200 | 0.49068323 |
| I08 | 10 | -0.53657223 | -0.04242424 |
| I09 | 10 | -0.24986842 | -0.21212121 |
| I10 | 10 | 0.35906719 | 0.13939394 |
| I11 | 10 | 0.59512923 | 0.53939394 |
| I12 | 10 | -0.41275940 | 0.08841463 |
| I13 | 10 | 0.24045656 | 0.45454545 |
| I14 | 10 | 0.19179559 | 0.44242424 |
| I15 | 10 | -0.20099473 | 0.43030303 |
| I16 | 10 | -0.03433783 | 0.28484848 |

### Correlation per GP seed

| Seed | n | Pearson | Spearman |
|---:|---:|---:|---:|
| 42 | 32 | -0.05891618 | 0.47891456 |
| 43 | 32 | 0.55761413 | 0.37708524 |
| 44 | 32 | 0.57570464 | 0.48703144 |
| 45 | 32 | 0.08073898 | 0.34457478 |
| 46 | 32 | 0.44298615 | 0.41444414 |

Trong 32 nhóm instance×mutation, mỗi nhóm chỉ có năm seed. Spearman trung bình là **0.210**, trung vị **0.300**, với **21 nhóm dương và 11 nhóm âm**. Nhiều nhóm có tie ở Train J hoặc Test J, khiến cỡ mẫu hữu hiệu còn thấp. Không nên xem hệ số từng ô như ước lượng ổn định của tương quan tổng thể. [Bảng 32 nhóm](instance_mutation_summary.csv) · [Heatmap Spearman](cell_spearman_heatmap.svg)

## Train xếp hạng seed có chọn được seed tốt nhất trên Test không

Trong mỗi nhóm instance×mutation, chọn seed có Train J nhỏ nhất rồi kiểm tra seed đó có đạt Test J thấp nhất không. Cho phép nhiều seed đồng hạng ở Train và Test, kết quả trùng tốt nhất ở **7/32 nhóm (21,9%)**. Xét riêng mutation 5% là **3/16**, mutation 10% là **4/16**. Có một nhóm đồng hạng Train ở mức tối thiểu. Thứ hạng Test của seed được Train chọn lệch trung bình **1,39 bậc** trong danh sách năm seed. [Chi tiết seed và thứ hạng](champion_selection_hits.csv) · [Thứ hạng từng seed](seed_ranks.csv)

## Quãng đường và trễ

| Train component | Test component | Pearson | Spearman |
|---|---|---:|---:|
| Quãng đường | Quãng đường | 0.698 | 0.724 |
| Trễ | Trễ | -0.009 | 0.366 |
| Train J tổng | Test quãng đường | 0.316 | 0.616 |
| Train J tổng | Test thành phần trễ | -0.009 | 0.251 |

Thành phần trễ chiếm **98,76% tổng Train J** và **99,64% tổng Test J** khi cộng điểm trên toàn bộ các lượt. Có trễ ở 62 lượt train và 54 lượt test. Dù vậy, thứ hạng Train delay score hầu như không tương quan với Test delay score ở mức gộp theo Pearson, và chỉ tương quan yếu đến vừa theo Spearman. Với mutation 10%, hai hệ số delay tăng lên **0.470/0.468**. Mutation 5% vẫn gần không tương quan theo Pearson (**-0.027**) và yếu theo Spearman (**0.252**). [Phân tích thành phần](component_correlations.csv) · [Biểu đồ thành phần](objective_components.svg)

Tín hiệu quãng đường chuyển sang Test tốt hơn nhiều so với trễ. Test J lại gần như do trễ quyết định, nên quan hệ khá tốt với Test distance không đủ để bảo đảm quan hệ với Test J tổng. Lượt cực đoan nhất là I12, seed 42, mutation 5%, có Test J **1.765.165,89** do **635.442 giây trễ**. Điểm cực đoan này làm Pearson trên J gốc nhạy mạnh với đuôi phân phối.

## Top5 đã lưu

Đủ Top5 cho cả **160 run**, tổng cộng **800 cặp cây**. top5_selection_lock.json ghi rõ chỉ dùng các cặp AST hợp lệ xuất hiện trong G0–G9, xếp theo Train J, delay, số node và hash, đồng thời validation_used=false và test25_used=false.

Top5 giúp thấy hiện tượng đồng điểm của fitness train. Ở **43/160 run**, cả năm ứng viên Top5 có cùng Train J. Trung vị chênh lệch Train J giữa hạng 1 và hạng 5 chỉ **2,51**. Tuy nhiên, các tệp không có Test25 score cho 800 ứng viên đó. Vì vậy, phân tích này không thể kết luận Top5 thay champion sẽ cải thiện Test. Không suy diễn hoặc tự tạo các điểm Test còn thiếu. [800 ứng viên và metric train](top5_train_candidates.csv) · [Tóm tắt Top5 mỗi run](top5_run_summary.csv)

## Train J phản ánh tổng quát hóa đến đâu

Train J có **khả năng phân biệt hạn chế** trong bộ kết quả này. Spearman gộp là 0.419, nhưng Pearson trên thang điểm gốc gần 0, tương quan Spearman sau khi loại ảnh hưởng trung bình từng instance×mutation chỉ còn 0.121, và seed có Train tốt nhất trùng seed Test tốt nhất trong 7/32 nhóm. Mối liên hệ về quãng đường mạnh, còn thành phần trễ — yếu tố gần như chi phối Test J — thay đổi đáng kể giữa train và test.

Đây là đánh giá trên 16 instance, 2 mức mutation và năm seed. Các seed cùng instance không phải mẫu độc lập hoàn toàn. Kết quả không chứng minh Train J vô dụng, nhưng không ủng hộ việc dùng một lần Train75 J làm tiêu chí duy nhất để tuyên bố khả năng tổng quát hóa hoặc chốt champion cuối cùng.

## Cải tiến fitness và chọn champion

1. **Tách outer Test25 khỏi mọi quyết định.** Giữ Test25 khóa đến khi protocol và champion selection được chốt. Không dùng các tương quan Test25 ở đây để chỉnh trọng số cho cùng benchmark.
2. **Dùng validation theo thời gian bên trong Train75 trong nghiên cứu tiếp theo.** Trước khi tiến hóa, chia Train75 theo thứ tự phát hành thành phần fit và các cửa sổ validation về sau. Evolution chỉ tối ưu phần fit. Dùng validation để chọn trong Top5, sau đó đóng băng model và mở Test25 đúng một lần. Việc chia phải được định nghĩa trước khi chạy để validation không rò ngược vào fitness.
3. **Đánh giá fitness trên nhiều cửa sổ lịch sử.** Trên phần fit, ghi riêng quãng đường, giây trễ, số đơn trễ và J cho từng cửa sổ hoặc kịch bản. So sánh mean J với một tiêu chí rủi ro đã đăng ký trước, chẳng hạn CVaR của các cửa sổ xấu. Chỉ chọn hệ số phạt/rủi ro qua validation trong Train75, không căn chỉnh theo Test25.
4. **Khai thác Top5 bằng validation độc lập.** Chấm năm ứng viên trên các cửa sổ validation nội bộ và chọn theo mean validation J cùng độ ổn định của trễ. Dùng độ phức tạp cây làm tie-break sau chất lượng validation. Các kết quả hiện có cho thấy 43 run có Top5 trùng Train J hoàn toàn, nhưng chưa có điểm validation hoặc Test25 cho Top5 để chứng minh cách này tốt hơn.
5. **Giữ riêng kiểm tra quãng đường và trễ.** Báo cáo cả hai thành phần cùng J để phát hiện trường hợp thứ hạng quãng đường tốt che khuất rủi ro trễ. Không tăng trọng số trễ dựa trực tiếp vào Test25 của bộ này.

Các bước trên là protocol để kiểm định ở thí nghiệm kế tiếp, không phải khẳng định rằng một fitness mới đã cải thiện kết quả. [Dữ liệu ghép 160 run](run_metrics.csv) · [Biểu đồ Train/Test](train_test_scatter.svg)

## Tệp kết quả

correlations.csv chứa hệ số theo instance, mutation, seed, mutation×seed, instance×mutation và dữ liệu sau khi loại trung bình từng ô. Các CSV khác chứa thành phần J, thứ hạng, hit-rate chọn seed tốt nhất và metric Train của Top5. Biểu đồ là SVG vector. Không có GP nào được chạy lại và không có kết quả train cũ nào bị ghi đè.


