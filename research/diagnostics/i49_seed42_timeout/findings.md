# Vì sao I49 seed 42 vượt thời gian ở G0?

**Nút thắt đo được là lời gọi native Graph.batch.** Khi nhánh tính nhanh theo đoạn tuyến mất hiệu lực, chi phí xử lý một nhóm có thể tăng hàng trăm lần dù số phương án khả thi và độ dài tuyến gần như đứng yên. Khối lượng phương án và chi phí cho từng phương án cùng quyết định thời gian.

Trong 17 lượt C, trung vị phần thời gian quan sát trong Graph.batch là **94,37%**, khớp với 465/493 mẫu stack ở khung gọi batch. B là 89,89% và A là 21,22%. Có 72 lần chuyển theo tiêu chí so sánh cục bộ ở 11 cá thể C, trung vị tỷ số thời gian batch sau/trước là 29,61. Các lần chuyển của cùng một cây có liên hệ với nhau, không coi là 72 thí nghiệm độc lập.

## Kiểm tra với một worker

Tách riêng hai lượt 90 giây, lấy stack mỗi giây. Vị trí 66 kết thúc sau 33,47 giây, audit PASS, J và SHA-256 chữ ký quyết định trùng kết quả gốc. Cả 2.283 nhóm khớp bộ đếm chính với lần đo song song. Batch giảm từ 12,06 xuống 6,99 giây. CPU chia sẻ có thể khuếch đại chi phí. Không dùng tỷ lệ này để ngoại suy toàn bộ seed.

Với vị trí 12, chương trình đo lại điều kiện cổng từ chính dữ liệu đầu vào batch, không can thiệp kết quả chọn.

| Group | Điểm dừng tối đa | Dư so với số cổng | Khả thi | Dùng segments | Batch, ms |
|---|---:|---:|---:|---:|---:|
| 667 | 394 | 0 | 10.482 | 10.387 | 5,41 |
| 668 | 394 | 1 | 9.982 | 0 | 579,02 |
| 669 | 394 | 0 | 9.986 | 9.884 | 4,91 |

Ở nhóm 668, một nhà máy vượt điều kiện đủ để chứng minh độc lập. Theo f4batch.cpp và segments.inc, điều này buộc tắt nhánh nhanh cho toàn đội. Khi điều kiện trở lại ở nhóm 669, số khả thi chỉ tăng 4 nhưng batch nhanh hơn khoảng 118 lần. Hiệu ứng vẫn hiện diện khi chỉ có một worker. Đây là kiểm tra trực tiếp điều kiện rẽ nhánh ở vị trí 12. Không quy mọi lần rơi về 0 ở các vị trí khác cho cùng một điều kiện. Ngay cả 66 cũng có thể chạy nhanh với 0 lượt accelerated khi tuyến ngắn và số phương án ít.

Trong đợt chính, trung vị CPU process / wall của C là 0,987. Working set lớn nhất quan sát trong mẫu Windows đợt chính khoảng 127 MiB mỗi tiến trình. Cùng với stack và thời gian đo tại ranh giới pybind, dữ liệu ủng hộ chi phí tính toán là chủ yếu. CPU time không đo mức giảm xung nhịp hay tranh chấp cache phần cứng. Số byte I/O tiến trình không phản ánh riêng thời gian chờ ổ đĩa.

## Kết quả gốc

| Nhóm | Số cá thể | Runtime trung vị, giây | IQR, giây | S nút / sâu | R nút / sâu | Candidate khả thi | J trung vị |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 60 | 116,04 | 99,25–177,60 | 7 / 2 | 7 / 2 | 5.639.547 | 37.310.865.049 |
| B | 23 | 1.759,86 | 1.373,92–2.145,01 | 11 / 3 | 15 / 3 | 6.153.671 | 670.510.162 |
| C | 17 | NA | NA | 7 / 2 | 15 / 3 | NA | NA |

Mỗi ô số liệu mô tả dùng trung vị theo cột. A và B đều có 228.300 lần chấm R mỗi lượt hoàn tất. 83 điểm đạt audit. Nhóm B có J trung vị thấp hơn nhiều dù chậm hơn. Trên toàn bộ 83 kết quả, Spearman giữa runtime và J là −0,076. Chưa có cơ sở suy ra chất lượng của C.

220 bản ghi gồm 83 PASS, 136 TimeoutError và một BrokenProcessPool ở vị trí 69 lần đầu. Có 119 timeout dưới ngân sách 600 giây và 17 dưới ngân sách 3.600 giây. Mỗi cá thể C được ghi một lần kiểm duyệt phải tại 3.600 trong phân tích cấp cá thể. Trung vị của 83 runtime hoàn thành là 165,04 giây. Trung vị product-limit của cả 100 là 199,19 giây. Phân vị 90 và kỳ vọng không giới hạn chưa xác định từ các quan sát này. Không thay thế thời gian hoàn thành bằng ngưỡng dừng.

Ở 17 lỗi cuối, hiệu giữa thời gian từ submit đến thu lỗi và thời gian đo tại worker có trung vị 2.896,22 giây, tối đa 6.397,46 giây. Phần dư gồm hàng đợi, giao tiếp và trễ thu kết quả. Thiếu timestamp submit đồng bộ để tách riêng queue. 120 lần thất bại giai đoạn đầu thiếu đồng hồ worker. Thời gian FAIL cũ chỉ phản ánh submit đến thu lỗi. Trường decision_signature đầy đủ đã bị runner bỏ trước khi lưu. SHA-256 còn cho cả 83 lượt hoàn tất.

## So sánh ở cùng tiến độ

Mốc 18.000 giây mô phỏng là một kỳ kết thúc có mặt ở cả 27 replay, 509 nhóm mỗi cá thể. Các con số là trung vị của từng đại lượng, gồm tỷ lệ tính riêng trên từng replay.

| Nhóm | n | Wall, giây | Feasible | Tuyến dài nhất | Xe còn tuyến | Độ lệch chuẩn số đơn/xe | Tỷ lệ accelerated | µs batch/feasible |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 5 | 7,27 | 554.052 | 939 | 1 | 49,45 | 90,9% | 0,98 |
| B | 5 | 20,19 | 401.623 | 47 | 57 | 7,14 | 0% | 32,55 |
| C | 17 | 25,27 | 1.418.603 | 330 | 7 | 24,35 | 9,1% | 22,99 |

Ở mốc 50 giây thực, lấy mẫu gần nhất về trước. A đã xử lý trung vị 1.784 nhóm, B 666 và C 615. Wall thực của mẫu lần lượt là 49,06, 47,35 và 46,26 giây. Các callback chậm làm trễ tick. Xem [mẫu riêng](profiling/matched.csv) để kiểm tra tuổi mẫu. Những so sánh này giới hạn ở 5 A và 5 B được chọn theo hạng runtime và toàn bộ C.

## Điểm chuyển trong cùng cá thể

| Vị trí | Nhóm liên tiếp | Max stop | Feasible trước → sau | Accelerated trước → sau | Giây batch trước → sau |
|---|---|---:|---:|---:|---:|
| 41 | 1356 → 1357 | 1.486 | 82.386 → 82.389 | 82.291 → 0 | 0,0787 → 52,338 |
| 12 | 720 → 721 | 394 | 10.706 → 10.995 | 10.612 → 0 | 0,0101 → 1,180 |
| 42 | 1467 → 1468 → 1469 | 715 | 29.067 → 24.495 → 29.069 | 28.969 → 0 → 28.970 | 0,0536 → 12,858 → 0,0564 |

Ở 41, các nhóm 1.358–1.360 tiếp tục mất 51,86–53,01 giây mỗi nhóm. Ở 42, tốc độ phục hồi ngay khi nhánh nhanh hoạt động trở lại. Đây là quan sát trên các nhóm liên tiếp khác nhau. Chưa có đối chứng chạy hai nhánh trên đúng cùng trạng thái. [Danh sách chuyển nhánh](profiling/adjacent_switches.csv) dùng tiêu chí định trước trong README, ví dụ 42 ở trên nằm ngoài bộ lọc chênh lệch 10%.

## Kiểm tra giả thuyết

| Giả thuyết | Kết luận theo dữ liệu |
|---|---|
| Nhiều phương án chèn | Có đóng góp. Số feasible của C cao ở cùng tiến độ. Riêng số đếm chỉ tương quan Spearman 0,264 với runtime trong 83 lượt hoàn tất. Vị trí 59 hạch toán 7,78 tỷ cặp logic, phần batch chỉ 12,16 giây nhờ loại cả đoạn và accelerated. |
| Dồn đơn và tuyến dài | Có thể khuếch đại không gian tìm kiếm. A có cả trường hợp cực lệch tải nhưng chạy nhanh. Phải xét đồng thời tỷ lệ khả thi, số đơn liên quan, khả năng dùng segments và tranh chấp cổng. |
| Deferred lặp | Không ghi nhận ở nhóm đã xử lý trong các prefix. Các nhóm chưa chạy tới vẫn chưa biết. |
| Forecast và schedule | Mã nguồn xác nhận nhánh tổng quát có thể dựng lại tuyến, mô phỏng lại lịch, duyệt khoảng cách và đơn. Dữ liệu ủng hộ chi phí cao khi mất segments. Chưa tách được phần thời gian riêng dành cho heap, forecast, tính feature và S bên trong C++. |
| Cây R | Spearman số nút R với runtime là 0,307, độ sâu R là 0,337 trên 83 lượt. Vị trí 38 chỉ có một lá new_pickup_load_fraction vẫn timeout. R.new_order_slack_seconds có ở 9/17 C, 9/23 B và 8/60 A. So sánh thăm dò nhiều feature, chưa xác lập nhân quả. |
| Cấu trúc chung | Trong 136 cặp C–C, 1 cặp S trùng AST, không có R trùng AST, 6 cặp S có cùng shape và 0 cặp R cùng shape. Có 54 chữ ký hành vi khác nhau trong A và 23 trong B. |
| Mô phỏng đứng | Quan sát được tiến độ qua số nhóm tăng ngay trong kỳ có simulation time cố định. Khoảng dừng dài trong một lần batch có thể khiến ETA đứng. Không thấy bằng chứng vòng lặp vô hạn trong prefix đo được. |
| Native | Hai binary khớp manifest. Đo trực tiếp được Graph.batch, cả những nhóm accelerated=0. Giá trị 0 biểu thị không dùng segments. |
| CPU, RAM, I/O | Dữ liệu worker và kiểm tra đơn luồng trình bày dưới đây. Chưa tách ảnh hưởng turbo, nhiệt, phân bổ P/E core hoặc độ trễ thiết bị. |
| Lỗi logic | 83 kết quả gốc qua audit và kiểm tra J. Chưa có bằng chứng sai logic trong đoạn đã quan sát. 17 lượt thiếu audit cuối nên không thể kết luận toàn bộ. |

## Giới hạn thu thập

Chạy 27 lượt chính, tối đa 12 worker, một lần mỗi vị trí. 4 lượt A (66, 65, 59, 24) đi qua mô phỏng, audit và verify rồi lỗi KeyError khi truy xuất partition_orders_sha256 để tạo bản ghi. Bản adapter đầu đã kiểm tra SHA nhưng thiếu khóa trong giá trị trả về. Các lượt này chỉ dùng telemetry, không gán PASS hay J mới. Process 66 còn trả mã thoát bất thường 3221225477 sau khi đã ghi lỗi, chưa cô lập được nguyên nhân mã thoát. Bản sửa bổ sung khóa cho các lượt kế tiếp. 23 lượt còn lại chạm ngân sách 300 giây. Đợt đo riêng hai vị trí dưới đây là thí nghiệm kiểm soát số worker.

Các epoch Hold đặc biệt nhiều ở A, chẳng hạn 23.935 kỳ ở 59. Quét xe, đơn và ghi log từng kỳ làm tăng đáng kể thời gian đo. Dùng ledger để so runtime toàn lượt. Chỉ dùng replay để phân tích đường chạy và chi phí từng phần. Tỷ lệ batch tính tới mẫu cuối, có thể bỏ sót lệnh native dở dang lúc ngắt. Thời gian R, kiểm tra và snapshot có thể chồng lấn với các đồng hồ bao ngoài. Không suy ra phần trăm độc lập bằng phép cộng.
