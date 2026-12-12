# Routing và sequencing

GP dùng một cây xếp hạng trên từng candidate (xe, vị trí pickup, vị trí delivery). Vì khóa argmin chứa cả ba, cây tác động đồng thời vehicle assignment và vị trí nhóm mới so với các visit đã có. Nó không có hai đầu ra độc lập, không chọn nhà máy pickup/delivery, không sắp lại thứ tự nhóm EDD hay thứ tự item bên trong nhóm. Simulator thực thi đường đã công bố, xử lý lịch và dock. `dpdp_insertion.py:37–67 split_observed_orders, :245–311 extract_features/candidates, :325–420 InsertionPolicy.decide` và `dpdp_gp.py:146 TreeRanker.__call__` trong NEW.

| Quyết định | Chủ thể |
|---|---|
| Nhóm theo original ID; sớm hạn trước, hòa theo release rồi ID | Heuristic `split_observed_orders:37–67` |
| Sort item theo quantity giảm dần, hòa ID, next-fit với capacity xe đầu trong fleet đồng nhất | Heuristic; item không chia nhỏ, nhất quán OD/due/release |
| Tập xe và insertion pairs | Heuristic `candidates:254–311` xét mọi xe sorted lexicographic |
| Chọn xe và thứ tự tương đối của pickup/delivery mới | Cây xếp score, policy lấy argmin lexicographic |
| Neo current, destination/ETA; giữ thứ tự tương đối visit cũ | Generator và guard |
| Travel, LIFO vật lý, thứ tự dock, service, cập nhật delivery timestamp | Simulator `DPDPVehicle` và `Vehicle` |

### Thuật toán

```text
snapshot := observe(đơn đã release, fleet, kế hoạch hiện tại)
A := delivered ∪ carrying ∪ item xuất hiện trong plans
validate(plans, A); baseline := forecast_metrics(plans,A)
for group in EDD/release/ID, tiếp đến group next-fit:
    if toàn bộ group đã admitted: continue
    if chỉ một phần admitted: invalid
    for v in sorted(fleet):
        Q := future(plans[v]); m := len(Q)
        s := 1 nếu destination đã thông báo, ngược lại 0
        for p = s,...,m:
            P := Q[:p] + pickup + Q[p:]
            for d = p+1,...,m+1:
                thử P[:d] + delivery + P[d:] trên xe v
                delivery item list là reverse(pickup item list)
                kiểm khả thi whole-fleet với A ∪ group
                nếu fail LIFO/capacity của đúng xe ở future_index < d:
                    bỏ các d tiếp theo cho cùng p đã có prefix lỗi
                nếu feasible: forecast, tính x, so (GP(x),v,p,d)
    nếu có winner: plans và baseline := winner, A := A ∪ group
    nếu không: defer; giữ order mở để thử epoch sau
validate(plans,A); trả future visits và status accepted cần thiết
```

Với `r_v=m_v−s_v+1`, số slot lý thuyết của xe là `r_v(r_v+1)/2`. Sau trial feasibility, chọn `argmin_{(v,p,d)∈F_g}(f_tree(x),v,p,d)`. Python tuple so ID dạng chuỗi, rồi pickup/delivery index tăng. Đồng score chính xác theo float dùng tie key, không ngưỡng epsilon tie. Epsilon chỉ thuộc phép chia GP. Những lần skip prefix vẫn tăng examined/rejected. Pickup và delivery là visit riêng kể cả cùng factory; hai lần visit vẫn tính docking. GP có defer khi thiếu candidate, không có hành động reject hay defer do GP tự chấm. Partial assignment của một nhóm canonical làm lỗi. `dpdp_insertion.py:262–311, :325–411`.

Contract v3 phân biệt pending, tentative, committed, delivered. Nó cho phép dịch chuyển công việc unpicked theo policy phù hợp nếu vẫn thỏa các invariant, nhưng GP insertion hiện giữ assignment và thứ tự visit cũ. Khóa current service, destination nhà máy/ETA và hàng đã cam kết không thể bị bỏ. `dpdp_contract.py:44 plans_from_raw, ExecutionCommitment.record:94–158`; `dpdp_feasibility.py:119–277 _validate`. Công việc được accept sau khi ghép tuyến, còn việc thực thi và cập nhật stack thuộc simulator.
