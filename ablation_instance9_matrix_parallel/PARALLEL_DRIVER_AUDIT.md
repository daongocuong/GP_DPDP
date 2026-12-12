> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Parallel Ablation Driver audit ? 2026-11-30

**OFFLINE PASS; ch?a ?? evidence ?? ch?y full Training.** Campaign ri?ng: `D:\LA\ablation_instance9_matrix_parallel`. Kh?ng s?a campaign serial, source NEW, r05/r06, checkpoint/cache l?ch s?. Kh?ng ch?y simulator trong nhi?m v? n?y.

## Implementation v? ngu?n

Adapter `base_driver.py` l? b?n sao nghi?n c?u c?a driver serial; `parallel_driver.py` n?i adapter generic v?i ProcessPool/spawn r05 ???c ghim. Kh?ng d?ng `fast.prepare_run`, `trainer.prepare_run` ho?c `load_timing_profile` hardcode Train75/r04. C?c entry point thay th? ch? c? hi?u l?c trong process nghi?n c?u. GP/evaluator kh?ng ???c vi?t l?i.

Identity ki?m to?n map 21 evaluator file so v?i experiment_config r05, preflight E0 (source/data/dependencies), executable, packages, orchestration v? controller. Snapshot SHA ??y ??: SOURCE_RUNTIME_IDENTITY.json. Evidence: `D:\LA\ablation_instance9_matrix_parallel\base_driver.py:26` (`identity`); `D:\LA\ablation_instance9_matrix_parallel\parallel_driver.py:24` (`identity`). T?t c?10 namespace ?? prepare/verify; OFFLINE_NAMESPACE_CHECKS.json ghi protocol/evaluation/evolution fingerprints v? cursor 0, rollout 0.

Runtime subprocess ???c truy?n PYTHONPATH c? ??nh v? preflight import SimPy/dvrpsim tr??c resume v? trong worker initializer. ??y l? x? l? l?i startup c?a pilot serial; kh?ng thay evaluator. Evidence: `D:\LA\ablation_instance9_matrix_parallel\parallel_driver.py:46` (`dependency_smoke`), `D:\LA\ablation_instance9_matrix_parallel\parallel_driver.py:42` (`worker_initialize`), `D:\LA\ablation_instance9_matrix_parallel\parallel_driver.py:53` (`evaluate_train`). Startup kh?ng c? result ho?c result stage initialization l?m d?ng tr??c commit, thay v? coi l? fitness invalid. Timeout/domain-invalid c? receipt v?n gi? ch?nh s?ch GP g?c (J=null).

## Generic configuration v? determinism

Worker choices1/2/4/8/16 ch? n?m trong execution protocol, kh?ng trong evaluation/evolution fingerprint. A1 ? c?5 m?c c? fingerprint fitness/evolution gi?ng nhau; protocol kh?c v? execution kh?c. Namespace `runs/wN/ID` c? cache/checkpoint ri?ng. Worker count kh?a khi prepare; kh?ng s?a checksum ?? ??i worker khi resume. Config B/C ch?a prepare ?w2/4/8/16 nh?ng d?ng c?ng ???ng generic, CLI prepare h? tr?.

Pinned coordinator commit theo generation/member, kh?ng theo future completion; breeding ch? t?i barrier sau ??100 records. Ch? coordinator ghi fitness/cache/checkpoint v? ti?u th? breeding RNG; worker kh?ng breed. Source: `D:\LA\ablation_instance9_e1\e0_isolated\NEW\gp_dpdp_100_pop100_train75_runner.py:863` (`run_main`), `D:\LA\ablation_instance9_e1\e0_isolated\NEW\gp_dpdp_100_pop100_runner.py:656` (`verify_breed_trace`). Prefetch dedup theo treehash/cache v? gi?i h?n stop, owner l? member ??u ti?n c?a hash. Kh?ng profile timing l?ch s?; th? t? submit hi?n l? logical member order. Evidence: `D:\LA\ablation_instance9_e1\e0_isolated\NEW\gp_dpdp_100_pop100_fast_runner.py:247` (`prefetch_members`), `D:\LA\ablation_instance9_e1\e0_isolated\NEW\gp_dpdp_100_pop100_fast_runner.py:297` (`collect_rollout`).

## Lifecycle, ownership, retry, checkpoint

ProcessPoolExecutor d?ng spawn, initializer c?i Windows writer v? Job PID monitoring. Exception -> terminate_workers (Python3.14); normal -> shutdown wait/cancel. Rollout supervisor d?ng Windows Job handles; vi?c worker ch?t ??ng handles ???c thi?t k? ?? k?t th?c children thu?c job, nh?ng **ch?a ki?m crash/orphan b?ng rollout th?c**. Kh?ng tuy?n b? synthetic exception l? real crash PASS. Evidence: `D:\LA\ablation_instance9_e1\e0_isolated\NEW\gp_dpdp_100_pop100_fast_runner.py:233` (`worker_pool`), `D:\LA\ablation_instance9_e1\e0_isolated\NEW\gp_dpdp_100_pop100_fast_runner.py:47` (`job_processes`).

Per-hash pending marker kh?a protocol/tree; worker ch? ghi rollout/receipt/metrics c?a owner. MONITORING_GAP retry t?i ?a 2 l?n (3 attempts), c?ngworker; archive attempt ri?ng trong namespace, kh?ng drain c? generation. Repeated gap raise tr??c fitness commit. Memory reserve1 GiB, wait t?i ?a120 s; kh?ng ph?i b?ng ch?ng16worker v?a RAM. Timeout600/3600/3660 v? horizon 604800 gi? ngu?n. Evidence: `D:\LA\ablation_instance9_e1\e0_isolated\NEW\gp_dpdp_100_pop100_fast_runner.py:179` (`evaluate_train`), `D:\LA\ablation_instance9_e1\e0_isolated\NEW\gp_dpdp_100_pop100_fast_runner.py:167` (`archive_attempt`).

Atomic writer fsync r?i os.replace; retry Windows errors5/32/33 trong10 s. L?i kh?c fail closed. Evidence: `D:\LA\ablation_instance9_e1\e0_isolated\NEW\gp_dpdp_100_pop100_windows.py:13` (`write_replace`). Checkpoint c? population/cursor/RNG/fitness/trace-cache SHA/protocol; max-train-members l? **s? requests b? sung m?i invocation**, kh?ng ph?i cumulative. Cache reconcile ch? nh?n t?i ?a1 cache result ch?acheckpoint ??ng pending member; nhi?u worker receipts c? th? t?n t?i ngo?i cache v? ???c l?y l?i theo logical order. Evidence: `D:\LA\ablation_instance9_e1\e0_isolated\NEW\gp_dpdp_100_pop100_runner.py:860` (`maybe_reconcile_cache`), coordinator run_main.

Per-run lock ki?m PID, refuse live/malformed v? reclaim confirmed-dead. Campaign active_campaign.lock ch?n ??ng th?i c?c run qua CLI; stale campaign lock **fail closed, c?n x?c minh owner th? c?ng**. Kh?ng t? kill process. Driver CLI kh?ng qu?t trainer c?a campaign kh?c: preflight operator ph?i ki?m Windows/WSL/process tree v? RAM/disk tr??c -Execute. ??y l? execution gate c?n thi?u t? ??ng h?a, kh?ng ???c b? qua khi ch?y pilot.

## Retention v? reuse

Full retention, kh?ng compression/compaction/delete. L?u1.000 member occurrences, AST/hash, unique fitness/cache, lineage/barrier RNG v? receipts theo source g?c. C?c fixture t? d?n th? m?c temporary do unittest t?o; kh?ng x?a nghi?n c?u/historical artifacts. Wrapper kh?ng thay source tr?n disk.

## Gates

| Gate | K?t qu? |
|---|---|
| Generic matrix, source/runtime map, orderedG0/RNG, fingerprints | PASS offline |
| Synthetic orchestration v?spawn/import | PASS: 17 tests |
| Out-of-order, dedup/cache, retry ownership/exhaustion, timeout/crash propagation | PASS synthetic |
| Windows atomic error, locks, config/source/data/cache drift | PASS fixture |
| Partial generation pause/resume | PASS coordinator serial/parallel v?i synthetic fitness v? reverse completion; cursor 0?2?4, c?ng population/fitness/RNG |
| Equality fitness/distance/tardiness/scorer khi parallel rollout | NOT_RUN |
| Second-process real parallel checkpoint/resume v?crash/orphan recovery | NOT_RUN |
| Benchmark1/2/4/8/16, worker t?i ?u | NOT_RUN |
| Full Training readiness | CH?A ??T |

K?t qu? synthetic kh?ng ch?ng minh c?ng elite/parent/membership/RNG qua to?n b?9transitions d??i l?i process th?c. C?n paired rollout/resume pilot tr??c full Training. Kh?ng c? rollout, Test ho?c Training fitness th?t trong l?n tri?n khai n?y.
