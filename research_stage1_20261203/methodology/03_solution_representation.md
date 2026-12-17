# 3. Từ cá thể GP đến lời giải DPDP

| Khái niệm | Đối tượng và miền áp dụng |
|---|---|
| GP individual | AST có metadata và SHA-256, dùng chung qua các epoch của một rollout |
| Priority rule | Hàm vô hướng \(f_T:\mathbb R^5\to\mathbb R\) trên vector feature của một candidate khả thi, với guard số học |
| Dispatching decision | Tại một group trong epoch, chọn một bộ \((v,p,d)\) khả thi hoặc giữ pending nếu tập rỗng. Raw decision áp dụng cuối epoch sau khi xét các nhóm |
| Complete DPDP solution | Chuỗi visit đã thực hiện của cả fleet, thời điểm travel/queue/service và phân công item trên cả rollout |

Snapshot T1 của E2.5 có năm xe capacity 15 pallet và nhóm 1 thuộc đơn `1648150066`. Release 60.495 s (16:48:15), due 74.895 s (20:48:15), decision 60.600 s (16:50). Group có item `-7`, `-8`, `-9`, mỗi item một pallet. Forecast trước chèn là 63,8 km, 0 s tardiness, 0 xe·s dock wait. Candidate census là 25 lý thuyết, 13 rejected, 12 feasible. Trace group cho biết số rejected, không cấp vector score của các ứng viên bị loại hoặc ánh xạ nguyên nhân cho từng khóa rejected. Cây G8/M5 chọn `V_1:1:2` có \((D,T,W,S,C)=(3,0,0,7599,11.25)\) và score −5.076,989. Parent G7/M74 chọn `V_2:3:4` trên cùng state. So sánh này đo một lựa chọn khi giữ nguyên candidate set.

Test25 của A1 là **rollout khác** với T1. Tuyến Test25 dưới đây là chuỗi thực hiện từ `simulation.log`, gồm chuyển động phát sinh và visit có thể ở cùng factory. Khoảng chờ dock là từ arrival đến service start; service là từ service start đến finish. Ký hiệu P/D trong hình tuyến cho số item nạp/dỡ. Tệp data giữ item ID, OD và thời điểm chính xác.

### Snapshot, candidates và route update ở T1

State SHA-256 `baab4960f613eb77d1d54ca01c6cbc3c9fef9c9b809f29851781dce85e23b6a0`. Pickup F05, delivery F01. Chỉ số từ 0, delivery index trong route sau pickup. Đã xác minh trial plan hash của cả 12 ứng viên.

| Xe | Pallet đang mang | Current/destination | Future sequence |
| --- | --- | --- | --- |
| V_1 | 0 | đang đi → F04 ETA 62604 | F04 → F06 |
| V_2 | 1.0 | F03 | F05 → F01 → F01 → F06 |
| V_3 | 5.0 | F02 | F07 → F06 |
| V_4 | 0 | F01 | F06 |
| V_5 | 0.25 | F07 | F05 → F03 |

| Mã T1 | Factory ID |
| --- | --- |
| F01 | 5e2e9efa5ade4984bb18af66028bc0c8 |
| F02 | 9b40bfd6ca1c432498685540652a5a8b |
| F03 | 9f1a09c368584eba9e7f10a53d55caae |
| F04 | b6dd694ae05541dba369a2a759d2c2b9 |
| F05 | dd538f8238a5430b8135b89b8afe2511 |
| F06 | f6faef4b36e743328800b961aced4a2c |
| F07 | ffd0ed8719f54294a452ed3e3b6a986c |

| Candidate | D | T | W | S | C | Score cha | Rank cha | Score con | Rank con |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V_1:1:2 | 3 | 0 | 0 | 7599 | 11.25 | -5076.989 | 4 | -5076.989 | 1 |
| V_4:1:2 | 2.3 | 0 | 0 | 8055 | 12 | -4564.48565 | 5 | -4564.48565 | 2 |
| V_3:1:2 | 3.3 | 0 | 0 | 5667 | 10 | -3959.49 | 6 | -3959.49 | 3 |
| V_1:2:3 | 2.3 | 0 | 0 | 5427 | 12 | -3079.09435 | 7 | -3079.09435 | 4 |
| V_5:2:3 | 2.2 | 0 | 0 | 4215 | 9.75 | -2308.485 | 8 | -2308.485 | 5 |
| V_3:2:3 | 2.3 | 0 | 0 | 3591 | 10 | -2039.35522 | 9 | -2039.35522 | 6 |
| V_2:4:5 | 2.3 | 4137 | 0 | -4137 | 0 | -1258.74652 | 11 | 17113510.3 | 7 |
| V_5:1:2 | 0.8 | 4680 | 0 | 6507 | 9.75 | 39113.3125 | 12 | 21895883.3 | 8 |
| V_2:2:3 | 0.8 | 4836 | 0 | 39 | 0 | -12079.2712 | 2 | 23374816.7 | 9 |
| V_2:0:1 | 0.8 | 4836 | 0 | 2919 | 0 | -11359.2712 | 3 | 23375536.7 | 10 |
| V_2:2:5 | 3.1 | 6549 | 0 | -4233 | 0 | -1357.39258 | 10 | 42888043.6 | 11 |
| V_2:3:4 | 0.8 | 6657 | 0 | -1821 | 0 | -17096.7712 | 1 | 44298552.2 | 12 |

| Winner | Future trước | p | d | Future sau |
| --- | --- | --- | --- | --- |
| V_1:1:2 | F04 → F06 | 1 | 2 | F04 → F05 [P] → F01 [D] → F06 |
| V_2:3:4 | F05 → F01 → F01 → F06 | 3 | 4 | F05 → F01 → F01 → F05 [P] → F01 [D] → F06 |

Pickup theo item 7, 8, 9 và delivery theo 9, 8, 7. Các score và tọa độ terminal làm tròn khi trình bày. Nguồn `dvrpsim\evolution_analysis_20261201\E2_5/evidence/T1_FOCAL_STATE.json`, `dvrpsim\evolution_analysis_20261201\E2_5/evidence/R001/captured_candidates.jsonl.gz` và `dvrpsim\evolution_analysis_20261201\E2_5/COMMON_STATE_CANDIDATE_SCORES.csv.gz`.

### Lời giải thực hiện của A1 Test25

| Xe | km | Chuỗi gồm nhà máy ban đầu |
| --- | --- | --- |
| V_1 | 74.0 | F13 → F15 (P1/D0) → F05 (P0/D1) → F03 (P1/D0) → F03 (P2/D0) → F15 (P0/D2) → F15 (P0/D1) → F15 (P1/D0) → F05 (P0/D1) |
| V_2 | 59.5 | F06 → F07 (P1/D0) → F07 (P1/D0) → F15 (P0/D1) → F10 (P1/D0) → F05 (P0/D1) → F15 (P0/D1) → F02 (P1/D0) → F01 (P0/D1) → F17 (P1/D0) → F09 (P0/D1) → F05 (P1/D0) → F03 (P0/D1) |
| V_3 | 95.2 | F16 → F02 (P1/D0) → F09 (P0/D1) → F12 (P1/D0) → F15 (P0/D1) → F02 (P1/D0) → F02 (P1/D0) → F09 (P0/D1) → F09 (P0/D1) → F02 (P1/D0) → F09 (P0/D1) |
| V_4 | 44.9 | F14 → F15 (P4/D0) → F02 (P1/D0) → F09 (P0/D1) → F10 (P0/D4) → F02 (P1/D0) → F02 (P1/D0) → F09 (P0/D1) → F09 (P0/D1) → F10 (P1/D0) → F04 (P0/D1) |
| V_5 | 90.0 | F11 → F03 (P1/D0) → F05 (P0/D1) → F02 (P1/D0) → F08 (P5/D0) → F05 (P0/D5) → F09 (P0/D1) → F15 (P2/D0) → F10 (P0/D2) → F02 (P1/D0) → F09 (P0/D1) |

Đủ 50 visit. Tổng 363.6 km, 0 giây trễ, J=72.72; tổng chờ dock 0.0 s. P/D là item nạp/dỡ. Hai hệ mã T1 và Test25 độc lập.

| Mã Test25 | Factory ID |
| --- | --- |
| F01 | 206128e3ee9a458d9cfd053cedc0fad6 |
| F02 | 2445d4bd004c457d95957d6ecf77f759 |
| F03 | 32ab2049f3fb437881ff3912470d7840 |
| F04 | 3ad35edbd14b4dae8e5808d0b7e82a1a |
| F05 | 5e2e9efa5ade4984bb18af66028bc0c8 |
| F06 | 7fe14b93f0f04ee7a994ef5b2c1fdb72 |
| F07 | 8479328003a8427ca68b7600f0ac7045 |
| F08 | 9b40bfd6ca1c432498685540652a5a8b |
| F09 | 9f1a09c368584eba9e7f10a53d55caae |
| F10 | b6dd694ae05541dba369a2a759d2c2b9 |
| F11 | becb4f85393540b287e7329758b8d832 |
| F12 | d1f8de642d734931be957336196d996d |
| F13 | e2d5093fbe36431f8986ddb0e1c586be |
| F14 | e47399648fa842b2b8f80094343d8091 |
| F15 | f6faef4b36e743328800b961aced4a2c |
| F16 | fa366fc87a124d32926daa5bb093129f |
| F17 | ffd0ed8719f54294a452ed3e3b6a986c |

Chuỗi event chi tiết theo giây từ đầu ngày mô phỏng:

| Xe | Visit | OD | Departure | Arrival | Service start | Service end | Item nạp | Item dỡ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V_1 | 1 | F13→F15 | 73200.0 | 77628.0 | 77628.0 | 79488.0 | 2011510083-1 | — |
| V_1 | 2 | F15→F05 | 79488.0 | 79764.0 | 79764.0 | 81624.0 | — | 2011510083-1 |
| V_1 | 3 | F05→F03 | 81624.0 | 83712.0 | 83712.0 | 85572.0 | 2138400087-1 | — |
| V_1 | 4 | F03→F03 | 85572.0 | 85572.0 | 85572.0 | 87492.0 | 2243560094-1, 2243560094-2 | — |
| V_1 | 5 | F03→F15 | 87492.0 | 89304.0 | 89304.0 | 91224.0 | — | 2243560094-2, 2243560094-1 |
| V_1 | 6 | F15→F15 | 91224.0 | 91224.0 | 91224.0 | 93084.0 | — | 2138400087-1 |
| V_1 | 7 | F15→F15 | 93084.0 | 93084.0 | 93084.0 | 94944.0 | 2321040096-1 | — |
| V_1 | 8 | F15→F05 | 94944.0 | 95220.0 | 95220.0 | 97080.0 | — | 2321040096-1 |
| V_2 | 1 | F06→F07 | 70200.0 | 71208.0 | 71208.0 | 73068.0 | 1920140076-1 | — |
| V_2 | 2 | F07→F07 | 73068.0 | 73068.0 | 73068.0 | 74988.0 | 1936120078-1 | — |
| V_2 | 3 | F07→F15 | 74988.0 | 76020.0 | 76020.0 | 77940.0 | — | 1936120078-1 |
| V_2 | 4 | F15→F10 | 77940.0 | 78048.0 | 78048.0 | 79908.0 | 2038250084-1 | — |
| V_2 | 5 | F10→F05 | 79908.0 | 80088.0 | 80088.0 | 81948.0 | — | 2038250084-1 |
| V_2 | 6 | F05→F15 | 81948.0 | 82224.0 | 82224.0 | 84084.0 | — | 1920140076-1 |
| V_2 | 7 | F15→F02 | 84084.0 | 84996.0 | 84996.0 | 86916.0 | 2209210091-1 | — |
| V_2 | 8 | F02→F01 | 86916.0 | 87960.0 | 87960.0 | 89880.0 | — | 2209210091-1 |
| V_2 | 9 | F01→F17 | 89880.0 | 90036.0 | 90036.0 | 92076.0 | 2201410090-1 | — |
| V_2 | 10 | F17→F09 | 92076.0 | 92148.0 | 92148.0 | 94188.0 | — | 2201410090-1 |
| V_2 | 11 | F09→F05 | 94188.0 | 94452.0 | 94452.0 | 96372.0 | 2326550098-1 | — |
| V_2 | 12 | F05→F03 | 96372.0 | 98460.0 | 98460.0 | 100380.0 | — | 2326550098-1 |
| V_3 | 1 | F16→F02 | 70800.0 | 71844.0 | 71844.0 | 73704.0 | 1936210079-1 | — |
| V_3 | 2 | F02→F09 | 73704.0 | 74592.0 | 74592.0 | 76452.0 | — | 1936210079-1 |
| V_3 | 3 | F09→F12 | 76452.0 | 79416.0 | 79416.0 | 81276.0 | 2004530082-1 | — |
| V_3 | 4 | F12→F15 | 81276.0 | 84228.0 | 84228.0 | 86088.0 | — | 2004530082-1 |
| V_3 | 5 | F15→F02 | 86088.0 | 87000.0 | 87000.0 | 88920.0 | 2221010092-1 | — |
| V_3 | 6 | F02→F02 | 88920.0 | 88920.0 | 88920.0 | 90780.0 | 2222490093-1 | — |
| V_3 | 7 | F02→F09 | 90780.0 | 91668.0 | 91668.0 | 93528.0 | — | 2222490093-1 |
| V_3 | 8 | F09→F09 | 93528.0 | 93528.0 | 93528.0 | 95448.0 | — | 2221010092-1 |
| V_3 | 9 | F09→F02 | 95448.0 | 96336.0 | 96336.0 | 98256.0 | 2333310099-1 | — |
| V_3 | 10 | F02→F09 | 98256.0 | 99144.0 | 99144.0 | 101064.0 | — | 2333310099-1 |
| V_4 | 1 | F14→F15 | 71400.0 | 72888.0 | 72888.0 | 75528.0 | 1943400080-1, 1943400080-2, 1943400080-3, 1943400080-4 | — |
| V_4 | 2 | F15→F02 | 75528.0 | 76440.0 | 76440.0 | 78360.0 | 2004010081-1 | — |
| V_4 | 3 | F02→F09 | 78360.0 | 79248.0 | 79248.0 | 81168.0 | — | 2004010081-1 |
| V_4 | 4 | F09→F10 | 81168.0 | 81252.0 | 81252.0 | 83892.0 | — | 1943400080-4, 1943400080-3, 1943400080-2, 1943400080-1 |
| V_4 | 5 | F10→F02 | 83892.0 | 84816.0 | 84816.0 | 86856.0 | 2149260088-1 | — |
| V_4 | 6 | F02→F02 | 86856.0 | 86856.0 | 86856.0 | 88776.0 | 2159460089-1 | — |
| V_4 | 7 | F02→F09 | 88776.0 | 89664.0 | 89664.0 | 91584.0 | — | 2159460089-1 |
| V_4 | 8 | F09→F09 | 91584.0 | 91584.0 | 91584.0 | 93624.0 | — | 2149260088-1 |
| V_4 | 9 | F09→F10 | 93624.0 | 93708.0 | 93708.0 | 95748.0 | 2323390097-1 | — |
| V_4 | 10 | F10→F04 | 95748.0 | 95868.0 | 95868.0 | 97908.0 | — | 2323390097-1 |
| V_5 | 1 | F11→F03 | 70200.0 | 72012.0 | 72012.0 | 73872.0 | 1921290077-1 | — |
| V_5 | 2 | F03→F05 | 73872.0 | 75960.0 | 75960.0 | 77820.0 | — | 1921290077-1 |
| V_5 | 3 | F05→F02 | 77820.0 | 78876.0 | 78876.0 | 80736.0 | 2129500085-1 | — |
| V_5 | 4 | F02→F08 | 80736.0 | 82284.0 | 82284.0 | 85164.0 | 2130440086-1, 2130440086-2, 2130440086-3, 2130440086-4, 2130440086-5 | — |
| V_5 | 5 | F08→F05 | 85164.0 | 87240.0 | 87240.0 | 90120.0 | — | 2130440086-5, 2130440086-4, 2130440086-3, 2130440086-2, 2130440086-1 |
| V_5 | 6 | F05→F09 | 90120.0 | 90384.0 | 90384.0 | 92244.0 | — | 2129500085-1 |
| V_5 | 7 | F09→F15 | 92244.0 | 92280.0 | 92280.0 | 94560.0 | 2247110095-1, 2247110095-2 | — |
| V_5 | 8 | F15→F10 | 94560.0 | 94668.0 | 94668.0 | 96948.0 | — | 2247110095-2, 2247110095-1 |
| V_5 | 9 | F10→F02 | 96948.0 | 97872.0 | 97872.0 | 99732.0 | 2358100100-1 | — |
| V_5 | 10 | F02→F09 | 99732.0 | 100620.0 | 100620.0 | 102480.0 | — | 2358100100-1 |

Nguồn `ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/test/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef/runner/simulation.log` và `ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/test/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef/runner/result.json`. Đối chiếu từng leg bằng ma trận OD, item pickup/delivery cùng xe, đúng factory và ngày release/deadline trong input.

## Hình minh họa

- [T1: trạng thái đội xe và tuyến tương lai](../figures/routing/t1_before.svg) ([PDF](../figures/routing/t1_before.pdf), [PNG](../figures/routing/t1_before.png)). Dữ liệu thực tế tại t = 60600 s.
- [T1: ba phương án chèn đã kiểm hash](../figures/routing/t1_candidates.svg) ([PDF](../figures/routing/t1_candidates.pdf), [PNG](../figures/routing/t1_candidates.png)). Cùng snapshot; số loại là aggregate.
- [T1: five terminals và scores của cả hai cây](../figures/routing/t1_scores.svg) ([PDF](../figures/routing/t1_scores.pdf), [PNG](../figures/routing/t1_scores.png)). Đã tính lại score và xếp hạng từng candidate.
- [Pair Insertion trên tuyến thật trước và sau](../figures/routing/t1_pair_insertion.svg) ([PDF](../figures/routing/t1_pair_insertion.pdf), [PNG](../figures/routing/t1_pair_insertion.png)). Ví dụ thật V_1 và route hash trùng.
- [Lời giải Test25 thực hiện của 5 xe](../figures/routing/a1_test25_routes.svg) ([PDF](../figures/routing/a1_test25_routes.pdf), [PNG](../figures/routing/a1_test25_routes.png)). Chuỗi OD thực từ log, kể cả visit liên tiếp cùng nhà máy.
- [Timeline travel, chờ dock và service của A1 Test25](../figures/routing/a1_test25_timeline.svg) ([PDF](../figures/routing/a1_test25_timeline.pdf), [PNG](../figures/routing/a1_test25_timeline.png)). Sự kiện thật; khoảng trắng là thời gian rỗi; tổng chờ 0.0 s.
