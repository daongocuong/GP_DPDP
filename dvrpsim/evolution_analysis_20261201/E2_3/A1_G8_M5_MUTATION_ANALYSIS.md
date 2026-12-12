# A1 G8/M5 · Mutation sinh cây được chọn

Cha chính xác là **G7/M74**, hash **53867fdab0422574ddac03d3e905a63961331e27689b303af99f8b25e0a77509**. Crossover không được gọi. Mutation draw **0.055865665875340698** gọi Grow với depth tối đa 2 tại **0.0.1**. Lần thử đầu thay terminal **min_residual_capacity** bằng terminal **delta_tardiness_seconds**, với cây vẫn 23 nodes, depth 5. Không phải retry. Hai trạng thái trước/sau trong [hình AST](trees/A1_SELECTED_AST.svg).

## Công thức nguyên gốc

Cha G7/M74
~~~text
(((delta_tardiness_seconds * min_residual_capacity) - (new_order_slack_seconds + min_residual_capacity)) - ((new_order_slack_seconds + (0.783 - (delta_tardiness_seconds + delta_tardiness_seconds))) / (((delta_tardiness_seconds - delta_waiting_seconds) * min_residual_capacity) - delta_distance_km)))
~~~

Con G8/M5
~~~text
(((delta_tardiness_seconds * delta_tardiness_seconds) - (new_order_slack_seconds + min_residual_capacity)) - ((new_order_slack_seconds + (0.783 - (delta_tardiness_seconds + delta_tardiness_seconds))) / (((delta_tardiness_seconds - delta_waiting_seconds) * min_residual_capacity) - delta_distance_km)))
~~~

| Chỉ số | Cha | Con | Con trừ cha |
|---|---:|---:|---:|
| Train J | 74.360,41 | 42.994,75 | -31.365,66 |
| Distance (km) | 718,7 | 779,3 | 60,6 |
| Tardiness (giây) | 26.718,0 | 15.422,0 | -11.296,0 |

Train J giảm **31.365,66 (42,18%)** trên cùng Train55. Tardiness thấp hơn đủ bù phần distance tăng. [Receipt cha](../../../ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/53867fdab0422574ddac03d3e905a63961331e27689b303af99f8b25e0a77509/rollout_summary.json) · [Receipt con](../../../ablation_instance9_matrix_parallel/runs/w16/A1/rollouts/train/47747697604f5e583cdb8455bd46f83d98f581f31761b7b1cb8abe1220980aef/rollout_summary.json).

## Phả hệ của subtree được thay

Terminal bị thay bắt nguồn từ **G0/M26:1.0.0.1 → G1/M0:1.0.0.1 → G2/M15:1.0.0.1 → G3/M73:0.0.1 → G4/M21:0.0.1 → G5/M22:0.0.1 → G6/M67:0.0.1 → G7/M74:0.0.1**. Khi crossover đã nhận donor, đường truy ngược đi qua donor path thực tế. Khi nhánh không nằm trong phần thay, đường truy ngược về parent1. Terminal mới được tạo ở event G8/M5. [Chuỗi path subtree](trees/SELECTED_SUBTREE_PROVENANCE.json) · [DAG A1](lineage_graphs/A1_SELECTED_DAG.svg).

Cải thiện này đo trên Train55. Chưa có điểm Validation ghép cặp hoặc Test của cha trong hồ sơ phân tích E2.3.
