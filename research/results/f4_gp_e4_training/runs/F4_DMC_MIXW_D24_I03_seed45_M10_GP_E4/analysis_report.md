# F4 hai cÃ¢y â€” Train75% instance 3

GP seed 45; Pop100; G0-G9; F4 fixed_units_v1.
Depth-matched crossover 0.80, mixed mutation 0.10, elitism 2, tournament 3, max depth 8, 511 nodes/tree.
37 original orders / 58 items; 5 vehicles; J distance divisor 5. Validation and Test25 not scored or used for selection.

Audit PASS. Train champion J=61.68; distance=308.4 km; delay=0 s.
Winner S: hash=5392bdebb6d85bbceaa8cebad073531846defe922fc1799682a9fbd922a4b04d, nodes=15, depth=3, AST={"args":[{"args":[{"args":[{"feature":"delta_tardiness_seconds"},{"feature":"old_push_slots"}],"op":"*"},{"args":[{"feature":"delta_distance_km"},{"feature":"delta_waiting_seconds"}],"op":"-"}],"op":"+"},{"args":[{"args":[{"feature":"delta_waiting_seconds"},{"feature":"tight_old_fraction"}],"op":"*"},{"args":[{"feature":"max_old_push_slots"},{"const":-0.115}],"op":"-"}],"op":"*"}],"op":"+"}
Winner R: hash=0e1f96a752ac5d60ca1a5bc7d081e55556165ce040879228de93f64fbd9274e2, nodes=7, depth=2, AST={"args":[{"args":[{"feature":"delta_distance_km"},{"feature":"delta_tardiness_seconds"}],"op":"-"},{"args":[{"feature":"delta_distance_km"},{"feature":"min_residual_capacity"}],"op":"-"}],"op":"+"}
