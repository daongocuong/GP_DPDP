# 4. Routing và sequencing

Gọi \(\mathcal V\) là đội xe theo ID chuỗi, \(\mathcal O_t=\{o:r_o\le t\}\) là các đơn đã release và \(\mathcal G_t\) là danh sách nhóm canonical từ tập này. Một nhóm \(g=(I_g,P_g,D_g,e_g,r_g)\) mang item IDs, pickup/delivery factory, due và release. Trạng thái \(s_t=(t,\mathcal O_t,\mathcal V,Q,A,H)\) gồm future routes \(Q=(Q_v)_v\), admitted items \(A\), và current visit, tải, khóa destination/ETA, dock và mạng OD ký hiệu gộp \(H\). Current visit tồn tại ngoài \(Q_v\).

Các nhóm được sắp theo earliest due date (EDD), hòa theo release rồi original ID. Trong mỗi đơn gốc, item sort theo quantity giảm dần, hòa theo item ID, rồi next-fit theo capacity fleet đồng nhất. Mỗi group đã admitted toàn bộ được bỏ qua; giao của group với \(A\) khác rỗng nhưng chưa đủ là lỗi. Pickup dùng danh sách item gốc của nhóm, delivery đảo ngược danh sách. Mỗi hành động thử hai visit riêng, kể cả khi trùng factory.

Với \(m_v=|Q_v|\), \(s_v=1\) khi có announced destination, ngược lại 0. Miền \(p\in\{s_v,\ldots,m_v\}\) và \(d\in\{p+1,\ldots,m_v+1\}\), chỉ số từ 0, \(d\) đo sau khi chèn pickup. Số vị trí lý thuyết của xe:
\[
 n_v(g)=\sum_{p=s_v}^{m_v}(m_v+1-p)
       =\frac{(m_v-s_v+1)(m_v-s_v+2)}{2}.
\]
Tập khả thi \(\mathcal F_g(s_t)=\{(v,p,d): (v,p,d)\in\bigcup_{v\in\mathcal V}\{v\}\times\mathcal I_v,\;\operatorname{Valid}(\operatorname{Insert}(Q,g,v,p,d),A\cup I_g,H)\}\), với \(\mathcal I_v\) chỉ gồm cặp chỉ số nói trên (phụ thuộc \(p\)). Chọn
\[
 a^*=\operatorname*{arg\,min}_{(v,p,d)\in\mathcal F_g(s_t)}
       \big(f_T(x(v,p,d)),\ \mathrm{ID}(v),\ p,\ d\big).
\]
So lexicographic đúng score float, chuỗi ID và số nguyên. Không có epsilon tie. Mỗi winner cập nhật \(Q,A\) và baseline forecast cho nhóm sau. Tập rỗng defer, không tạo action tự nguyện bỏ đơn.

Routing ở đây gồm gán nhóm vào phương tiện; sequencing gồm vị trí tương đối của pickup/delivery mới trong route. Một score \(f_T\) định hướng đồng thời cả hai. EDD, next-fit, OD, enumeration, LIFO và publication là cố định. Cây không sắp lại thứ tự các visit cũ hoặc chọn factory cho item. Độ phức tạp đếm chỉ số là \(O(\sum_v m_v^2+|\mathcal V|)\) cho mỗi nhóm. Chi phí thực gồm sao chép route, feasibility whole-fleet, forecast heap và đọc cả cây \(O(n(T))\) trên từng feasible candidate. Số cặp không phải độ phức tạp của toàn rollout.

~~~text
route_epoch(model, tree):
  state ← observe(model orders actually released, fleet, current, future, dock)
  plans, admitted ← state.plans, items_in_plans_or_onboard_or_delivered
  require valid(plans, admitted)
  before ← forecast_metrics(plans, admitted)
  for g in EDD_release_ID(next_fit_groups(state.orders)):
    if g ⊆ admitted: continue
    require g ∩ admitted = ∅
    best ← none
    for v in sorted vehicle IDs:
      for p in mutable_pickup_positions(v):
        for d after p in route with pickup:
          trial ← insert_pair(plans, v, p, d, pickup(g), reversed_delivery(g))
          if trial fails at fixed prefix before delivery on v:
            count this failure and account for later d with same failing prefix
            break
          if trial infeasible: continue
          after ← forecast_metrics(trial, admitted ∪ g)
          x ← terminals(before, after, trial, g, v)
          best ← minimum by (tree(x), v, p, d)
    if best exists:
      plans, before, admitted ← best.plan, best.metrics, admitted ∪ g
    else: keep g pending for the next epoch
  require valid(plans, admitted)
  return final future visits and newly accepted item statuses
~~~

Nguồn `NEW/dpdp_insertion.py:37–67,85–204,245–420`, `NEW/dpdp_feasibility.py:98–277` và `NEW/run_dpdp_insertion.py:80–94,153–205`.

## Hình minh họa

- [T1: ba phương án chèn đã kiểm hash](../figures/routing/t1_candidates.svg) ([PDF](../figures/routing/t1_candidates.pdf), [PNG](../figures/routing/t1_candidates.png)). Cùng snapshot; số loại là aggregate.
- [Pair Insertion trên tuyến thật trước và sau](../figures/routing/t1_pair_insertion.svg) ([PDF](../figures/routing/t1_pair_insertion.pdf), [PNG](../figures/routing/t1_pair_insertion.png)). Ví dụ thật V_1 và route hash trùng.
- [V_1 giữ destination đã công bố](../figures/constraints/locked_destination.svg) ([PDF](../figures/constraints/locked_destination.pdf), [PNG](../figures/constraints/locked_destination.png)). p=0 minh họa ngoài miền enumeration, không phải candidate reject quan sát.
