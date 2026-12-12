# GP đối chứng Random Search — Instance 9

Ngày 2026-11-30 (Asia/Bangkok). **Trạng thái: PREPARED / INCONCLUSIVE.** Đã triển khai sampler độc lập với fitness và tạo112 model AST/hash gồm100 G0 chung +12 cây pilot cấu trúc. Chưa chạy evaluator pilot, rollout hoặc GP mới. Source/run lịch sử không bị sửa. Không có kết quả để kết luận GP thắng Random Search.

## Cấu hình cố định trước cây bổ sung

Đã đọc `D:/LA/ablation_instance9_matrix/ABLATION_REPORT.md` và ABLATION_RESULTS.csv: tất cả A1–C2 chưa chạy, không có ablation winner. Chọn **C2 Train75,depth8,max_nodes=None** vì phù hợp native NEW/r05 đã audit và không gian tìm kiếm sâu; không chọn theo Test score. RANDOM_SEARCH_CONFIG.json được ghi trước khi lấy mẫu12 cây, SHA-256 `df42ebdc0b5d646015fc653b1cc8f553479d0171a8792a40a5ed67acf7a131c7`. Không đổi cấu hình sau Test.

GP seed42, pop100,G0–G9; r05 metadata dùng elitism1,tournament3,crossover0.8,mutation0.3. Train75 là Train55+20 đơn lịch sử; **không có Validation** cho cả hai phương pháp trong thiết kế chính, không đánh giá20 đơn đã train như held-out Validation. Cùng Test25/xe,simulator seed0,time slot600,terminal/primitive và numeric policy, feasibility,J của source candidate NEW đã ghim. Nếu cần Validation study, phải định nghĩa split khác và đăng ký lại cả GP/RS trước thực hiện; không thêm riêng Validation cho RS.

Primary selection của cả hai: valid unique hash xếp Decimal Train J,node count,canonical AST; không dùng Test hoặc runtime để chọn. GP100 là100 member G0; GP1000 là1000 member G0–G9. RS100 cùng ordered100 AST G0; RS1000 prefix100 đó +900 request độc lập với fitness, không parent selection/crossover/mutation. RS100 vàGP100 do cùng cây/dataset/evaluator/selection phải cùng winner khi provenance đầy đủ, không phải hai mẫu độc lập.

## Phân bố Random Search

Cho mỗi request101–1000, dùng riêng `random.Random(42)` mới, không dùng GP breeding RNG hoặc fitness. Lấy target depth đều trên0..8 và Full/Grow xác suất1/2. Full đạt đúng depth mục tiêu; Grow có xác suất dừng0.35 tại mỗi node không phải depth0. Lá feature xác suất0.8, chọn đều5 feature; còn lại constant round(uniform(-2,2),3); primitive chọn đều +,-,*,/. AST canonical/hash cùng quy ước GP. Sinh cả cây nhỏ/terminal và cây depth8, không chỉ depth2–4. Không giới hạn node riêng, cây nhị phân depth8 vẫn tối đa511 node.

Đây là **mixture đã quy định trước**, không phải phân bố đều trên tất cả AST hoặc depth thực tế/nodes. Full component bao phủ cây lớn; Grow bao phủ cây bất quy tắc và nhỏ. GP thích nghi theo fitness, nên không thể có duy nhất phân bố RS tương đương complexity trajectory GP. Nếu cần sensitivity về phân bố phải đăng ký thí nghiệm riêng, không thay sampler sau thấy RS yếu. Random draws không phụ thuộc fitness; cùng integer seed không hàm ý các chiến dịch GP/RS là independent statistical replicates.

12 cây pilot chỉ kiểm shape/hash/serialization, không chứng minh evaluator hoạt động. SAMPLER_PILOT_12.json ghi coverage mục tiêu và max nodes. Prefix đã ghi sẽ được kiểm giống khi sinh900; duplicate request vẫn được giữ và tính cache hits thay vì rejection để ép đủ1000 cây khác nhau.

## Điều kiện chặn và reuse

Snapshot10:12:31 +07: không thấy trainer/Python phù hợp trong Windows, WSL không có distro chạy; RAM trống3026764KiB (~2.89GiB), D trống87118761984B (~81.14GiB). Trạng thái tiến trình16 worker người dùng nêu vẫn chưa được xác minh; tiếp tục bảo vệ r05. E0 vẫn INCONCLUSIVE, whole-training reuse C2/r05 chưa được chấp nhận. Không có rollout mới trong nhiệm vụ này.

Nguồn candidate đã xác định theo SHA từng file, nhưng chưa có protocol/runtime/execution-policy freeze cho campaign, chưa proof differential/resume đủ. Không gán dữ liệu lịch sử thành kết quả GP100/GP1000 chính thức. Full reuse cần khớp orderedG0,postG0 RNG/hyperparameters,source/runtime,dataset/xe/network,J/feasibility,stop/invalid/retry/cache semantics,selection. Cùng vài J không đủ. Bộ sampler hiện không cung cấp evaluation driver; không dùng trainer GP để giả thành Random Search.

## Ngân sách và số liệu cần ghi

Primary comparison100 vs100 và1000 vs1000 **evaluation requests**. Prefix100 chung được đánh giá/reuse một lần theo fingerprint, nhưng tính100 request trong mỗi method; báo cả cost inherited prefix và marginal cost sauG0. Không tính G0 cached là thời gian tìm kiếm0 trong so sánh speed. RS1000 unique có thể ít1000; GP1000 unique lịch sử775 không chứng minh GP hiệu quả tính toán hơn vì duplicate/cache và cây lớn khiến rollout/runtime khác nhau.

RANDOM_SEARCH_RESULTS.csv là bảng1000 request chờ; SAMPLER_REQUESTS_12.csv chứa metadata112 cây đã chuẩn bị. Fitness/Validation/Test/runtime/cache trống là chưa đo, không phải0. GP_VS_RANDOM_SEARCH.csv ghi trạng thái cả4 method; không điền historical score thành measured result. EVALUATION_EVENTS.csv sẽ lưu mỗi request với seed/hash/full fingerprint/receipt,invalid hoặc score,elapsed wall và rollout/cache. Model AST lưu từng file `trees/request_NNNN.json`.

Sau khi có measured events, vẽ best-so-far J theo request và wall time bằng plot_results.py. Không vẽ đường từ dữ liệu giả hoặc cộng duration16 worker thành elapsed search. Cần log unique hashes,rollout thật,cache hits,RAM/disk,worker count,invalid/timeouts,selected complexity và final audit. Pilot1 worker chỉ tăng sau đo tải; chạy một chiến dịch mỗi lần. So cùng actual rollouts hoặc wall budget là phép đối chứng phụ đăng ký riêng.

## Cách kết luận

1. **Tối ưu Train tốt hơn:** GP1000 Best Train < RS1000 trên cùng fingerprint/request budget, báo complexity/unique/invalid/cost; chỉ là bằng chứng trên case/seed đó.
2. **Tìm tốt nhanh hơn:** dùng hitting time tới threshold đăng ký trước hoặc đường best-so-far theo wall time thật với cùng resource/cache policy; số request ít hơn không tự chứng minh runtime tốt hơn. Không chọn threshold sau xem winner.
3. **Tổng quát hóa tốt hơn:** chọn cây bằng Train trước Test, rồi paired held-out results nhiều seed/instance; Train tốt hơn chưa đủ. Test25 đã xem nhiều lần chỉ exploratory, không phải đánh giá tổng quát hóa cuối cùng. Không có Validation độc lập trong C2 hiện tại.

Hiện cả ba kết luận đều **chưa đủ evidence**. Chưa chạy seed fitness nào của RS, nên chưa thể báo ổn định qua seed. Khi mở rộng nhiều seed, dùng cùng seed list và cùngG0 trong mỗi cặpGP/RS, đủ100/1000 request mỗi seed và không lựa chọn seed dựa Test. Không sửa feature,primitive hoặc GP operators để làm kết quả có lợi.
