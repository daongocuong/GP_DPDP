# Semantic parity report

No scoring or candidate-computation implementation was changed. The recovery changed orchestration only: timeout policy, monitoring, and config/protocol provenance. Therefore there is no optimized calculator to compare and no speedup claim.

- P38 and P86 were loaded from SQLite using their exact pair hashes (`ad6ecdb59dd14d959f5834d28a4460207be84a490dae7756af0a12eade7ea244`, `d4bf7b2f94124baa7efd90978ded8543f5f76a8dc7cd6eddefd0e61590f7ce20`) and exact evaluation keys.
- Both used the same Train75 payload SHA-256 `4e44efad92718d080146e4464695c8b5999f3905b82911e8c4e633ba0d0baefc`, simulator seed 0, F4 context hash `3b3cd0fb17895eb0f1b987aeeb846920583fd86193fac88d2646bd2465271192`, and native binary hashes listed in `audit_summary.json`.
- P38 audit: J reported = recalculated = `2253626465.394111111111111111`; error `0E-18`; PASS (3326 independent audit decisions).
- P86 audit: J reported = recalculated = `3487904943.301`; error `0.000`; PASS (4402 independent audit decisions).
- The standard 8-worker resume preflight passed with 8 distinct workers and zero simulator rollouts; existing fitness rows were preserved and G2 resumed from checkpoint `next_generation=2`.

Candidate ordering, feature values, tie-breaking, decision signatures, distance, delay, late-order count, fitness J, and independent audits are not changed by the timeout/monitoring patch. No implementation-level parity comparison was run because there was no implementation-level calculation change.


