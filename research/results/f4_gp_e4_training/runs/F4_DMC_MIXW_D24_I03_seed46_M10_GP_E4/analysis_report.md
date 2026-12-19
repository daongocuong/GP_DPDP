# F4 hai cÃ¢y â€” Train75% instance 3

GP seed 46; Pop100; G0-G9; F4 fixed_units_v1.
Depth-matched crossover 0.80, mixed mutation 0.10, elitism 2, tournament 3, max depth 8, 511 nodes/tree.
37 original orders / 58 items; 5 vehicles; J distance divisor 5. Validation and Test25 not scored or used for selection.

Audit PASS. Train champion J=62.08; distance=310.4 km; delay=0 s.
Winner S: hash=144903176c4998c1bc49b90bc2cd702ef48bdd4d1e93cbdc92fe8ebee198c018, nodes=17, depth=4, AST={"args":[{"args":[{"const":-1.003},{"args":[{"args":[{"feature":"mean_old_positive_slack_slots"},{"feature":"old_late_order_count"}],"op":"*"},{"feature":"old_late_order_count"}],"op":"+"}],"op":"/"},{"args":[{"args":[{"args":[{"feature":"delta_distance_km"},{"const":0.255}],"op":"*"},{"args":[{"feature":"tight_old_fraction"},{"feature":"buffer_loss_slots"}],"op":"/"}],"op":"*"},{"feature":"new_order_slack_seconds"}],"op":"/"}],"op":"+"}
Winner R: hash=c1c706e02c7c7ff9d36bb991fd49e5fbb8d495ab9f2407319fdb4b9549b414db, nodes=7, depth=2, AST={"args":[{"args":[{"feature":"finish_extension_slots"},{"feature":"delta_waiting_seconds"}],"op":"+"},{"args":[{"feature":"finish_extension_slots"},{"feature":"assigned_unfinished_order_count"}],"op":"+"}],"op":"*"}
