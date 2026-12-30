# Báo cáo tiến độ E2-A validation và full-rollout benchmark

**Mốc cập nhật:** 2026-12-30 08:19:26, Asia/Bangkok  
**Repository/worktree:** `D:\LA\opt49`  
**Branch:** `optimization/i49-native-e1-e2`  
**HEAD tại mốc báo cáo:** `c4ebd4a0d958878ec154b6f24865703959f8391e`

## Tóm tắt trạng thái

- Full-rollout matrix gồm 35 cây cố định trên I17/I41/I49/I57. E0 và tranche E2-A chạy chồng lấn, cap tối đa 12 worker compute; sau khi E0 terminal, E2-A tiếp tục với cap 12.
- **E0: 30/35 PASS; 5 đang chạy; 0 queued; 0 incomplete.** Năm ca dang dở đã được khởi động lại lúc 00:18 ngày 2026-12-30.
- Các ca E0 đang chạy: `I49_p38`, `I49_p41`, `I57_p38`, `I57_p41`, `I57_p42`.
- **E2-A full rollout: 4/35 PASS** gồm pilot `I17_p00` và ba rollout mới (`I49_p12`, `I49_p42`, `I57_p41`). Priority tranche: 3 PASS, 8 task còn dang dở (4 active + 4 held); 23 ca chưa khởi chạy.
- **Worker cap thực tế tối đa: 12**, kế hoạch 5 E0 + 7 E2-A. Hiện có 5 E0 + 4 E2-A đang compute, tổng 9; bốn E2-A thấp hơn trong thứ tự ưu tiên vẫn được giữ tạm ở trạng thái suspend.
- Cooldown đầu tiên hoàn tất lúc 00:32:43; đã ghi **15 cooldown break**, mỗi break 3 phút theo lịch 30 phút.
- Driver nền ẩn PID 15396 đang chạy độc lập với command session của Codex. Supervisor cũ PID 18788 đã được thay thế và kết thúc.
- Cooldown: nghỉ ngay 3 phút sau khi hạ worker count, sau đó **3 phút mỗi 30 phút**. Lần đầu ghi trong `cooldown_events.jsonl`.
- Lượt trước từng suspend 37 process và xác nhận CPU/progress đứng yên, nhưng đến lần kiểm tra ngày 2026-12-30 cả 37 PID đã không còn. Vì vậy không thể resume bộ nhớ cũ; các ca dang dở phải chạy lại. Kết quả PASS đã ghi JSON vẫn được giữ.
- Trước khi phiên trước kết thúc, sample lúc 18:14:35 ghi nhận working set khoảng 1,138 MB trên 16 PID rollout (chưa gồm toàn bộ wrapper/scheduler); CPU time mỗi PID E0 khoảng 239 phút và mỗi PID E2-A khoảng 0.7 phút. Đây là sample của lượt đã dừng, không phải số đo lượt mới.
- Hai mươi bảy kết quả E0 PASS từ lượt chạy trước được giữ lại. Tám ca còn dang dở khi phiên trước mất đã phải chạy lại từ đầu vì harness không lưu checkpoint giữa một rollout; sau đó ba ca đã PASS, còn năm ca đang chạy.
- Không có timeout cho rollout trong benchmark này. Mỗi JSON PASS đã có audit `PASS`.

## Cập nhật chạy E0 và E2-A song song

- Ở lượt song song đầu tiên, E0 có 5 rollout và E2-A có 11 rollout. Người dùng yêu cầu tạm ngưng; các process được suspend và lưu PID. Đến ngày 2026-12-30 các PID đã biến mất, nên E0/E2-A dang dở được chạy lại từ đầu; 30 E0 PASS và pilot E2-A `I17_p00` vẫn còn trong JSON.
- Lượt song song tiếp theo bắt đầu lúc 00:18 ngày 2026-12-30: E0 chạy cap 5, E2-A priority scheduler theo dõi 11 task. Lúc 00:26, quota được chỉnh còn tối đa 12 worker compute bằng cách suspend `I57_p12`, `I49_p86`, `I57_p86`, `I49_p17`; giữ 5 E0 và 7 E2-A còn lại.
- Supervisor cũ được thay bằng driver ẩn PID 15396. Driver mới chạy cooldown 3 phút mỗi 30 phút; sau khi E0 terminal, driver resume 4 ca được giữ rồi mở full E2-A matrix với cap 12.
- RUNNING markers trước đó được lưu dưới `interrupted_attempts/20261230_001820/`.
- E2-A được ưu tiên theo thứ tự: I49/I57 P38, P41, P42; sau đó xen kẽ các vị trí còn lại của I49/I57; tiếp đến I41 rồi I17.
- Bảy ca E2-A được để chạy: `I49_p38`, `I49_p41`, `I49_p42`, `I57_p38`, `I57_p41`, `I57_p42`, `I49_p12`.
- Bốn ca E2-A đang được giữ tạm: `I57_p12`, `I49_p86`, `I57_p86`, `I49_p17`. Chúng còn nguyên process state và sẽ được resume khi E0 xong.
- `I57_p41` E2-A đã hoàn tất trong 868.744 giây, audit PASS, segment ratio 0.998885. E0 `I57_p41` vẫn đang chạy nên chưa có cặp hoàn tất để kết luận parity hoặc speedup.
- Thứ tự, worker cap và giới hạn subset được ghi trong [start_e2a_parallel_11.ps1](benchmark/full_rollout/start_e2a_parallel_11.ps1), [run_full_rollout_matrix.py](benchmark/run_full_rollout_matrix.py) và `benchmark/full_rollout/E2A/progress_priority_11.json`.
- Khi E0 hoàn thành, driver sẽ resume bốn ca được giữ rồi chạy full-matrix E2-A scheduler với worker cap 12. Các JSON/PID đang chạy sẽ được nhận lại; phần còn lại chạy theo thứ tự ưu tiên.
- Hai phiên bản đang chạy chồng lấn nên CPU/RAM contention có thể làm sai lệch wall runtime. Dữ liệu này vẫn dùng để kiểm tra semantic parity; không dùng trực tiếp để công bố speedup E0/E2-A. Cần chạy lại các ca đại diện tuần tự hoặc dưới điều kiện tài nguyên tương đương trước khi báo cáo speedup nghiên cứu.

## E2-A validation đã hoàn thành trước matrix full rollout

Các kết quả kế thừa từ nghiên cứu đã lưu trong [final_report.md](final_report.md), [correctness_argument.md](correctness_argument.md) và các thư mục `parity_tests/`, `snapshot_replay/`:

- Differential test E2-A/E0: **74/74 PASS** gồm 10 trường hợp được đặt tên và 64 trường hợp randomized với seed cố định `20261228`.
- Graph.batch snapshot replay: **18/18 PASS**, không ghi nhận mismatch ở candidate/group output.
- Hai rollout hoàn chỉnh kế thừa (P66, P71): decision signature, objective J và independent audit khớp E0; audit đều PASS.
- Pilot full-rollout `I17_p00` đã có trước matrix: E0 4.805319 giây, E2-A 4.302909 giây; cùng pair hash, cùng decision signature SHA-256, cùng J_reported/J_recalculated và audit PASS. Đây là một cặp pilot đơn lẻ, không đại diện cho speedup trên toàn workload.
- E2-A dùng distinct-vehicle count theo từng factory. Một xe ghé cùng factory nhiều lần chỉ được đếm một lần; chỉ bật segments khi số xe khác nhau có thể dùng factory không vượt port capacity. Trường hợp không chứng minh được điều kiện thì fallback về general forecast.
- Snapshot benchmark trước đó ghi nhận 385,485 candidate forecast dùng accelerated/segments path trên 18 snapshot; ví dụ P12 group 668 đạt 117.25x. Đây là batch speedup, **không phải** full-rollout speedup.
- Các boundary case còn thiếu được ghi trong báo cáo trước; vì vậy trạng thái E2-A correctness tổng thể trước matrix là **CONDITIONAL PASS**, chưa phải PASS tuyệt đối.

## E0/E2-A paired full-rollout results hiện có

| Rollout | E0 runtime (s) | E2-A runtime (s) | Tỷ lệ quan sát E0/E2-A | Decision/J/distance/delay/late orders | Audit hai bên |
|---|---:|---:|---:|:---:|:---:|
| I17_p00 (pilot) | 4.805 | 4.303 | 1.117x | Khớp | PASS/PASS |
| I49_p12 | 12,049.069 | 7,958.953 | 1.514x | Khớp | PASS/PASS |
| I49_p42 | 11,858.853 | 10,107.900 | 1.173x | Khớp | PASS/PASS |

Ở cả ba cặp trên, pair hash, decision signature SHA-256, J_reported/J_recalculated, distance, delay, late orders và physical deliveries đều bằng nhau. E2-A `I57_p41` đã PASS với runtime 868.744 giây và audit PASS, nhưng E0 `I57_p41` chưa xong nên chưa có cặp để đối chiếu.

Các tỷ lệ thời gian là quan sát sơ bộ. E2-A chạy chồng lấn với E0 nên tranh chấp tài nguyên có thể làm lệch runtime; không dùng các tỷ lệ này làm speedup chính thức. Cần đo lại ca đại diện trong điều kiện tài nguyên tương đương.

## Tiến độ E0 theo instance

| Instance | PASS | Đang chạy | Tổng | Runtime median của PASS (s) | Runtime mean của PASS (s) | Min–max (s) |
|---:|---:|---:|---:|---:|---:|---:|
| I17 | 5 | 0 | 5 | 6.583 | 8.120 | 4.805–12.960 |
| I41 | 10 | 0 | 10 | 1,458.881 | 2,624.159 | 161.963–9,602.828 |
| I49 | 8 | 2 | 10 | 5,594.276 | 5,576.645 | 340.334–12,049.069 |
| I57 | 7 | 3 | 10 | 7,004.279 | 6,205.152 | 260.879–12,814.443 |
| **Tổng** | **30** | **5** | **35** | — | — | — |

> Các thống kê ở đây chỉ dùng 30 rollout E0 đã PASS tại mốc cập nhật. Chúng chưa phải thống kê cuối cùng của instance vì I49 và I57 còn ca đang chạy.

## Kết quả từng rollout E0 đã hoàn tất

`J` là J_reported của rollout. Khoảng cách tính bằng km; delay tính bằng giây. Mỗi JSON tương ứng chứa thêm decision signature SHA-256, J_recalculated, số order/item, CPU, RAM, candidate forecast counters, backend và thông tin audit.

| Rollout | Runtime (s) | Distance (km) | Delay (s) | Late orders | J_reported | Audit |
|---|---:|---:|---:|---:|---:|:---:|
| I17_p12 | 9.932 | 3,337.7 | 9,243,739 | 198 | 25,677,219.663 | PASS |
| I17_p41 | 12.960 | 3,473.2 | 35,098,763 | 212 | 97,496,737.549 | PASS |
| I17_p86 | 6.583 | 3,290.2 | 611,782 | 62 | 1,699,558.954 | PASS |
| I17_p87 | 6.321 | 3,173.3 | 245,358 | 35 | 681,708.665 | PASS |
| I17_p00 | 4.805 | 3,493.4 | 127,457,672 | 209 | 354,049,263.559 | PASS |
| I41_p12 | 5,229.621 | 24,008.6 | 555,283,158 | 1,474 | 1,542,453,696.839 | PASS |
| I41_p38 | 9,602.828 | 24,301.1 | 1,118,538,586 | 1,367 | 3,107,052,113.800 | PASS |
| I41_p41 | 308.717 | 24,420.2 | 228,735,268 | 1,488 | 6,353,757,949.515 | PASS |
| I41_p42 | 5,003.093 | 21,290.3 | 716,433,768 | 1,419 | 1,990,094,225.806 | PASS |
| I41_p86 | 1,571.980 | 23,131.1 | 136,042,250 | 1,376 | 377,895,601.511 | PASS |
| I41_p17 | 2,166.671 | 25,829.6 | 104,308,353 | 999 | 289,745,941.592 | PASS |
| I41_p54 | 1,345.782 | 21,763.8 | 88,864,784 | 1,347 | 246,847,057.498 | PASS |
| I41_p87 | 403.826 | 23,013.7 | 68,523,262 | 952 | 190,342,854.718 | PASS |
| I41_p28 | 447.109 | 20,861.8 | 50,397,862 | 1,275 | 139,994,478.347 | PASS |
| I41_p00 | 161.963 | 24,584.9 | 5,958,181,844 | 1,493 | 16,550,505,613.920 | PASS |
| I49_p12 | 12,049.069 | 36,018.2 | 1,233,574,613 | 2,229 | 3,426,596,507.404 | PASS |
| I49_p42 | 11,858.853 | 34,706.8 | 2,019,473,183 | 2,197 | 5,609,648,077.624 | PASS |
| I49_p86 | 6,172.106 | 33,909.7 | 212,180,341 | 2,107 | 589,390,175.208 | PASS |
| I49_p17 | 5,954.124 | 39,099.1 | 212,753,129 | 1,695 | 590,981,304.880 | PASS |
| I49_p54 | 5,234.428 | 32,158.6 | 187,431,502 | 2,040 | 520,643,382.697 | PASS |
| I49_p87 | 1,495.208 | 35,371.5 | 150,875,665 | 1,585 | 419,099,423.159 | PASS |
| I49_p28 | 1,509.038 | 32,676.6 | 85,536,158 | 1,963 | 237,600,765.655 | PASS |
| I49_p00 | 340.334 | 37,391.4 | 13,699,108,281 | 2,244 | 38,053,078,932.247 | PASS |
| I57_p12 | 12,814.443 | 48,168.3 | 2,686,230,472 | 2,977 | 7,461,751,792.794 | PASS |
| I57_p86 | 9,481.751 | 45,265.2 | 391,123,971 | 2,862 | 1,086,455,927.652 | PASS |
| I57_p17 | 9,523.369 | 51,462.1 | 384,901,417 | 2,399 | 1,069,171,117.399 | PASS |
| I57_p54 | 7,004.279 | 42,691.4 | 391,274,296 | 2,853 | 1,086,874,471.358 | PASS |
| I57_p87 | 2,273.889 | 46,983.3 | 317,187,455 | 2,350 | 881,076,733.722 | PASS |
| I57_p28 | 2,077.456 | 41,717.0 | 181,472,482 | 2,733 | 504,090,644.948 | PASS |
| I57_p00 | 260.879 | 49,351.2 | 24,037,412,892 | 2,992 | 66,770,591,860.179 | PASS |

## Đọc kết quả hiện tại

- E0 đã hoàn thành toàn bộ 5 rollout I17 và 10 rollout I41. Phần đang chiếm thời gian là các cây chậm còn lại trên I49/I57; ca E0 đã hoàn tất lâu nhất hiện nay là I57_p12, 12,814.443 giây.
- `I49_p38`, `I49_p41`, `I57_p38`, `I57_p41`, `I57_p42` E0 đang chạy lại; thời gian của lượt mới đang bị kiểm duyệt phải, chưa có runtime cuối cùng, J hoặc audit.
- E2-A chồng lấn với E0: bốn ca đang compute, bốn ca được giữ tạm; ba rollout mới đã PASS. `I57_p41` E2-A PASS nhưng E0 cùng cây còn chạy.
- Không thể kết luận full-rollout semantic parity hoặc full-rollout speedup từ E0 riêng lẻ. Cần E2-A hoàn tất cùng 35 cây, rồi đối chiếu decision signature, J, khoảng cách, delay, late orders, physical deliveries và audit từng cặp.
- Các rollout PASS E0 không đồng nghĩa với kết quả E2-A; không dùng runtime E0 để suy ra speedup.

## Bảo toàn và giới hạn

- Benchmark ghi kết quả riêng từng rollout dưới `benchmark/full_rollout/E0/results/*.json` và tiến độ tại `E0/progress.json`; không ghi vào training ledger SQLite.
- Benchmark không resume training, không sửa GP/F4/RNG/checkpoint, không chạy Test25 và không merge vào main.
- Bằng chứng lưu trước trong `preservation_evidence.json` ghi nhận 83 fitness cùng digest ledger/checkpoint giống nhau trước và sau thí nghiệm trước đó. Lượt benchmark hiện tại vẫn tách biệt và không ghi vào ledger/checkpoint; đây không phải lần đọc lại SQLite trực tiếp mới.
- Sau khi các ca hoàn tất, script reproduction sẽ tổng hợp `full_rollout_results.csv`, summary JSON và Markdown. Chỉ các cặp hoàn tất mới được dùng để kết luận parity. Speedup từ các rollout chồng lấn sẽ được đánh dấu không so sánh được và cần benchmark lại đại diện trong điều kiện tương đương.

## Vị trí dữ liệu và lệnh tái lập

- E0 progress: `benchmark/full_rollout/E0/progress.json`
- Mỗi rollout E0: `benchmark/full_rollout/E0/results/`
- E2-A tranche ưu tiên 11 worker: `benchmark/full_rollout/E2A/progress_priority_11.json`
- Mỗi rollout E2-A: `benchmark/full_rollout/E2A/results/`
- Log scheduler/rollout: `benchmark/full_rollout/E0/logs/`
- Cấu hình matrix: `benchmark/full_rollout/full_rollout_config.json`
- Lệnh chạy tranche E2-A song song: `benchmark/full_rollout/start_e2a_parallel_11.ps1`
- Driver 12 worker và cooldown: `benchmark/full_rollout/run_12worker_cooling_coordinator.ps1`, khởi chạy bằng `benchmark/full_rollout/launch_12worker_cooling_coordinator.ps1`; trạng thái tại `benchmark/full_rollout/background_driver_status.json`.
- Quota, bốn PID được giữ và lịch cooldown: `benchmark/full_rollout/worker_quota_12_plan.json`; các lần nghỉ ghi vào `benchmark/full_rollout/cooldown_events.jsonl`.
- PID history của lượt tạm ngưng trước: `benchmark/full_rollout/suspended_processes.json` (các PID đó đã mất, không resume được sau lần ngắt qua đêm).
- Archive lượt bị ngắt và các RUNNING marker: `benchmark/full_rollout/interrupted_attempts/20261230_001820/`.
- Bản sao attempt bị dừng: `benchmark/full_rollout/interrupted_attempts/20261229_190811/`.
- Lệnh resume full matrix và summary: `benchmark/full_rollout/reproduction_commands.ps1`
- Báo cáo E1/E2-A trước đó: `final_report.md`
