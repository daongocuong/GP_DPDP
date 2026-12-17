# ?o wall time rollout Train r06 ? 22/11/2026

OLD ???c gh?p theo SHA-256 c?a 20 file trong experiment_config.json r06: 15 file t? Git 029ea03, 5 file t? workspace c? ??ng hash r06. Git revision ghi trong r06 l? 0115fb4 nh?ng kh?ng ?? ?? kh?i ph?c to?n b? m?. NEW d?ng c?ng n?n OLD, ch? thay dpdp_feasibility.py, dpdp_insertion.py v? dpdp_schedule.py theo workspace hi?n t?i. M?i hash OLD v? c?c file NEW kh?ng ??i ?? ???c ki?m tra tr??c ?o. Hai checkout n?m ngo?i r06.

## C?y v? d? li?u

| C?y | ???ng d?n | SHA-256 file c?y | Hash canonical | Wall l?ch s? (s) |
|---|---|---|---|---:|
| slow | `D:\LA\dvrpsim\gp_runs\dpdp_100_orders_pop100_g10_seed42_r06\trees\evolved_g01_m33_9dbeaa48f7f8.json` | `5c15a6816b6c0d8923f6cd1b344e89d21536f0428ca2a75cf2e1d59ae901693d` | `9dbeaa48f7f8be926cbe20995c922ecad1cee51a54d7775cbe24cee5910a6462` | 53.243 |
| median | `D:\LA\dvrpsim\gp_runs\dpdp_100_orders_pop100_g10_seed42_r06\trees\evolved_g02_m47_949bb6043cbf.json` | `8a4c18ca6a2e3711bc329dc3ef2e2049f8df6b1192bc1cd28f8052f617b58dd0` | `949bb6043cbfc99418d71e4b23428e17a21929f7c461585e3c0d0bca26afc50c` | 4.046 |

Train r06 c? 55 ??n, 91 items. Trung v? 758 rollout m?i trong r06 l? 4,028 gi?y; c?y median ???c ch?n c? 4,046 gi?y l?ch s?.

## Thi?t l?p

Python 3.14.4, dvrpsim 0.0.1, simpy 4.1.2 tr?n Windows 11 (10.0.26200), Intel Core i5-12500H, 12 l?i/16 lu?ng, RAM 16 GB. ?nh ch?p t?i m?y sau ?o: CPU 39%, RAM kh? d?ng kho?ng 3,4 GiB; kh?ng c? chu?i ?o t?i trong t?ng l??t.

M?i l??t ch?y c?ng CLI GP V3, Train r06, seed 0, gi?i h?n runner 3600 gi?y, horizon 604800 gi?y, stage trace Train, decision trace v? simulation log m?c ??nh, feasibility profiling b?t, cProfile t?t. Wall time ?o b?ng `time.perf_counter()` b?n ngo?i subprocess; timeout ngo?i ti?n tr?nh b? ch?n b?i ng?n s?ch t?ng 900 gi?y v? kh?ng k?ch ho?t. M?i output l? th? m?c m?i, kh?ng d?ng cache rollout. C?c l??t ch?y tu?n t?; t?ng th?i gian ?o 164,722 gi?y.

## K?t qu? t?ng l??t

Insertion v? feasibility l? t?ng ??ng h? n?i b? c?a c?c decision, feasibility n?m trong insertion n?n kh?ng c?ng hai c?t.

| C?y | L??t | B?n | Wall rollout (s) | Insertion (s) | Feasibility (s) | Candidate | J | Tr?ng th?i |
|---|---:|---|---:|---:|---:|---:|---:|---|
| slow | 1 | OLD | 33.359 | 29.512 | 24.632 | 77571 | 28392962.24888888888888888889 | PASS |
| slow | 1 | NEW | 16.588 | 12.766 | 8.774 | 77571 | 28392962.24888888888888888889 | PASS |
| median | 1 | NEW | 2.198 | 0.896 | 0.436 | 3027 | 167255.74 | PASS |
| median | 1 | OLD | 2.269 | 0.969 | 0.493 | 3027 | 167255.74 | PASS |
| slow | 2 | NEW | 15.855 | 12.473 | 8.581 | 77571 | 28392962.24888888888888888889 | PASS |
| slow | 2 | OLD | 32.487 | 28.922 | 24.191 | 77571 | 28392962.24888888888888888889 | PASS |
| median | 2 | OLD | 2.317 | 1.029 | 0.529 | 3027 | 167255.74 | PASS |
| median | 2 | NEW | 2.144 | 0.845 | 0.404 | 3027 | 167255.74 | PASS |
| slow | 3 | OLD | 32.000 | 28.634 | 23.948 | 77571 | 28392962.24888888888888888889 | PASS |
| slow | 3 | NEW | 16.015 | 12.501 | 8.585 | 77571 | 28392962.24888888888888888889 | PASS |
| median | 3 | NEW | 2.182 | 0.881 | 0.426 | 3027 | 167255.74 | PASS |
| median | 3 | OLD | 2.428 | 1.072 | 0.544 | 3027 | 167255.74 | PASS |

| C?y | Median OLD (s) | Median NEW (s) | Nhanh h?n |
|---|---:|---:|---:|
| slow | 32.487 | 16.015 | 2.029? |
| median | 2.317 | 2.182 | 1.062? |

## T??ng ???ng v? gi?i h?n

S?u c?p ??u ho?n t?t 55 ??n, 91 items v? replay ??c l?p PASS ? c? 12 l??t. M?i c?p c? c?ng s? decision v? candidate (slow: 549/77571; median: 129/3027), c?ng candidate ???c ch?n t?i t?ng decision, trace chu?n h?a, terminal state/tuy?n cu?i, distance, tardiness v? J. Scorer ??c l?p tr?ng result ? c? 12 l??t. Khi so trace, b? th?i gian wall, timestamp v? ???ng d?n output; simulation time v? n?i dung quy?t ??nh v?n ???c gi?.

K?t qu? n?y l? t?c ?? rollout ho?n ch?nh cho ??ng hai c?y ?? ch?n. H? s? 2,93? tr?n 6 snapshot l? ph?p ?o kh?c v? kh?ng ???c g?p v?o ??y. Hai c?y v? 3 l?n m?i b?n ch?a ?? ??i di?n cho ph?n ph?i 100 c?y qua nhi?u th? h?, overhead evaluator/cache/audit/training, thay ??i t?i m?y ho?c s? l?n rollout th?c t?; kh?ng th? suy ra th?i gian to?n Pop100 b?ng c?ch nh?n c?c median n?y.
