# Kiểm toán F4 Adaptive Multi-scenario tại 48d8774

- BASELINE_PROVENANCE: **PASS** — đủ 25/25 liên kết tới snapshot r04, champion và Test25.
- EXPERIMENT_FAIRNESS: **FAIL** nếu yêu cầu mọi điều kiện ngoài Adaptive giống hệt. Phép so sánh chất lượng theo cặp đạt kiểm tra kỹ thuật. 10/25 cặp khác số worker, và việc chọn instance dựa trên Test25 của baseline giới hạn suy rộng.
- ADAPTIVE_RESULTS_VALID: **YES** cho kết quả quan sát trên 5 instance, 5 seed mỗi instance. Chưa thể coi đây là ước lượng độc lập trên toàn bộ I01–I16.

## Nguồn gốc

Đối tượng kiểm toán là `48d8774332bce6a70189e6c4c4e43ff1e73aec35`. Hai campaign cùng ghi F4 M10, với M10 chỉ xác định xác suất mutation. Tất cả 25 champion lịch sử khác cặp AST của r04 và cả 25 điểm Test J cũng khác. Ví dụ I03 seed 42 có Test J lịch sử 8269.6133, r04 42.60 và Adaptive 37.70.

| Nhánh | Campaign dưới D:/LA/experiments/training | Nguồn Test25 trong Git |
|---|---|---|
| Lịch sử | F4-DepthMatched-D2-4_r01, F4_DMD24 | reports/f4_depthmatched_20261218/multinstance_test25/results.csv, 2629d8d, lọc M10 |
| F4 đối chứng | F4-DepthMatchedCross-MixedMut-D2-4_I1-I16_M10_r04, F4_DMC_MIXW_D24 | I03/I10 từ f4_routing_feature_ablation/evidence.zip, runs/R13, adeb6c0. I02/I08/I09 từ r04_test25_extension.json, 48d8774 |
| Adaptive | f4_adaptive_multi_scenario, hậu tố _adaptive | runs/*/test25.json, d064209 cho 10 lượt đầu và 48d8774 cho 15 lượt sau |

Mã Adaptive gốc ở 2151bda, adapter scenario từ 7b7b94d. Bản chạy mở rộng có điều chỉnh danh sách instance và CLI trong snapshot local. Commit 48d8774 lưu kết quả nhưng thiếu thay đổi CLI và phần ghép nguồn extension khi tái tạo CSV. Bản kiểm toán bổ sung phần đọc nguồn extension trong summarize.py. Điểm đã công bố khớp r04 nên giữ nguyên các cặp. Bộ đếm đã sửa thành 25/25.

Cả ba nhóm ghi repo_revision `507312d5383a5a5156528fc41d26e40cdc0c99fb` và source_commit evaluator `98c9f72d178cda3cca4c9818ab292b716ec1afa0`. repo_revision do cấu hình kế thừa. Không đủ bằng chứng gán toàn bộ mã thực thi local cho một Git commit duy nhất. Snapshot mới xác định mã đã chạy. [Bảng từng cặp](baseline_pairs_audit.csv) ghi định danh, SHA-256 snapshot, runner, toán tử, cây S/R, dữ liệu, vị trí, J và chi phí. Các ledger SQLite, binary và snapshot đầy đủ nằm ở máy local.

## Kiểm tra tính tương đương

| Thành phần | Lịch sử | r04 | Adaptive |
|---|---|---|---|
| Crossover 80% | gp.crossover chuẩn | Depth-matched subtree | Như r04 |
| Mutation 10% | Thay subtree cùng độ sâu | Mixed 30% feature, 20% constant, 50% subtree chuẩn, chuẩn hóa lại khi thiếu lựa chọn | Như r04 |
| Tournament 3 | J0 | J0 | J0 |
| Elite 2, champion | J0 | J0 | Mean J trên nhóm đủ 3 seed |
| Simulator train / test | 0 / 0 | 0 / 0 | 0 và bổ sung 1,2 cho shortlist / 0 |
| Worker | 12 | 12 | I03/I10 dùng 10, còn lại 12 |

Cùng 100 cá thể × G0–G9, Ramped Half-and-Half độ sâu 2–4, tối đa 8. G0 trùng thứ tự 100 cặp cây ở từng seed tương ứng. F4 gồm 13 S, 13 R, fixed_units_v1. Context evaluator trùng sau khi bỏ riêng hash runner điều phối. Đối chiếu cả schema, đơn vị, cách lấy mẫu, overlay GP, contract v3, dispatch 600 giây, 17 file evaluator, file dữ liệu, fleet, factory và route. Native NEW10 đã kiểm tra hash binary trong snapshot và preflight:

- f4batch `0980be7ecf049adcd8f39480b9fba1588320c7ace296575d687a0ce697ed1943`
- fast_forecast `787618e9180dfc0d338a0cf9d5201f56c109c58268e8bb03a1414dcbd4010108`

Train75 lấy 37/50 hoặc 75/100 đơn đầu theo creation_time, giữ thứ tự CSV khi trùng giờ. Test25 lấy phần còn lại. Đã dựng lại hash hai phần, đối chiếu vị trí ban đầu seed 0, canonical AST với hash S/R trong kết quả test và champion từ ledger. Một số bản ghi cũ thiếu trường simulator_seed riêng. Seed 0 được xác định qua cấu hình và hash vị trí. Test25 được kiểm toán từ số liệu đã lưu, không mô phỏng lại.

Mỗi rollout có J = km / số xe + giây trễ × 10000 / 3600. Đã tính lại J cho từng rollout train và 75 kết quả Test25. 7.254 cặp cây trùng trong cùng instance và seed giữa r04 và Adaptive khớp cả J0, độ trễ và vị trí. Đã dựng lại shortlist từng generation, gồm Top10 duy nhất theo J0, mở rộng đồng điểm tối đa 15 theo hash S/R. Đối chiếu đủ scenario, ba hash xuất phát khác nhau, elite ở đầu thế hệ kế và champion toàn lịch sử. Các cờ audit train ghi không dùng validation hoặc Test25. Không có log độc lập để chứng minh mọi lần truy cập tệp.

Khác biệt ngoài lựa chọn và đánh giá gồm worker, log, cache theo scenario và giới hạn lưu trữ 20 lên 100 MiB. Protocol kế thừa có mô tả cố định 12 worker và một số nhãn J0. Số worker trong bảng lấy từ performance_summary và preflight. Dùng J0 để so Train cùng scenario, Mean J dùng cho champion Adaptive. Không phát hiện thay đổi feature, toán tử GP giữa r04 và Adaptive hoặc công thức J.

## Kết quả Test25 và chi phí

Std mẫu, Worst = max J, thắng khi Test J nhỏ hơn trên cùng instance và GP seed. Mỗi lượt có trọng số bằng nhau. Đơn trễ cộng qua các seed. Thời gian cộng wall_seconds train, chưa bao gồm Test25. [CSV tổng hợp](baseline_summary.csv) có thêm lịch sử, km, giây trễ và tỷ lệ chi phí.

| Instance | Phương pháp | Mean | Median | Std | Worst | Zero-delay | Đơn trễ | Thắng | Giây train | Rollout |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| I02 | r04 | 415.63 | 28.20 | 864.69 | 1962.43 | 4/5 | 1 | 3/5 | 284.82 | 3752 |
| I02 | adaptive | 27.38 | 27.08 | 1.99 | 30.80 | 5/5 | 0 | 2/5 | 363.45 | 4426 |
| I03 | r04 | 11861.82 | 6735.40 | 18567.52 | 44405.10 | 2/5 | 6 | 0/5 | 293.11 | 3879 |
| I03 | adaptive | 40.27 | 37.70 | 5.09 | 47.22 | 5/5 | 0 | 5/5 | 373.21 | 4701 |
| I08 | r04 | 3570.08 | 2965.24 | 4028.12 | 9653.90 | 2/5 | 4 | 1/5 | 312.12 | 3876 |
| I08 | adaptive | 2200.13 | 562.42 | 3130.19 | 7331.60 | 2/5 | 4 | 4/5 | 411.42 | 4676 |
| I09 | r04 | 1472.89 | 159.58 | 1924.59 | 4024.44 | 2/5 | 3 | 2/5 | 396.87 | 3672 |
| I09 | adaptive | 1238.77 | 71.36 | 1958.39 | 4573.52 | 3/5 | 2 | 3/5 | 515.64 | 4444 |
| I10 | r04 | 10359.57 | 8636.43 | 11525.37 | 27823.50 | 1/5 | 9 | 3/5 | 541.84 | 3820 |
| I10 | adaptive | 9929.52 | 9349.09 | 7625.03 | 20176.82 | 1/5 | 9 | 2/5 | 707.15 | 4356 |
| All | r04 | 5536.00 | 489.89 | 10292.46 | 44405.10 | 11/25 | 23 | 9/25 | 1828.76 | 18999 |
| All | adaptive | 2687.21 | 49.46 | 5129.30 | 20176.82 | 16/25 | 15 | 16/25 | 2370.87 | 22603 |

Adaptive thắng 64%, r04 thắng 36%, không hòa. Tổng thời gian 39 phút 31 giây so với 30 phút 29 giây, tỷ lệ 1,296×. Số rollout tăng 18,97%. Riêng 15 cặp cùng 12 worker có tỷ lệ thời gian 1290,51 / 993,81 = 1,299×. Đạt ngưỡng 1,5× ở 24/25 lượt. I09 seed 45 mất 102,32 giây so với 66,69 giây, tức 1,534×. Tổng thời gian 53,4 phút và nhận định mọi lượt dưới ngưỡng trước đây đều sai.

I03 chi phối mức giảm Mean. I10 có median cao hơn và chỉ thắng 2/5. I02 cũng thắng 2/5 dù giảm Mean nhờ tránh một lượt trễ lớn. Việc chọn I02/I08/I09 sau khi xem Test25 của r04 tạo thiên lệch chọn mẫu. Các số này dùng cho phân tích hậu nghiệm.

## Khả năng mở rộng

Chưa sẵn sàng chạy trọn 11 instance. I01, I04, I05, I06, I07 có đủ 5 complete.json r04 mỗi instance. I11–I16 thiếu cả 30 lượt đối chứng r04 hoàn tất ở máy này. CLI tại 48d8774 chỉ nhận I03/I10. Cần mở rộng danh sách instance, xác minh snapshot từng lượt và cố định cùng số worker để so chi phí. Chốt trước tập còn lại và quy tắc phân tích để tránh tiếp tục chọn instance theo Test25.

Chạy lại từ gốc repo bằng Python 3.13 với dữ liệu local tại D:/LA và lệnh `python -B research/results/f4_adaptive_multi_scenario/audit_baselines.py`. Script đọc ledger ở chế độ chỉ đọc và xuất hai CSV kiểm toán.
