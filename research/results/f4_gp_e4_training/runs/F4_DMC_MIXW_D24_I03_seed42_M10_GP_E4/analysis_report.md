# F4 hai cÃ¢y â€” Train75% instance 3

GP seed 42; Pop100; G0-G9; F4 fixed_units_v1.
Depth-matched crossover 0.80, mixed mutation 0.10, elitism 2, tournament 3, max depth 8, 511 nodes/tree.
37 original orders / 58 items; 5 vehicles; J distance divisor 5. Validation and Test25 not scored or used for selection.

Audit PASS. Train champion J=62.82; distance=314.1 km; delay=0 s.
Winner S: hash=c4db7a3f72a6950c502f901a7c1b865649becff105f53cb91bed59b1042a6f84, nodes=1, depth=0, AST={"feature":"min_residual_capacity"}
Winner R: hash=530a23520fd15fa8edf0ce1b1ed8f2cd5c8c003dc1ddabc9274f3d501adbc7fe, nodes=9, depth=4, AST={"args":[{"feature":"finish_extension_slots"},{"args":[{"args":[{"args":[{"const":0.152},{"feature":"delta_tardiness_seconds"}],"op":"*"},{"const":-0.062}],"op":"/"},{"feature":"assigned_unfinished_order_count"}],"op":"*"}],"op":"/"}
