# Runner mới cho Instance 9, kế tiếp R04

Mục tiêu là tăng số cây có điểm J hợp lệ mỗi phút, bao gồm thời gian giám sát,
kiểm tra độc lập, ghi checkpoint và chạy lại nếu có lỗi giám sát.

## Cấu hình bài toán

| Tham số | Giá trị |
| --- | --- |
| Instance | 9, cùng dữ liệu với R04 |
| Run mới | `gp_runs/dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05` |
| Train workers | 16 process workers, khóa trong protocol |
| Train | 75 đơn, 141 item |
| Test | 25 đơn, 34 item |
| Xe | 5 |
| Population | 100 |
| Thế hệ | 10, G0–G9; 1.000 vị trí đánh giá, có cache cây trùng |
| Độ sâu tối đa | 8; gốc có depth 0; không giới hạn số node |
| Khởi tạo | 50 Full + 50 Grow, độ sâu 2/3/4 |
| Seed GP / simulator | 42 / 0 |
| Tournament / elitism | 3 / 1 |
| Crossover / mutation | 0,8 / 0,3 |
| Primitives | `+`, `-`, `*`, `/` theo evaluator GP hiện có |
| Features | `delta_distance_km`, `delta_tardiness_seconds`, `delta_waiting_seconds`, `new_order_slack_seconds`, `min_residual_capacity` |
| Fitness | Minimize raw Train J, đối chiếu điểm độc lập và feasibility audit |
| Chọn cây | J tăng dần, rồi số node, rồi canonical tree |
| Validation | Không chạy |
| GP Test | Một lần sau khi chọn cây bằng Train |
| Baseline | Tái sử dụng VNSME Test đã được kiểm chứng đúng partition |
| Cache Train ban đầu | Rỗng; không nhập điểm Train từ R04 |
| Decision timeout / rollout timeout | 600 / 3.600 giây |
| Runner wall guard | 3.660 giây |
| Horizon / time slot | 604.800 / 600 giây |

## Thiết kế thực thi

`gp_dpdp_100_pop100_fast_runner.py` dùng process pool với cơ chế spawn của Windows.
Mỗi worker phụ trách toàn bộ một rollout, bộ giám sát và kiểm tra độc lập.
Các bước Python tốn CPU ở các worker có thể chạy trên nhiều lõi.

Các cây có thời gian đánh giá dài được giao trước, dựa trên thời gian Train đã đo ở R04.
Profile được sao chép và khóa trong protocol mới, chỉ chứa hash cây và thời gian đánh giá;
không nhập điểm J và không đọc thời gian Test để xếp lịch. Cây chưa có thời gian tham chiếu
dùng trung vị của profile. Lịch này giảm đoạn cuối thế hệ chỉ còn một cây lâu đang chạy.
Khi resume, profile đã khóa được đọc ngay trong run mới, không cần đọc lại thư mục R04.

Bộ giám sát lấy trực tiếp các PID thuộc Windows Job của rollout bằng
[QueryInformationJobObject](https://learn.microsoft.com/windows/win32/api/jobapi2/nf-jobapi2-queryinformationjobobject).
[Danh sách PID](https://learn.microsoft.com/windows/win32/api/winnt/ns-winnt-jobobject_basic_process_id_list)
bao gồm tiến trình thuộc Job và các Job con. Kiểm tra PID còn thuộc Job trước khi đọc thời gian CPU
giúp xử lý trường hợp PID được tái sử dụng. Việc đóng Job vẫn kết thúc các tiến trình con.

Chu kỳ giám sát vẫn là 50 ms và ngưỡng MONITORING_GAP là 3 giây. Lượt bị gap
được lưu vào `rollouts/parallel_attempts`, sau đó worker đó chạy lại ngay; các worker
khác tiếp tục làm việc. Tối đa hai lần chạy lại trong một lần gọi đánh giá. Nếu cả ba
lần đều gap, runner báo lỗi và giữ checkpoint, không ghi fitness cho cây đó.
Timeout thật vẫn được xử lý theo quy tắc fitness của thí nghiệm.

Mỗi hash cây chỉ được giao một lần trong thế hệ. Coordinator ghi cache, checkpoint và
fitness theo thứ tự member; lịch hoàn thành worker không quyết định thứ tự lai ghép.
Số tác vụ chờ được giới hạn tự nhiên bởi population 100, dữ liệu trong hàng đợi chỉ là cây
và đường dẫn; số rollout đồng thời bằng số worker đã khóa trong protocol.

Trước khi bắt đầu một rollout, worker chờ nếu RAM vật lý còn dưới 1 GiB; chờ quá 120 giây
thì báo lỗi để người dùng giải phóng RAM rồi resume. Đây là kiểm tra RAM trước khi nhận việc,
không phải giới hạn cứng bộ nhớ của Windows. RAM được dùng cho các rollout đồng thời;
RAM dự phòng giúp tránh paging.

`protocol.json.execution` khóa số worker, cách giám sát, retry và hash mã runner/helper.
Các runner cũ và kết quả R04 được giữ riêng. Dùng đúng runner mới để resume run mới.

## Theo dõi

Console hiển thị cả tiến độ ghi điểm theo member lẫn số rollout worker đã hoàn tất.
`official_training/worker_progress.json` ghi số rollout đã xong, số J hợp lệ và tốc độ
trong nhóm đang chạy. `resume_checkpoint.json` là tiến độ đã ghi bền vững.
Hai số có thể khác nhau trong lúc chờ một member chạy lâu.

Mỗi rollout có `execution_metrics.json`: PID worker, thời gian gồm retry, CPU của evaluator,
số lần truy vấn Job và thời gian truy vấn. CPU của evaluator không bao gồm CPU của simulator con.

```powershell
Set-Location D:\LA\dvrpsim
.\.venv\Scripts\python.exe -B .\gp_dpdp_100_pop100_fast_runner.py resume
```

Lệnh này dùng mặc định thư mục R05. Số worker được đọc từ protocol đã khóa.
Trong cửa sổ PowerShell khác:

```powershell
Set-Location D:\LA\dvrpsim
.\.venv\Scripts\python.exe -B .\gp_dpdp_100_pop100_fast_runner.py status
```

## Phép đo

Benchmark dùng cùng 32 cây G0 khác hash, có độ sâu 2/3/4, cùng Train Instance 9,
cache fitness rỗng trong từng thư mục và thực thi lần lượt. Thời gian tính cả khởi động worker,
kiểm tra, chạy lại và ghi checkpoint; chuẩn bị dữ liệu trước chạy được loại khỏi thời gian đo.
Các điểm J phải khớp từng cây. Đây là phép đo nhóm cây, chưa phải thời gian của cả 1.000 vị trí.

CPU và RAM là số liệu toàn máy, bao gồm các ứng dụng khác. Tổng thời gian truy vấn tiến trình
cộng qua các worker có thể lớn hơn thời gian thực vì các lần gọi chồng lấp.
Các tệp `benchmark_resources.json` lưu chuỗi mẫu CPU/RAM mỗi 0,5 giây.

Lượng RAM trống nền có thay đổi giữa các lượt đo; các ứng dụng khác của người dùng vẫn hoạt động.
Số đo CPU/RAM toàn máy không phải số đo riêng của chương trình Train.

## Kết quả đo ngày 27/11/2026

| Thiết kế | Worker | 32 cây, giây | J hợp lệ/phút | CPU toàn máy trung bình |
| --- | ---: | ---: | ---: | ---: |
| Runner cũ, cùng cách chạy R04 | 8 | 149,79 | 12,82 | 62,7% |
| Process pool + Job PID, lịch member | 8 | 148,49 | 12,93 | 53,3% |
| Process pool + Job PID, lịch member | 12 | 146,89 | 13,07 | 65,3% |
| Process pool + Job PID, lịch member | 16 | 148,04 | 12,97 | 64,0% |
| Process pool + Job PID + ưu tiên cây lâu, lần 1 | 12 | 112,14 | 17,12 | 71,7% |
| Process pool + Job PID + ưu tiên cây lâu, lần 2 | 12 | 119,58 | 16,06 | 67,3% |
| Process pool + Job PID + ưu tiên cây lâu | 16 | 111,43 | 17,23 | 71,8% |

Tất cả các lượt trong bảng đều có 32/32 điểm J hợp lệ, khớp nhau từng hash cây,
không có MONITORING_GAP. Runner cuối với 16 worker giảm 25,6% thời gian nhóm đo
so với runner cũ; throughput tăng 34,4%. Kết quả 12 worker gần với 16 worker,
vì vậy chưa đủ dữ liệu để khẳng định 16 worker luôn nhanh hơn trong mọi thế hệ.

Ở lần đo cuối 16 worker, RAM trống tối thiểu là 4,50 GiB; mức dùng RAM toàn máy cao nhất 71%.
Trong lần đo 16 worker trước đó, các ứng dụng nền chiếm nhiều RAM hơn, RAM trống có lúc
còn 0,87 GiB. Điều này cho thấy cần xét cả lượng RAM khả dụng khi tăng số worker.

Các số trên không được ngoại suy thành thời gian hoàn tất cả 1.000 vị trí Train.
Nhóm 32 cây không có retry ở cả bản cũ lẫn mới, nên chưa đo được trực tiếp lợi ích
của việc bỏ chờ cả thế hệ rồi chạy bù tuần tự. Cơ chế retry mới được kiểm tra bằng test gây gap.

Các tệp số đo gốc:

- `gp_runs/fast_benchmark_20261127/old8_repeat1/benchmark_result.json`
- `gp_runs/fast_benchmark_final_20261127/results.json` — prototype chưa xếp lịch theo thời gian.
- `gp_runs/fast_scheduled_benchmark_20261127/results.json` — 12 worker, hai lần đo độc lập.
- `gp_runs/fast_scheduled16_benchmark_20261127/results.json` — 16 worker, thiết kế cuối.

Các thư mục benchmark là kết quả kiểm thử riêng; R05 được chuẩn bị với cache Train rỗng.

## Kiểm tra hoàn tất và trạng thái R05

Sáu test tự động đạt, gồm: timeout kết thúc đúng cây tiến trình và không ảnh hưởng tiến trình
ngoài Job, MONITORING_GAP vẫn làm lượt không hợp lệ, kết thúc bình thường, chạy lại có lưu
bằng chứng, dừng sau số retry giới hạn, xếp lịch theo thời gian và gộp hash trùng.

Run kiểm thử 16 worker đã resume từ G0 M32, hoàn tất G0 rồi chuyển sang G1 M1:

- 100/100 điểm G0 hợp lệ và khớp chính xác R04 theo từng hash.
- 100 hash của quần thể G1, RNG sau lai ghép và toàn bộ lineage khớp R04.
- 100 rollout Train mới, một lần cache cho elite; không nhập fitness từ run khác.
- Không có gap, không có archive chạy bù; lock được gỡ sau khi dừng có checkpoint.
- Protocol của thiết kế cuối được kiểm tra thành công.

Kết quả chi tiết nằm tại
`gp_runs/fast_scheduled16_benchmark_20261127/fast16_repeat1/validation_report.json`.
G0 kiểm thử mất 310,36 giây tính gộp hai phiên, so với 602,41 giây của G0 R04 lịch sử.
Đây là so sánh lịch sử với điều kiện nền khác nhau, không dùng để cam kết thời gian cả run.

R05 được chuẩn bị riêng ở G0 M0, 0/1.000 vị trí, chưa khởi chạy rollout.
Protocol khóa 16 worker và thời gian tham chiếu của 775 hash Train từ R04.
Protocol SHA-256: `419933476dccb4f7581263212efb4a00bbef000cee450b3ce692199ea4015b15`.
Máy đo: Intel Core i5-12500H, 12 lõi/16 luồng, RAM khoảng 16 GB.
