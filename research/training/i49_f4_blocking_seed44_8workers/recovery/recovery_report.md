# Recovery report

## Data preservation

The pre-migration backup passed SQLite integrity (`ok`) and contains the database, checkpoint, RNG-bearing checkpoint state, config/protocol, native binaries, and source package. Its ledger SHA-256 is `01500f1b2075002ccfa3f5bdc29bb2f8d5996e3b42a2dd369af279f80eaeb6f4`; checkpoint SHA-256 `947487521767c576c9c89df65749b6e4d4948cfb8baa3b7f78eb45f0506c0290`; native hashes are recorded in `audit_summary.json`. The local backup manifest records 135 source files and 137 backed-up files.

Before migration, the checkpoint was at `next_generation=1`; current `ledger.sqlite` integrity is `ok` and current checkpoint is `next_generation=2`. Original unique evaluation keys: 177; still present now: 177; all preserved: `True`. The two recovery diagnostic keys are the exact P38/P86 keys. At the latest SQLite snapshot, the ledger contains 204 unique evaluation rows: 177 from the preserved backup, 2 recovery diagnostic keys, and 25 distinct G2 evaluation keys. All 177 original keys remain present; no prior fitness was overwritten. Before recovery G0 was 100/100 and G1 was 98/100 positions; after the two audited results G1 is complete. Duplicate population positions and cache identities mean unique SQLite evaluation rows are fewer than population slots.

## Identity migration

- Old config hash `d179e7676685fd527eadf7172c13a8e24277e0afb05fec2b6d3dd43d5e82f599` -> recovery config hash `ad83e475ba5319d620733855d39887fe84b18aa50f008b6472d83d2be18f748d`.
- F4 context hash unchanged: `3b3cd0fb17895eb0f1b987aeeb846920583fd86193fac88d2646bd2465271192`.
- Train75 payload SHA-256 unchanged: `4e44efad92718d080146e4464695c8b5999f3905b82911e8c4e633ba0d0baefc`.
- GP seed 44, simulator seed 0, F4_BLOCKING, 8 workers, RNG-state SHA-256 `f1a6ba4b481f8abce3d9c2b755c4a7bbaf90a9fbbd4bee6ef6b290e49396c26e`.
- Migration metadata and backup provenance are retained in `timeout_migration.json` and the backup manifest. Hashes were not forged or bypassed.

## Resume

The supervisor waited for exactly two fresh diagnostic rollouts, zero retries, matching config/context, and two audit PASS results. It then launched the standard resume entry point. Runtime preflight passed with 8 workers and zero preflight rollouts. At report time, run state is `RUNNING`, `next_generation=2` and generation 2 is active; G0/G1 were not retrained. Full G9 training is running in the background and has not completed yet.


