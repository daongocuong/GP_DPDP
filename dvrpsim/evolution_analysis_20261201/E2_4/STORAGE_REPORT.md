# Lưu trữ và chi phí E2.4

Đã chạy 57 request mới, gồm hai repeat. 55 fingerprint cây duy nhất. Ngân sách tối đa 100, dùng 57/100. E1 reuse bằng 0. Một supervisor theo từng rollout, chạy tuần tự.

- Tổng thời gian receipt 688,8 giây, gồm chạy simulator, kiểm score và audit. Peak bộ nhớ Windows Job lớn nhất 112,2 MiB.
- Evidence có 798 tệp, 507,8 MiB logical. Decision trace chiếm 114,3 MiB.
- Decision trace lớn nhất V043, 5,0 MiB.
- AST lưu một file mỗi tree hash. Hai repeat dùng cùng model hash và có receipt/trace độc lập.
- Giữ full decision trace của mọi request, cả cây trọng tâm và cây có biến động Validation lớn. Manifest, score gốc, score độc lập, feasibility audit và supervision được giữ tại evidence theo request ID.
- Compact chế độ production dùng source khác snapshot ghim. E2.4 dùng full retention và dữ liệu chỉ được ghi vào thư mục nghiên cứu.

[Receipts](EVALUATION_RECEIPTS.jsonl) · [Plan](EVALUATION_PLAN.csv) · [Protocol](VALIDATION_PROTOCOL.md).
