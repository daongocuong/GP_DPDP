# Báo cáo FAST2-A

## Nguồn thực thi

GitHub main được xác minh ở commit d636f64357e4adc95841182bdb11e4e2f60c6ccb. Evaluator Windows khởi tạo next_adapter.install("new10"), speed.install() và hợp đồng experimental-fixed-tail-v1. Simulator được ghim ở commit 98c9f72d178cda3cca4c9818ab292b716ec1afa0.

Mỗi worker kiểm tra manifest, ABI, hash file và đường dẫn native module đã nạp. f4batch.cp313-win_amd64.pyd có SHA-256 0980be7ecf049adcd8f39480b9fba1588320c7ace296575d687a0ce697ed1943. fast_forecast.cp313-win_amd64.pyd có SHA-256 787618e9180dfc0d338a0cf9d5201f56c109c58268e8bb03a1414dcbd4010108. Hai lượt benchmark chính dùng cùng binary và source evaluator trên main.

Lượt tái hiện gói NEW10 đời cũ dùng native forecast SHA-256 cfe5e0b90b219b35bac185b361bd110c4ae44a4f4194160fbe8403e4ec2db3ff và S evaluator Python. I57/G1_P87 ghi 258,121 giây mô phỏng, 4 kỳ, 133 nhóm và 263.821 ứng viên. Worker vẫn ở trong một quyết định sau 600 giây và được dừng ở tuổi 702,574 giây. Lô đời cũ hoàn tất 2/16 ca, còn 14 ca quá hạn hoặc bị ngắt.

## Thay đổi được thử

FAST2-A cache bảng địa điểm và tuyến bất biến trong từng worker. Graph native được tái sử dụng cho rollout kế tiếp, với khóa theo bảng tĩnh, thứ tự địa điểm, số dock và thời gian phục vụ. Mỗi rollout dựng model, order, fleet, tài nguyên SimPy, lịch, route, snapshot và trạng thái audit riêng. Không chia sẻ trạng thái simulator mutable. Bộ đếm cộng dồn trong Graph được đổi thành delta riêng từng rollout.

Mỗi worker chạy hai rollout với cặp cây đã lưu. Fitness cache ban đầu rỗng. Không chạy GP training hay toán tử GP.

## Profiling

Profile chi tiết dùng 24 kỳ đầu của G1_P87 và G0_P3 trên I17, I41, I49 và I57. Đồng hồ C++ riêng đo feasibility, FCFS, feature và S. cProfile đo đường Python. Một số thời gian inclusive chồng nhau. Profiling thêm overhead ghi trace.

Trên prefix I57/G1_P87, evaluator xét 54.348.272 tổ hợp vị trí. Có 17.726.457 bị loại vì sức chứa, 32.251.989 bị loại vì LIFO và 4.369.826 ứng viên đi tới S. Trong số khả thi, 4.323.446 dùng forecast theo đoạn, tức 98,94%. Còn 46.380 dùng forecast FCFS incremental. Lý do fallback ghi nhận trong prefix là tuyến ngắn. Tám prefix có tỷ lệ theo đoạn 68,02–98,99%.

| Pha I57/G1_P87 | Giây |
| --- | ---: |
| Feasibility tại pickup | 0,010 |
| Feasibility tại delivery | 3,403 |
| Cập nhật prefix theo đoạn, nằm trong delivery feasibility | 0,561 |
| Dựng route thử fallback | 0,005 |
| FCFS đầy đủ cho lịch gốc | 0,025 |
| Thử FCFS incremental | 0,015 |
| Forecast theo đoạn và trích feature | 2,897 |
| Feature fallback | 0,180 |
| Native S | 6,610 |
| Toàn bộ C++ batch | 17,980 |
| Chuyển Python/native ngoài batch | 0,201 |
| Python encode đối số batch, inclusive | 3,512 |
| Python R ranker, 45.700 lượt | 5,393 |
| Python trace, 24 kỳ | 0,128 |

cProfile ghi 458 lần compact metric với inclusive 1,774 giây, 458 lần forecast với inclusive 1,102 giây và 45.700 lần ghi terminal value với inclusive 2,733 giây. Nạp CSV route và tạo Graph trong worker thứ hai I57 mất 0,126 và 0,018 giây. FAST2-A chỉ parse bảng một lần và tạo một Graph cho hai rollout.

Audit độc lập trên lượt hoàn tất có median 5,157 giây với NEW10 và 5,104 giây với FAST2-A. SQLite trên DB mới đo miss lookup 0,016–0,049 ms, insert/serialize 0,334–0,475 ms, commit 0,534–0,617 ms và read/decode 0,182–0,252 ms. SQLite không nằm trong thời gian rollout trực tiếp.

## Benchmark và parity

Benchmark sạch dùng 16 worker, giới hạn 600 giây và cùng 16 cặp cây I17, I41, I49, I57. NEW10 hoàn tất 15/16 ca. FAST2-A hoàn tất 15/16 ca. I57/G1_P87 hết hạn ở cả hai, tại 600,607 giây và 600,358 giây. Hai ca timeout không có fitness hoàn chỉnh.

Trên 15 cặp hoàn tất, median tỷ lệ thời gian rollout NEW10/FAST2-A là **1,047×**, tương ứng giảm khoảng 4,5% theo median tỷ lệ từng cặp. Median theo instance là I17 **1,103×**, I41 **1,034×**, I49 **1,043×**, I57 **1,050×** trên ba cặp hoàn tất. Tất cả lượt hoàn tất có independent audit PASS.

Máy benchmark có 16 CPU logic, 12 lõi vật lý và 16 GB RAM. Median system CPU theo mẫu 1 giây là 42,45% với NEW10 và 33,85% với FAST2-A. Median CPU/wall của một rollout là 98,7% và 99,0%. Tính tổng CPU worker trên toàn cửa sổ 600 giây, pool dùng khoảng 34,4% và 33,3% dung lượng 16 worker; phần lớn mức rỗi đến sau khi các ca nhanh đã xong, trong lúc I57/G1_P87 còn chờ hết timeout. Median dispatch wait lần lượt 0,162 và 0,171 giây. Lượt NEW10 cũ quá hạn làm bẩn benchmark ban đầu. Speedup trên lấy từ lượt NEW10 sạch và lô FAST2-A cùng 16 cặp, không lấy median từ lượt cũ.

Lô tái sử dụng trong cùng worker đạt audit PASS 32/32. Median speedup ở rollout thứ hai là 1,013×. Trên I41/I49/I57 với G0_P7, hash raw arguments khác lần lượt ở 871, 1.755 và 2.573 batch do order ID cục bộ thay đổi. Sau khi chuẩn hóa ID theo giá trị order, canonical input trace và native result trace khớp tuyệt đối ở mọi batch; rank trace, candidate sets, số ứng viên, số lần S/R, feature/ranking, tie-breaking, decision signature, distance, tardiness, J và independent audit cũng khớp. Mười hai ca PASS còn lại trong trace benchmark có batch và rank trace bằng nhau. Vì vậy cả 15 ca hoàn tất đều đạt parity semantic. I57/G1_P87 timeout ở cả hai lượt gần 600 giây, nên kết quả cuối của ca này vẫn UNVERIFIED. Bằng chứng chi tiết nằm trong [semantic batch parity](semantic_batch_parity.json) và [parity tổng hợp](parity.json).

## Nút thắt còn lại và FAST2-B

Nút thắt I57/G1_P87 còn lại là khối lượng ứng viên. Prefix đã chấm hơn 4,3 triệu ứng viên S trong 24 kỳ và tốn 6,610 giây native S, 3,403 giây delivery feasibility và 5,393 giây Python R. Cache Graph giảm parse static data và tạo Graph lặp lại, nhưng tiết kiệm ít khi worker chỉ có hai rollout. FAST2-B nên đo giảm cấp phát và tái sử dụng buffer trong Graph, đồng thời cache schema, postfix và layout encode theo cặp cây. Giữ nguyên thứ tự ứng viên, phép toán binary64, protected division, clamp và tie-breaking. Xác minh batch trace rồi replay đủ 16 cặp với audit độc lập.
