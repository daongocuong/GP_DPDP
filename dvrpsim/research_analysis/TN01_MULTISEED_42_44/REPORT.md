# Báo cáo phân tích chuyên sâu TN01 Multi-seed GP–DPDP

## Bài toán nghiên cứu và thiết kế

Phân tích ảnh hưởng của kích thước Train (55/75 order), giới hạn cấu trúc (depth 5/8) và GP seed tới quá trình GP và Development J trên Instance 9. Các cấu hình là A1=(55, depth5, 63 nodes), A2=(75, depth5, 63 nodes), C1=(55, depth8, không đặt max nodes riêng), C2=(75, depth8, không đặt max nodes riêng). Ba GP seed là 42, 43, 44.

Đầu ra là Development Test25. Tập này đã được xem trong nghiên cứu, do vậy mọi so sánh ở đây là mô tả/preliminary; không gọi là Independent Test và không dùng làm validation độc lập. Không huấn luyện lại, không mở sealed holdout, không chạy rollout bổ sung.

Nguồn seed42: matrix parallel cho A1/A2/C1; C2 từ run lịch sử r05 như nêu trong SEED42_METADATA. Seed43: campaign tn01_multiseed_instance9. Seed44: campaign tn01_multiseed_instance9_seed44. Mỗi thư mục nguồn có receipt, protocol và population artifacts.

## Kiểm chứng protocol

`data/PROTOCOL_COMPARISON.csv` đối chiếu protocol JSON cho 12 run; `RUN_INVENTORY.csv` ghi đường dẫn và tính sẵn có; `SOURCE_EVIDENCE.csv` lưu SHA-256 artifact nguồn. GP seed khác nhau theo run; protocol hash khác giữa cấu hình do các tham số Train/structure và provenance. C2 seed42 là r05 tái sử dụng: audit seed42 nêu cùng Train/Test split, evaluator, G0 population, cây Best Train và selection rule; retention (`gzip_verified_train`) và timing profile khác. Do đó C2 seed42 Development J dùng được cho mô tả với provenance tách biệt, nhưng runtime/storage không so trực tiếp.

Campaign chính có bảng legacy đánh dấu seed44 `NOT_RUN`; run seed44 thực tế nằm trong campaign riêng với 4/4 receipt hoàn tất. Đây là khác biệt tổ chức/lưu trữ đã giải quyết bằng cách tham chiếu cả hai campaign. Không có căn cứ từ đó để coi seed44 chưa chạy.

## Kết quả tổng thể

Từng run và thành phần score có trong `data/RUN_RESULTS.csv`. Score audit tái tính Decimal theo `J = distance_km/5 + 10000 × tardiness_seconds/3600`; 12/12 giá trị khớp independent score record. Feasibility status PASS được ghi ở 12 run.

Development J:

| Cấu hình | Seed42 | Seed43 | Seed44 | Mean | Sample SD |
|---|---:|---:|---:|---:|---:|
| A1 | 72.72 | 4070.284 | 22417.576 | 8853.527 | 11915.649 |
| A2 | 7049.964 | 15389.213 | 20435.051 | 14291.410 | 6759.735 |
| C1 | 4057.898 | 15884.691 | 7498.138 | 9146.909 | 6083.346 |
| C2 | 14151.758 | 20435.051 | 10388.816 | 14991.875 | 5075.535 |

Thứ hạng tốt nhất = 1. A1 đứng đầu ở seed42 và seed43; C1 đứng đầu seed44. A1 có mean thấp nhất, nhưng sample SD lớn nhất do độ phân tán 72.72–22417.58. Ba seed cho thấy biến động đáng kể, không cho phép kết luận tổng quát.

Các paired differences `right − left` (J thấp hơn là tốt hơn) cho bốn cặp: A2−A1 là +6977.24, +11318.93, −1982.52 theo seed42/43/44; C2−C1 là +10093.86, +4550.36, +2890.68; C1−A1 là +3985.18, +11814.41, −14919.44; C2−A2 là +7101.79, +5045.84, −10046.24. Train55 thắng A1/A2 ở 2/3 seed và C1/C2 ở 3/3; depth5 thắng depth8 ở hai seed đầu trong cả hai Train size, còn depth8 thắng seed44. Bảng đầy đủ tại `PAIRWISE_COMPARISON.csv`.

Factorial effects theo seed và interaction difference-in-differences tại `FACTORIAL_EFFECTS.csv`. Dấu/độ lớn effects thay đổi theo seed; không tuyên bố ý nghĩa thống kê với n=3.

## Quá trình tiến hóa

`GENERATION_METRICS.csv` có 120 hàng cho tất cả 12×10 population snapshots: best/mean/median/std/worst, best-so-far, percentile, valid/invalid, unique/duplicate/new genotype, depth/node summaries, distinct fitness, cache hits và runtime. `TREE_BEST_BY_GENERATION.csv` giữ hash/expression/size của best member từng generation; `LARGEST_IMPROVEMENT.csv` chỉ ra transition tạo mức cải thiện best-so-far lớn nhất. `CONVERGENCE_DIAGNOSTICS.csv` tính first best, chuỗi generation không cải thiện, thay đổi diversity/depth/node và khoảng cách distinct genotype–fitness. Hình 11–16 cho thấy metric theo G0–G9. Cây được chọn có thể xuất hiện trước G9; first appearance lưu trong RUN_RESULTS.

Stagnation có thể được mô tả bằng các đoạn best-so-far không đổi. Điều đó tự nó không chứng minh premature convergence. Population summaries đủ cho diversity và size trends; `OPERATOR_METRICS.csv` ghi UNKNOWN cho operator attempts/rejections khi không có ledger chuẩn hóa đủ cho mọi run. Bloat hoặc hội tụ sớm cần đánh giá đồng thời genotype lineage, tree size, score và phenotype; không kết luận chỉ từ một biểu đồ.

## Cây GP và Feature

`SELECTED_TREES.csv` chứa AST JSON thật, hash, biểu thức, depth, node count, số phép toán +/−/*//, ERC và tần suất Feature D/T/W/S/C; AST được lưu riêng trong `trees/`. `POPULATION_FEATURE_FREQUENCY.csv` thống kê tỷ lệ genotype có từng Feature qua G0–G9. Không rút gọn biểu thức vì phép chia bảo vệ/clipping và thứ tự tính toán có thể quan trọng. Feature frequency không đồng nghĩa ảnh hưởng thực tế lên quyết định. Hình 19 vẽ AST thật ba cây A1; hình 18 so sánh depth/node của 12 cây.

Top-10 unique Train trees mỗi run được lấy từ G0–G9 và deduplicate theo tree hash. Top-10 đầy đủ tại `TOP10_TREES_PER_RUN.csv`; hiện chỉ cây được chọn có Development rollout, nên `TRAIN_DEVELOPMENT_CORRELATION.csv` đánh dấu correlation NOT_ESTIMABLE và `ADDITIONAL_EVALUATION_PLAN.csv` ghi các rollout dự kiến nhưng chưa chạy. Không gộp Train J giữa Train55 và Train75.

## A1 seed 42/43/44 và phân tích lời giải

Development J là 72.72, 4070.284444… và 22417.575555… tương ứng. J seed42 và seed44 khác hơn 22,344.86. Thành phần seed42: 363.6 km, 0 giây trễ; seed43: 379.2 km, 1438 giây; seed44: 435.1 km, 8039 giây. Theo công thức benchmark, phần trễ chiếm 0, 3994.44 và 22330.56 J; phần distance chiếm 72.72, 75.84 và 87.02. Vì thế chênh lệch A1 seed44 chủ yếu đến từ tardiness, cùng với distance tăng nhẹ. Đây là phân rã VERIFIED, không giải thích quyết định nào gây trễ.

Training populations khởi tạo khác nhau theo seed và trajectories tiến hóa khác nhau. Best Train cải thiện trong từng run, nhưng Best Train J không thể so trực tiếp giữa Train55 và Train75 vì tập đánh giá khác nhau. Cây cuối, expression và Feature count có thể đối chiếu tại CSV AST.

Decision trace chưa cho phép so ba policy trên cùng snapshot và candidate set. Cần shared-state replay tối thiểu, ghi vector Feature, raw score mỗi candidate, rank, vehicle/insertion, slack và dự báo distance/tardiness. Không so các trajectory sau khi chúng đã phân kỳ như cùng trạng thái; replay chưa chạy.

## Trùng Development J

A2 seed44 và C2 seed43 có cùng Decimal J `20435.05111111111111111111111`, distance 369.7 km và tardiness 7330 giây. Tree hash khác nhau; do đó không phải cùng cây. Kết quả có thể là cùng scalar objective do cùng tổng distance/trễ, nhưng decision/route/execution hash chưa được xác minh trong tie audit; không kết luận cùng hành vi. `FITNESS_TIE_ANALYSIS.csv` lưu bằng chứng và UNKNOWN fields.

## Kết luận 12 câu hỏi

1. A1 tốt hơn C1? PRELIMINARY: J thấp hơn ở hai seed, cao hơn ở seed44; A1 mean thấp hơn nhẹ, không có thắng lợi đồng nhất.
2. A1 seed42 đặc biệt thuận lợi? VERIFIED là giá trị quan sát; HYPOTHESIS là initialization/trajectory thuận lợi, cần thêm seed/replay.
3. Vì sao A1 seed44 J cao? VERIFIED: chủ yếu tardiness contribution tăng; nguyên nhân policy-level UNKNOWN.
4. Train55 tốt hơn Train75? PRELIMINARY: lợi thế J ở 2/3 seed tại depth5 và 3/3 seed tại depth8.
5. Depth5 hay depth8 phù hợp hơn? PRELIMINARY: depth5 thắng ở seed42/43, depth8 ở seed44; chưa có đáp án ổn định.
6. Interaction? PRELIMINARY: DID phụ thuộc seed; cần thêm seed và thiết kế cân bằng.
7. Seed ảnh hưởng? VERIFIED: G0, trajectory metrics, selected trees và Development outcome khác nhau.
8. Best Train phù hợp? UNKNOWN: cần Development score cho top candidates trước khi tính correlation/rank selection.
9. Feature nào liên quan? HYPOTHESIS: chỉ có cấu trúc counts; cần intervention hoặc matched snapshot replay.
10. Overfitting/stagnation/premature convergence? Stagnation PRELIMINARY từ best-so-far; overfitting/premature convergence UNKNOWN nếu không có independent holdout/behavioral diversity.
11. Diagnostic rollout? Shared snapshot A1 replay và unique Top-10 Development evaluations; kế hoạch có, chưa chạy.
12. Sau seed45–51? Hoàn tất seed với protocol khóa; sau đó xác nhận trên data chưa dùng trong selection theo quy trình riêng.

## Hạn chế và nghiệm thu

12 run, 120 generation, 12 selected AST, 120 dòng top-10 (tối đa 10 cây/run trước dedupe toàn cục), 23 CSV và 12/12 score match. Tạo 22 loại hình, mỗi loại ở PNG, SVG và PDF vector (66 file). Hai hình tùy điều kiện về tuyến xe và candidate-ranking divergence không tạo: compact result chỉ giữ distance theo xe, còn decision trace không chứa feature vector/ranking đồng bộ.

Execution audit ghi **9,737 đường dẫn artifact nguồn** đã được mở hoặc hash; bảng evidence có 9,759 dòng gồm map nguồn và map hình. Thư mục mới có **113 file, 4,997,942 bytes** (xấp xỉ 4.77 MiB); manifest gốc lập hash cho 112 file khác nó. Lượt tái tạo cuối của ba script mất khoảng **13 giây** trên máy này, không tính thời gian đọc/khảo sát tương tác trước đó. Không training/rollout mới. Thời gian training của seed42 không có acceptance receipt tương thích ở các nguồn này nên để trống; các số seed43/44 lấy từ acceptance receipt.
