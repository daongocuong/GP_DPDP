# 6. Toán tử trên tuyến và trên cây

**Pair insertion.** Input là \((Q,g,v,p,d)\) với nhóm pending, đúng mutable suffix và \(p<d\) theo route sau pickup. Output là bản sao plan thay riêng \(Q_v\) bằng
\[
 Q_v[0:p]\circ[P_g]\circ Q_v[p:d-1]\circ[D_g]\circ Q_v[d-1:m_v].
\]
Giữ thứ tự tương đối của mọi visit sẵn có; khóa prefix và ETA, có visit pickup và delivery riêng. Validity đi trước forecast và ranking. Trong NEW, nếu với cùng \(p\), validation báo một vi phạm capacity/LIFO ở cùng xe tại future index \(i<d\), mọi phép dời \(d\) về sau vẫn có prefix vi phạm đó. Lỗi tại chính \(d\) không đủ để prune. Công thức số cặp và chi phí xét toàn đội đã nêu ở mục 4. Không gian mà policy tiếp cận được hẹp hơn toàn bộ DPDP route space vì giữ thứ tự, grouping và assignment cũ; nhóm được xét greedily. Pair insertion được thực hiện khi rollout, độc lập với phép thay subtree khi training. Swap, relocate, exchange và 2-opt không nằm trong policy GP hiện tại.

**Evolutionary operators.** Population được sắp \((J,n,\mathrm{canon})\), chỉ valid. Tournament lấy 3 vị trí có hoàn lại, chọn min khóa. Elite sao chép 1 cá thể tốt nhất. Với offspring, rút \(u_c\), nếu \(u_c<0.8\) chọn donor bằng tournament riêng rồi lấy path rải đều trên node của mỗi AST, gồm root, để thay subtree recipient bằng donor. Với \(u_m<0.3\) rút sau crossover, chọn path trên cây đầu vào của mutation, thay bằng Grow subtree với target không quá \(\min(2,d_\max-\mathrm{len}(p))\). Mỗi operator thử tối đa 10 lần, validate depth/node và schema sau thay; fallback về cây đầu vào của operator khi hết attempt. Copy parent1 khi cả hai phép thử false là reproduction. Accepted attempt có thể giữ nguyên hash; giữ duplicate population positions, cache theo context và hash. Dừng sau G9, không áp early stopping dựa trên J.

Nguồn `NEW/dpdp_insertion.py:254–311,325–420`, `NEW/dpdp_gp.py:186–272` và `NEW/gp_dpdp_100_pop100_runner.py:609–667`.

### Hai event có lineage thật

- A1 G0/M96 recipient path `1.0` nhận donor subtree tại G0/M23 path `0.0`, cho G1/M1 ở attempt 1 hợp lệ. Recipient `pdiv((D + D), (C - D))`, donor `((S - (pdiv(D, T) - (C - C))) * pdiv((pdiv(W, T) * T), W))`, offspring `pdiv((D + D), (S - D))`. SHA-256 của con `1f77f23f9739d8b972b1ff99be354605ba470fd564c3bd1049d0cf8098ca03e9`.
- A1 G7/M74→G8/M5 mutation-only tại `0.0.1` thay C bằng T. Không đổi nhánh phải của root, depth 5 và 23 nodes ở cả hai cây.

Nguồn `dvrpsim\evolution_analysis_20261201\E2_3/OPERATOR_ATTEMPTS.jsonl.gz`, `dvrpsim\evolution_analysis_20261201\E2_3/RECONSTRUCTED_LINEAGE.csv` và các AST gốc.

## Hình minh họa

- [Pair Insertion trên tuyến thật trước và sau](../figures/routing/t1_pair_insertion.svg) ([PDF](../figures/routing/t1_pair_insertion.pdf), [PNG](../figures/routing/t1_pair_insertion.png)). Ví dụ thật V_1 và route hash trùng.
- [Crossover thực tế A1 G1/M1](../figures/operators/crossover.svg) ([PDF](../figures/operators/crossover.pdf), [PNG](../figures/operators/crossover.png)). AST và replacement được kiểm hash.
- [Mutation thật tại path 0.0.1](../figures/operators/mutation.svg) ([PDF](../figures/operators/mutation.pdf), [PNG](../figures/operators/mutation.png)). Thay đúng một leaf; AST đầy đủ trong cây so sánh.
- [So sánh hai AST và terminal mutation](../figures/trees/a1_mutation_compare.svg) ([PDF](../figures/trees/a1_mutation_compare.pdf), [PNG](../figures/trees/a1_mutation_compare.png)). AST thực tế; chỉ một lá khác.
