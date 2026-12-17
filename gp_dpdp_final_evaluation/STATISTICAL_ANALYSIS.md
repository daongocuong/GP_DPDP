# Statistical analysis — PLAN / NO FINAL DATA

Không có kết quả multi-seed hoặc independent-test mới để tính mean/CI/p-value, boxplot hay paired effect. Các dòng NOT_RUN không được coi là0 hoặc đưa vào thống kê. Những số dưới đây là quy tắc phân tích dự kiến, phải khóa cùng protocol trước Test độc lập.

## Đơn vị quan sát và estimand

- Stability: phân phối J qua GP/RS seed **trong từng instance**, conditional trên dataset cố định và simulator0. Pair theo `(experiment,dataset_id,seed,selection_policy,budget,protocol_version)`, không ghép chỉ vì cùng seed integer khi dataset khác.
- Generalization across instances: mỗi instance là một cluster độc lập nếu nguồn dữ liệu thực sự độc lập. Trước hết tính paired seed-mean delta trong từng instance, rồi tổng hợp equally weighted across instances. Không pool mọi seed thành các independent dataset observations. Các partition của cùng instance hoặc nhiều bản copy dataset không tạo thêm cluster.
- Transfer: phân tích riêng với fixed source tree hashes; nhiều source trees/seed trên cùng target vẫn chung target cluster. Retraining vàtransfer không được gộp một effect size.
- Baseline deterministic: một score/instance được tái sử dụng trong seed-pairs với cây khác; không tính baseline có10 independent runs. Online epochs/candidate scores chỉ là đo lường latency/route bên trong run, không là mẫu độc lập cho J hay generalized significance.

## Summary và handling dữ liệu thiếu

Với mỗi method×instance×experiment×stage, báo n_expected,n_complete,n_feasible,n_invalid,n_timeout,n_missing trước score. J/distance/tardiness: mean,median,sampleSD(ddof1),min,max,Q1,Q3,IQR (quantile linear/type7,ghi version). n1 không có sampleSD. Bảng all-seed bắt buộc, không chỉ bestseed. Score summary conditional on feasible completion phải ghi rõ; method invalid không bị giấu khi chỉ giữ pair hoàn tất. Primary comparison báo cả completion/feasibility rate; không tự gán invalid một J tùy ý. Nếu bất cân xứng invalid lớn thì kết luận conditional J bị giới hạn, cần phân tích protocol failure riêng.

Time columns training/Validation/Test/offline/online latency phân tích riêng, gồm worker count,cache/resource. Đối chiếu J và components bằng Decimal từ receipt; tính thống kê/plots có thể float nhưng giữ raw strings. Test25 Instance9 không đi vào bảng independent hoặc CI generalization; chỉ có appendix exploratory.

## Paired effects và uncertainty

Cho GP−control: `delta = J_GP−J_control`, âm là GP tốt hơn. Báo mean/median delta (đơn vịJ), mean relative improvement `100*(J_control−J_GP)/J_control` khi denominator>0; denominator0 ghi NA, không cộng epsilon tùy ý. Win/tie/loss dùng Decimal delta với ngưỡng tie khóa trước1e-9 J; đây là quy tắc số học dự kiến, không ngưỡng thực tiễn. Báo additional complete-pair count vàunpaired exclusions.

Preliminary3 seed: chỉ descriptive stability và effect; không dùng CI/p-value để công bố superiority. Formal10 seed có thể báo paired-bootstrap95% CI mean delta **conditional trên từng dataset** với9999 resamples, RNG20261130, paired indices chung. CI này không chứng minh cross-instance generalization. SciPy hỗ trợ shared-index paired bootstrap và cảnh báo BCa có thể suy biến; không biến NaN CI thành0. [SciPy bootstrap documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html).

Across-instance uncertainty: resample instance clusters cùng toàn bộ paired method/seed records, tính lại per-instance means và equally weighted aggregate. Chỉ báo inferential cross-instance CI khi số cluster và sampling design đủ được đánh giá trước; với vài instance báo per-instance effects vàrange, nêu uncertainty chưa lượng hóa đáng tin. Đề xuất mục tiêu≥10 eligible instances cho formal cross-instance component nếu nguồn/budget cho phép; đây là planning target, không định luật đảm bảo coverage hoặcpower. Không dùng n_seed×n_instance như n independent clusters. Thay vì thêm seed vào cùng dataset để chữa thiếu cluster, cần thêm independent datasets.

Primary hypotheses nên khóa tối đa: proposedGP vs matchedRS vàproposedGP vs reference trên Test J; baseline là context. Nếu làm multiple hypothesis tests, đăng ký họ so sánh và Holm correction trước mở Test. Ưu tiên effect/CI, không chỉp. Paired standardized effect `mean(delta)/sampleSD(delta)` có thể báo bổ sung với định nghĩa rõ, NA nếuSD0; không thay effect thô/relative có ý nghĩa vận hành. Không dùng unpaired rank test cho cặp vốn matched.

## Biến động và tăng ngân sách

Sau3 seed, không chọn các seed tốt để chạy tiếp. Ưu tiên hoàn tất42–51 đồng đều cho tất cả methods, nếu budget đã dành đủ; kiểm variability bằngTrain/development để quyết định tiếp, tránh optional stopping theo independentTest. Nếu formal10seed còn broad intervals hoặc win/loss đảo chiều nhiều, đề xuất block52–61 cho toàn methods, đăng ký trước, kiểm power/precision mục tiêu từ pilot variance. Muốn thu hẹp uncertainty của mean về một nửa cần xấp xỉ4 lần sample size dưới giả định variance ổn định/independence; chỉ là planning approximation và không áp dụng để biến dependent dataset thành độc lập. Không có variance mới nên hiện không thể xác định sốseed tối ưu hoặc claim ổn định.

## Bảng và hình cần xuất khi có dữ liệu

1. All-seed table J/distance/tardiness vàcost; summary theoinstance/stage không gộp exploratory/independent.
2. Boxplot seed Test J từngmethod, facet từnginstance vàretrain/transfer; overlay mọi điểm(seed),baseline là một reference line nếu deterministic, không tạo box giả10 điểm.
3. Convergence curves Train best-so-far theoevaluation requests vàelapsed wall, median/IQR qua seed cùngmethod/instance; không dùng Test theo request để lựa chọn. Runtime curve cần actual elapsed; không cộng worker times.
4. Paired Test-J plot nối cùngseed trên cùnginstance; delta plot vàCI đúng cấp; forest plot per-instance effects khi đủcluster.

Chưa tạo các hình này vì không có observations. Không vẽ boxplot rỗng dưới nhãn kết quả chính thức hoặc dùng hai run khác workload để giả replication. Dữ liệu historical seed42 vẫn chỉ là historical evidence trong FINAL_RESEARCH_REPORT.md.
