# F4 hai cÃ¢y â€” Train75% instance 10

GP seed 42; Pop100; G0-G9; F4 fixed_units_v1.
Depth-matched crossover 0.80, mixed mutation 0.10, elitism 2, tournament 3, max depth 8, 511 nodes/tree.
75 original orders / 250 items; 5 vehicles; J distance divisor 5. Validation and Test25 not scored or used for selection.

Audit PASS. Train champion J=97668.44888888888888888888889; distance=897.8 km; delay=35096.0 s.
Winner S: hash=04106874656ae26d369eea707b8dd7247ab2d8bc930e9079a2d03674d62ea921, nodes=7, depth=2, AST={"args":[{"args":[{"feature":"old_late_order_count"},{"feature":"delta_waiting_seconds"}],"op":"+"},{"args":[{"feature":"min_old_slack_slots"},{"feature":"old_late_order_count"}],"op":"-"}],"op":"+"}
Winner R: hash=21c366b3fd0d0148f82106a1218843a99705192295262c5f0a97e726afc1310e, nodes=15, depth=3, AST={"args":[{"args":[{"args":[{"feature":"route_stop_count"},{"feature":"finish_extension_slots"}],"op":"*"},{"args":[{"feature":"remaining_work_slots"},{"feature":"route_stop_count"}],"op":"*"}],"op":"+"},{"args":[{"args":[{"feature":"assigned_unfinished_order_count"},{"const":-0.649}],"op":"/"},{"args":[{"const":0.567},{"const":0.567}],"op":"/"}],"op":"-"}],"op":"-"}
