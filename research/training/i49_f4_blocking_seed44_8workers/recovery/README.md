# Seed 44 timeout recovery source

These files record the timeout-policy migration and diagnostic dispatch used for the I49 F4_BLOCKING seed 44 recovery. The run source snapshots are copied from the Windows package that executed the preserved checkpoint. The migration script changes only the rollout timeout policy and updates config identity transparently; it verifies that the F4 feature context and existing evaluation fingerprint stay unchanged. The diagnostic script loads G1 positions 38 and 86 from SQLite and dispatches only missing exact evaluation keys, without retrying earlier timeouts.

Runtime data, the SQLite ledger, checkpoints, RNG state, and native binaries remain in the local consistent backup and the existing results archive; this directory contains source and recovery logic only.
