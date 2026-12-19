# F4 hai cÃ¢y â€” Train75% instance 10

GP seed 44; Pop100; G0-G9; F4 fixed_units_v1.
Depth-matched crossover 0.80, mixed mutation 0.10, elitism 2, tournament 3, max depth 8, 511 nodes/tree.
75 original orders / 250 items; 5 vehicles; J distance divisor 5. Validation and Test25 not scored or used for selection.

Audit PASS. Train champion J=82419.32888888888888888888889; distance=902.2 km; delay=29606.0 s.
Winner S: hash=ea55b04af35cdf2d292fe1a686897e7e080eefef100dad0ab63f1adf0e2796a6, nodes=1, depth=0, AST={"feature":"delta_distance_km"}
Winner R: hash=f427070d35aa244b87e1eda7f2c7676104a756fdb95c513c1dd3cbc24b147fe8, nodes=7, depth=2, AST={"args":[{"args":[{"feature":"route_stop_count"},{"feature":"remaining_work_slots"}],"op":"*"},{"args":[{"const":0.254},{"feature":"route_stop_count"}],"op":"+"}],"op":"+"}
