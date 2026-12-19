# F4 hai cÃ¢y â€” Train75% instance 3

GP seed 43; Pop100; G0-G9; F4 fixed_units_v1.
Depth-matched crossover 0.80, mixed mutation 0.10, elitism 2, tournament 3, max depth 8, 511 nodes/tree.
37 original orders / 58 items; 5 vehicles; J distance divisor 5. Validation and Test25 not scored or used for selection.

Audit PASS. Train champion J=62.94; distance=314.7 km; delay=0 s.
Winner S: hash=0552e2666402baa149343b0e6790a7832584a512905f7ba095841b494eb0c5f3, nodes=17, depth=4, AST={"args":[{"feature":"tight_old_fraction"},{"args":[{"args":[{"args":[{"const":1.665},{"feature":"min_residual_capacity"}],"op":"*"},{"args":[{"feature":"new_order_slack_seconds"},{"feature":"min_old_slack_slots"}],"op":"*"}],"op":"+"},{"args":[{"args":[{"feature":"min_old_slack_slots"},{"feature":"old_late_order_count"}],"op":"/"},{"args":[{"const":1.665},{"feature":"max_old_tardiness_slots"}],"op":"*"}],"op":"+"}],"op":"/"}],"op":"/"}
Winner R: hash=f30c9cc57e855622233164e252d696a080fae3d5822c1bf2f136087542eed3c7, nodes=7, depth=2, AST={"args":[{"args":[{"feature":"finish_extension_slots"},{"feature":"delta_distance_km"}],"op":"*"},{"args":[{"feature":"min_residual_capacity"},{"feature":"min_residual_capacity"}],"op":"+"}],"op":"-"}
