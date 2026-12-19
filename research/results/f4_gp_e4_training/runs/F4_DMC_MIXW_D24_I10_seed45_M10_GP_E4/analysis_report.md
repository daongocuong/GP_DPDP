# F4 hai cÃ¢y â€” Train75% instance 10

GP seed 45; Pop100; G0-G9; F4 fixed_units_v1.
Depth-matched crossover 0.80, mixed mutation 0.10, elitism 2, tournament 3, max depth 8, 511 nodes/tree.
75 original orders / 250 items; 5 vehicles; J distance divisor 5. Validation and Test25 not scored or used for selection.

Audit PASS. Train champion J=88267.01555555555555555555556; distance=807.3 km; delay=31718.0 s.
Winner S: hash=a3bb22d6d2793b3e87daaa94daa49d1311425ae57ecf083fab636304d5a197f2, nodes=5, depth=2, AST={"args":[{"args":[{"feature":"tight_old_fraction"},{"feature":"delta_distance_km"}],"op":"*"},{"feature":"old_late_order_count"}],"op":"+"}
Winner R: hash=692e09c8162c1865682aa6d7f52e88726bed7743a4bad13284a3744724b7bedd, nodes=7, depth=2, AST={"args":[{"args":[{"feature":"delta_waiting_seconds"},{"feature":"finish_extension_slots"}],"op":"+"},{"args":[{"feature":"min_residual_capacity"},{"feature":"remaining_work_slots"}],"op":"+"}],"op":"*"}
