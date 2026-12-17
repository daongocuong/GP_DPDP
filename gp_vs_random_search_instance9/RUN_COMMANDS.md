# Tái lập phần chuẩn bị

Đã thực hiện:

```powershell
python D:\LA\gp_vs_random_search_instance9\random_search.py prepare
python D:\LA\gp_vs_random_search_instance9\random_search.py sample --additional 12
```

Hai lệnh chỉ dùng Python standard library, kiểm hash và lưu cây, không import trainer/evaluator hoặc chạy rollout. RANDOM_SEARCH_CONFIG.json được tạo trước sampler pilot và giữ nguyên; nếu khác cấu hình sẽ dừng. Source và data hash phải khớp trước tạo candidate.

Sinh đủ900 cây bổ sung (chỉ lấy mẫu, không fitness):

```powershell
python D:\LA\gp_vs_random_search_instance9\random_search.py sample --additional 900
```

Tạo lại từ cùng seed cho cùng prefix:12 cây pilot phải khớp exact byte JSON khi sinh900. Không loại cây trùng để tìm đủ900 distinct: số request mới là900, không nhất thiết900 rollout. Không được tune generator sau xem fitness/Test. Bảng SAMPLER_REQUESTS_900.csv là inventory bổ sung, không ghi đè các score đã có; hợp nhất theo request/hash với receipt trước evaluation.

Chưa có lệnh đánh giá được phép chạy trong campaign này: trainer idle chưa xác minh, evaluator gates và reuse chưa đạt, source campaign/runtime chưa đóng băng. Không dùng historical resume CLI để thực hiện Random Search. Bộ sampler là phần đã triển khai; evaluation driver vẫn pending, không giả script hiện tại có khả năng rollout/resume đã kiểm chứng.

Sau khi đạt gates, driver mới phải dùng một evaluator duy nhất theo config, seed0, Train75, Test25, same feasibility/J. Pilot1 worker trên request101–102, giữ cùng request/hash và không retry hợp lệ. Publish kết quả/coordinator checkpoint atomic với full config/source/data/tree fingerprint và RNG/request cursor. Khi source hoặc hash lệch dừng, không silently đổi evaluator.

Nhập measured event receipts vào EVALUATION_EVENTS.csv sau validation; các cột elapsed_wall_seconds là thời gian thực từ đầu search, không cộng worker wall hoặc CPU time. Chỉ plot sau khi có evidence:

```powershell
python D:\LA\gp_vs_random_search_instance9\plot_results.py
```

Script plot từ chối vẽ khi chưa có measured event. Nó không tự thu thập/giả lập fitness. So wall time chỉ hợp lệ khi có đầy đủ thời gian G0 prefix và cùng worker/runtime/cache policy hoặc công bố rõ khác biệt. Không dùng prefix thời gian0 cho G0 cache như thể tìm được100 cây miễn phí.
