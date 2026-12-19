# F4 hai cÃ¢y â€” Train75% instance 3

GP seed 44; Pop100; G0-G9; F4 fixed_units_v1.
Depth-matched crossover 0.80, mixed mutation 0.10, elitism 2, tournament 3, max depth 8, 511 nodes/tree.
37 original orders / 58 items; 5 vehicles; J distance divisor 5. Validation and Test25 not scored or used for selection.

Audit PASS. Train champion J=62.1; distance=310.5 km; delay=0 s.
Winner S: hash=68f5fbff76dbf2b9ffc968098776c6d5985333a9d5bdb4d24177759acd3b53c2, nodes=3, depth=1, AST={"args":[{"feature":"delta_distance_km"},{"feature":"min_old_slack_slots"}],"op":"*"}
Winner R: hash=b26160338113388a1fcec4fe1fe3474cc790cdca69ea7fb69119cad7636a27fb, nodes=7, depth=2, AST={"args":[{"args":[{"feature":"delta_distance_km"},{"feature":"delta_distance_km"}],"op":"+"},{"args":[{"feature":"min_residual_capacity"},{"feature":"delta_distance_km"}],"op":"-"}],"op":"-"}
