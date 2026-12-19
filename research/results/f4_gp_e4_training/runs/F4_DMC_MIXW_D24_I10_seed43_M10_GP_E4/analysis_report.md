# F4 hai cÃ¢y â€” Train75% instance 10

GP seed 43; Pop100; G0-G9; F4 fixed_units_v1.
Depth-matched crossover 0.80, mixed mutation 0.10, elitism 2, tournament 3, max depth 8, 511 nodes/tree.
75 original orders / 250 items; 5 vehicles; J distance divisor 5. Validation and Test25 not scored or used for selection.

Audit PASS. Train champion J=88964.01333333333333333333333; distance=778.4 km; delay=31971.0 s.
Winner S: hash=28c88bc580a05828d15c9eb1b387a0a304b138fcc172c570de0b85c216b3c603, nodes=7, depth=3, AST={"args":[{"feature":"max_old_tardiness_slots"},{"args":[{"args":[{"feature":"new_order_slack_seconds"},{"feature":"max_old_tardiness_slots"}],"op":"+"},{"feature":"max_old_push_slots"}],"op":"-"}],"op":"-"}
Winner R: hash=e4f390961d08fe788eaef273b22851d84baf47313a508a26f3a0d12afa49bcd9, nodes=7, depth=2, AST={"args":[{"args":[{"const":1.834},{"feature":"finish_extension_slots"}],"op":"*"},{"args":[{"feature":"remaining_work_slots"},{"const":-1.456}],"op":"-"}],"op":"+"}
