# Optimization changes

## Implemented for recovery

- Changed the I49 seed 44 per-rollout timeout from 7,200 seconds to `null`; the runtime protocol records `progress monitoring and stall diagnostics; no hard rollout timeout`.
- Added progress snapshots and an external 30-second watcher for wall/simulation time, decisions/groups, candidate counts, feature-stage time, route workload, CPU, RSS, and worker PID. The watcher remained useful when a native batch held the Python GIL and delayed in-process updates.
- Kept the 600-second stall diagnostic threshold. A stale snapshot alone does not terminate a rollout; the worker is allowed to continue while actual CPU/counters show work.
- Ran exact SQLite ASTs for P38/P86 once each with no automatic retry. Standard evaluation storage and audit persisted both fitness values.
- Migrated config identity transparently: old config hash `d179e7676685fd527eadf7172c13a8e24277e0afb05fec2b6d3dd43d5e82f599` -> new `ad83e475ba5319d620733855d39887fe84b18aa50f008b6472d83d2be18f748d`; F4 context hash stayed `3b3cd0fb17895eb0f1b987aeeb846920583fd86193fac88d2646bd2465271192`; RNG-state SHA-256 remained `f1a6ba4b481f8abce3d9c2b755c4a7bbaf90a9fbbd4bee6ef6b290e49396c26e`. Backup and migration provenance are retained locally.

## Calculation and performance changes

No candidate generation, feasibility, forecast, feature scaling, S/R expression evaluation, ranking, tie-breaking, objective, route limit, per-vehicle order limit, or champion-selection code was changed. No FAST2-wide benchmark was rerun. E2 calculation optimization was deferred after E1 recovered both audited fitnesses, matching the requested priority. The exact C++ source for the existing native binary was unavailable locally; no speculative native patch was made.

Measured speedup: none claimed. The change removes timeout-induced loss and retry cost; it does not make a rollout faster. Semantic parity tests for a changed calculation implementation are not applicable because the computation implementation did not change.

