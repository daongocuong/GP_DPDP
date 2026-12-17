# Instance9 ablation: Train size x maximum depth (2x2)

The original design included two additional node-cap controls, which were executed and removed from the main study by user decision on2026-12-03. Their exclusive artifacts were removed; retained experimental results have not been changed.

| Run | Train | Depth cap | Theoretical nodes | Actual historical node cap | Test J | Distance km | Tardiness s | Selected depth/nodes |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| A1 | 55 | 5 | 63 | 63 | 72.72000000 | 363.6 | 0 | 5/23 |
| A2 | 75 | 5 | 63 | 63 | 7049.96444444 | 402.6 | 2509.0 | 5/27 |
| C1 | 55 | 8 | 511 | None | 4057.89777778 | 400.6 | 1432.0 | 5/31 |
| C2 | 75 | 8 | 511 | None | 14151.75777778 | 369.9 | 5068.0 | 7/19 |

All primitives are binary, root depth0: Nmax=2^(depth+1)-1. Thus63 at depth5 is redundant structurally, whereas depth8 permits511 nodes. The actual A1/A2 cap63 remains in locked configurations. There is no independent maximum-nodes treatment in this design.

## Contrasts from raw Decimal scores

- Train size, depth5: A1 to A2, Test J increases by 6977.244444444444444444444444.
- Train size, depth8: C1 to C2, Test J increases by 10093.86000000000000000000000.
- Depth, Train55: A1 to C1, Test J increases by 3985.177777777777777777777778.
- Depth, Train75: A2 to C2, Test J increases by 7101.793333333333333333333336.

Descriptive interaction: (C2-C1)-(A2-A1)=3116.615555555555555555555556.

In this seed, increasing Train size and increasing permitted depth both worsen Test performance. Tardiness dominates these Test gaps. This does not show that Train55 or depth5 always wins across instances. Raw Train J across55/75 is not comparable.

## Evolution

- A1: G0 best 80939.26222222222222222222222 to best-so-far 42994.74888888888888888888889; relative improvement 46.88%.
- A2: G0 best 451684.8733333333333333333333 to best-so-far 347821.1666666666666666666667; relative improvement 22.99%.
- C1: G0 best 80939.26222222222222222222222 to best-so-far 51594.55555555555555555555556; relative improvement 36.26%.
- C2: G0 best 451684.8733333333333333333333 to best-so-far 340793.5711111111111111111111; relative improvement 24.55%.

Only GP seed42 and repeatedly observed exploratory Test25 were used. These data do not establish multi-seed stability or independent generalization. Baseline Test J32.82 remains lower than every GP Test result. C2 is HISTORICAL_REUSE from r05; its elapsed time is not a paired runtime benchmark. Checkpoint elapsed contains resumed execution/Test stages, not pure training time. Three new runs provide3000 requests plus1000 historical C2 requests; cache means actual rollouts differ.

Figures are in figures_2x2, each PNG/SVG/PDF; four selected ASTs are rendered separately with preserved experiment IDs.
