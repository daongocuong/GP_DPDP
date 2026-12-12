# Parallel correctness — fixed-tree benchmark

**PASS_ON_TESTED_CASES**: 48 completed rollout requests, comprising16 serial references and32 paired parallel comparisons. No fitness, distance, tardiness, feasibility or independently scored result mismatch was detected. This is not universal equivalence or full GP Training determinism.

For every committed result, benchmark_harness.validated checks tree hash, protocol, policy, partition, runner completion/contract, independent audit PASS, independent score equality and feasibility PASS. The parallel record's full score dictionary and evaluation fingerprint must exactly match the same logical serial request. WORKER_MEMBER_RESULTS.csv lists hashes, J, distance, tardiness, worker PID and fingerprint. Receipt SHA-256 is stored in benchmark_checkpoint.json; full artifacts are retained per level.

Each request has a unique tree hash/rollout directory and worker owner; coordinator commits strictly by logical index. Cache protocol/fingerprint are verified before every session. Atomic checkpoint records contain committed prefix and session data. Serial new-process resume continued from4 to16 with no repeated logical requests or additional cache benefit; initial and final prefixes/cache are audited separately in BENCHMARK_INTEGRITY.json. The GP checkpoint remains at G0 member0, and breeding was never invoked.

Retry count in completed levels:0. Timeout count:0. Thus this real workload did not exercise retries/timeouts/crash recovery; prior synthetic tests cover branches but are not real fault-injection evidence. No process was intentionally killed. Resource gate and post-run process snapshots document contention/orphan checks.

Fitness compatibility applies to the tested16 trees on Train55/NEW only. It does not certify depth8/None, Train75 or future invalid/monitoring-gap cases. Full GP barrier RNG/elite/parent equality still needs the separately scoped production pilot. No E0 rerun, Test or Training was performed.
