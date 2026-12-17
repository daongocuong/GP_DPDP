# GP-DPDP architecture

## Research policy

The GP individual is an ordered pair of S and R trees. Feature construction, candidate enumeration, score semantics, tie-breaking, and the simulator contract are held in the established dvrpsim modules. Acceleration modules provide faster evaluation of the existing work.

## Execution path

1. The PowerShell launcher validates the pinned CPython 3.13.17 environment and native build manifest.
2. The run snapshot receives a fingerprinted copy of the required runner and adapter modules.
3. The run resolves the canonical dataset, computes the Train75 partition, and verifies its expected data hash.
4. A Windows spawn process pool is initialized with exactly 16 workers.
5. Candidate evaluation uses the available native modules for the supported F4 path; runtime checks reject mismatched ABI binaries.
6. Results, failed attempts, audit data, and checkpoints are committed to a run-local SQLite ledger and output directory.

Historical class/module paths are intentionally retained because pickle, multiprocessing spawn, and checkpoint compatibility can depend on them.

## Native components

- dvrpsim/native/fast_forecast.pyx: Cython forecast component.
- dvrpsim/native/f4batch.cpp: C++17 insertion and candidate processing component.
- dvrpsim/native/segments.inc: shared native segment definitions.
- dvrpsim/speed.py, dvrpsim/next_adapter.py: optimized dispatch and trace integration.
- dvrpsim/streaming_audit.py, dvrpsim/audit_linear.py: audit integrations.
- dvrpsim/hold.py: fixed-tail Hold integration; its experimental audit protocol remains a known limitation.

The native build is local and ABI-specific. native_build_manifest.json is generated after a successful build and is not a substitute for independent scientific validation.
