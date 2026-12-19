# F4 hai cÃ¢y â€” Train75% instance 10

GP seed 46; Pop100; G0-G9; F4 fixed_units_v1.
Depth-matched crossover 0.80, mixed mutation 0.10, elitism 2, tournament 3, max depth 8, 511 nodes/tree.
75 original orders / 250 items; 5 vehicles; J distance divisor 5. Validation and Test25 not scored or used for selection.

Audit PASS. Train champion J=95854.46444444444444444444444; distance=800.1 km; delay=34450.0 s.
Winner S: hash=1037c002e58573c2509cd016eff899acf37f2a1b4a5ceddd2856e5710dcda382, nodes=1, depth=0, AST={"feature":"delta_waiting_seconds"}
Winner R: hash=a7433bacfdc16faf9776376d841c452836defd0b7ea57ffaa4a7eb5050002902, nodes=5, depth=2, AST={"args":[{"feature":"finish_extension_slots"},{"args":[{"feature":"route_stop_count"},{"feature":"remaining_work_slots"}],"op":"*"}],"op":"+"}
