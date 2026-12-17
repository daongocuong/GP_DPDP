> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# 1. Khung phương pháp

Nghiên cứu xét dynamic pickup and delivery problem (DPDP) với đơn xuất hiện theo thời gian, đội xe đồng nhất, ràng buộc LIFO và số cổng dock hữu hạn. Mục tiêu là tìm một luật ưu tiên có thể áp dụng lặp lại ở mỗi decision epoch. Genetic Programming (GP) tìm cây biểu thức của luật đó. Bộ sinh candidate và simulator chuyển hệ quả của luật thành tuyến đường thực hiện và giá trị mục tiêu.

**Testing/deployment.** Một AST đã khóa giữ nguyên trong rollout. Trong nghiên cứu, Test25 lấy một J sau khi mọi item được giao và audit PASS. Khi triển khai cơ chế quyết định, chỉ cần layer policy và simulator/executor của decision loop. Việc học và chọn cây diễn ra trước khi truy cập Test. Test25 lưu hiện tại là dữ liệu chẩn đoán đã được quan sát.

Ở mức epoch, hệ thống quan sát trạng thái, xử lý lần lượt các nhóm eligible, chỉ chấm candidate khả thi, công bố kế hoạch, sau đó để simulator thực hiện travel/dock/service. Ở mức generation, fitness từ từng rollout đưa vào selection, elitism, crossover và mutation. Crossover và mutation là hai phép thử lần lượt trên cùng slot; con của crossover trở thành đầu vào của mutation nếu phép thử sau thành công. Ba vòng điều khiển có phạm vi khác nhau gồm nhóm trong epoch, các epoch trong rollout, và các generation của trainer.

Nguồn runtime `NEW/gp_dpdp_100_pop100_train75_runner.py:215–289,697–785,863–1068`, `NEW/gp_dpdp_100_feasibility.py:122–154,205–235,495–563,601–728` và `ablation_instance9_matrix_parallel/SOURCE_RUNTIME_IDENTITY.json`.

## Hình minh họa

- [Overall Framework](../figures/framework/overall.svg) ([PDF](../figures/framework/overall.pdf), [PNG](../figures/framework/overall.png)). Instance 9 NEW matrix.
- [Fitness Evaluation Framework](../figures/framework/fitness_loop.svg) ([PDF](../figures/framework/fitness_loop.pdf), [PNG](../figures/framework/fitness_loop.png)). Implementation NEW.
- [GP Evolution Framework](../figures/framework/gp_evolution.svg) ([PDF](../figures/framework/gp_evolution.pdf), [PNG](../figures/framework/gp_evolution.png)). Implementation NEW.
- [Quan hệ GP search space và DPDP solution space](../figures/framework/search_spaces.svg) ([PDF](../figures/framework/search_spaces.pdf), [PNG](../figures/framework/search_spaces.png)). Implementation NEW.
