"""Process-based Instance 9 Train75 runner; existing run sources stay immutable.

Job PID enumeration follows QueryInformationJobObject(JobObjectBasicProcessIdList):
https://learn.microsoft.com/windows/win32/api/winnt/ns-winnt-jobobject_basic_process_id_list
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import json
import math
import multiprocessing
import os
from pathlib import Path
import threading
import time
from unittest.mock import patch

import dpdp_gp
import dpdp_v3_supervisor as watchdog
import gp_dpdp_100_pop100_train75_runner as trainer

exp = trainer.exp
latest = trainer.latest
DEFAULT_RUN = trainer.RUNS/'dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05'
TIMING_REFERENCE = trainer.RUNS/'dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r04'
BASE_VERIFY = trainer.verify_run
SCAN = dict(calls=0, wall_seconds=0.0)


class MemoryStatus(ctypes.Structure):
    _fields_ = [('length', wintypes.DWORD), ('load', wintypes.DWORD)] + [
        (name, ctypes.c_ulonglong) for name in (
            'total', 'available', 'total_page', 'available_page', 'total_virtual',
            'available_virtual', 'extended')]


def memory_status():
    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    watchdog.check(watchdog.K.GlobalMemoryStatusEx(ctypes.byref(status)), 'GlobalMemoryStatusEx')
    return dict(total_bytes=status.total, available_bytes=status.available,
                used_percent=status.load)


def job_processes(job):
    """Enumerate only this job, including descendants; fail closed on API errors."""
    started = time.perf_counter()
    try:
        capacity = 16
        while True:
            class PidList(ctypes.Structure):
                _fields_ = [('assigned', wintypes.DWORD), ('count', wintypes.DWORD),
                            ('pids', ctypes.c_size_t * capacity)]
            info = PidList()
            ok = watchdog.QueryJob(job, 3, ctypes.byref(info), ctypes.sizeof(info), None)
            if ok and info.count >= info.assigned:
                break
            if not ok and ctypes.get_last_error() != 234:  # ERROR_MORE_DATA
                watchdog.check(ok, 'QueryInformationJobObject(ProcessIdList)')
            capacity = max(capacity * 2, info.assigned)
            if capacity > 65536:
                raise RuntimeError('unbounded job process count')
        result = []
        for pid in info.pids[:info.count]:
            handle = watchdog.Open(0x1000, False, pid)
            if not handle:
                if ctypes.get_last_error() == 87:  # exited between query/open
                    continue
                watchdog.check(handle, 'OpenProcess(job member)')
            try:
                inside = watchdog.BOOL()
                watchdog.check(watchdog.InJob(handle, job, ctypes.byref(inside)), 'IsProcessInJob')
                if not inside.value:  # PID reused after exit
                    continue
                created, ended, kernel, user = [wintypes.FILETIME() for _ in range(4)]
                watchdog.check(watchdog.GetTimes(handle, *(ctypes.byref(x) for x in
                    (created, ended, kernel, user))), 'GetProcessTimes')
                result.append(dict(pid=int(pid), parent_pid=None, name=None,
                    creation_filetime_100ns=watchdog.ft(created), started_utc=watchdog.start_utc(created),
                    cpu_user_seconds=watchdog.ft(user)/1e7, cpu_kernel_seconds=watchdog.ft(kernel)/1e7,
                    cpu_seconds=(watchdog.ft(user)+watchdog.ft(kernel))/1e7))
            finally:
                watchdog.Close(handle)
        return result
    finally:
        SCAN['calls'] += 1
        SCAN['wall_seconds'] += time.perf_counter()-started


def execution_plan(workers, timing_profile=None):
    if not 1 <= workers <= 32:
        raise ValueError('workers must be between 1 and 32')
    return dict(schema='dpdp-process-trainer-v1', train_workers=workers,
        executor='ProcessPoolExecutor/spawn', process_enumeration='Windows Job PID list',
        monitoring_interval_seconds=0.05, monitoring_gap_seconds=3,
        monitoring_gap_retries=2, retry_schedule='immediate in the same worker; other workers continue',
        memory_reserve_bytes=1024**3, memory_wait_timeout_seconds=120,
        scheduling='longest observed Train evaluation first; unknown trees use median duration',
        timing_profile=timing_profile,
        score_commit_order='generation/member; coordinator only',
        source_sha256={Path(__file__).name: exp.sha(__file__),
                       Path(latest.__file__).name: exp.sha(latest.__file__),
                       'gp_dpdp_100_pop100_windows.py': exp.sha(trainer.ROOT/'gp_dpdp_100_pop100_windows.py')})


def verify_run(run_dir, check_namespace=True, *, check_orchestration=True):
    checked = BASE_VERIFY(run_dir, check_namespace, check_orchestration=check_orchestration)
    plan = checked['protocol'].get('execution')
    if not plan or plan != execution_plan(plan['train_workers'], plan.get('timing_profile')):
        raise ValueError('optimized execution settings/source differ from locked protocol')
    profile = plan.get('timing_profile')
    if profile and profile['evaluation_fingerprint'] != checked['evaluation_fingerprints']['gp:train']:
        raise ValueError('timing profile belongs to another Train evaluation')
    return checked


def load_timing_profile(reference=TIMING_REFERENCE):
    checked = BASE_VERIFY(reference, check_orchestration=False)
    protocol = checked['protocol']
    durations = {}
    for path in (reference/'rollouts'/'train').glob('*/rollout_summary.json'):
        summary = exp.read_json(path)
        if (summary.get('protocol_sha256') != protocol['protocol_sha256']
                or summary.get('tree_sha256') != path.parent.name
                or summary.get('partition') != 'train' or summary.get('policy') != 'gp'):
            raise ValueError(f'timing reference provenance mismatch: {path}')
        seconds = float(summary.get('total_evaluator_wall_seconds') or 0)
        if summary.get('valid') and math.isfinite(seconds) and seconds > 0:
            durations[path.parent.name] = seconds
    if not durations:
        raise ValueError('timing reference has no completed Train durations')
    # Persist only Train runtime metadata, never fitness or Test observations.
    return dict(source_run_directory=str(reference), source_protocol_sha256=protocol['protocol_sha256'],
                evaluation_fingerprint=checked['evaluation_fingerprints']['gp:train'],
                seconds_by_tree_sha256=durations)


def prepare_run(run_dir, workers):
    # Extend the protocol before its first hash/write and before any rollout.
    # The existing atomic staging/validation/promotion remains authoritative.
    original_digest = trainer.digest_json
    plan = execution_plan(workers, load_timing_profile())

    def digest_with_execution(value):
        if (isinstance(value, dict) and value.get('schema') == trainer.PROTOCOL_SCHEMA
                and 'config_sha256' in value):
            if plan['timing_profile']['evaluation_fingerprint'] != value['evaluation_fingerprints']['gp:train']:
                raise ValueError('timing profile must match the new Train partition and evaluator')
            value['execution'] = plan
        return original_digest(value)

    with patch.object(trainer, 'digest_json', digest_with_execution):
        result = trainer.prepare_run(run_dir)
    verify_run(result['run_directory'])
    return dict(result, execution={k:v for k,v in plan.items() if k != 'timing_profile'},
                timing_profile_tree_count=len(plan['timing_profile']['seconds_by_tree_sha256']))


def worker_initialize():
    from gp_dpdp_100_pop100_windows import write_replace
    exp.write_replace = write_replace
    watchdog.processes = job_processes


def archive_attempt(run_dir, digest):
    root = Path(run_dir).resolve()
    output = root/'rollouts'/'train'/digest
    archive = root/'rollouts'/'parallel_attempts'
    destination = archive/f'{digest}-{time.time_ns()}'
    for path in (output, archive, destination):
        if path.resolve() != path or not path.resolve().is_relative_to(root/'rollouts'):
            raise ValueError('rollout archive escapes the run directory')
    archive.mkdir(exist_ok=True)
    output.rename(destination)


def evaluate_train(run_dir, protocol_sha, tree, run_id):
    run_dir = Path(run_dir).resolve()
    checked = verify_run(run_dir)
    if checked['protocol']['protocol_sha256'] != protocol_sha:
        raise ValueError('worker protocol mismatch')
    plan = checked['protocol']['execution']
    digest = dpdp_gp.tree_hash(tree)
    marker = latest.parallel_train_marker(run_dir, digest)
    marker.parent.mkdir(exist_ok=True)
    expected = dict(protocol_sha256=protocol_sha, tree_sha256=digest)
    if marker.exists():
        if exp.read_json(marker) != expected:
            raise ValueError('pending rollout provenance mismatch')
    else:
        exp.write_new(marker, expected)
    output = run_dir/'rollouts'/'train'/digest
    began = time.perf_counter()
    cpu_start = time.process_time()
    scan_start = dict(SCAN)
    retries = 0
    while True:
        summary_path = output/'rollout_summary.json'
        if output.exists():
            summary = exp.read_json(summary_path) if summary_path.exists() else None
            if summary is not None and any(summary.get(k) != v for k, v in expected.items()):
                raise ValueError('rollout summary provenance mismatch')
            if summary is None and (output/'run_config.json').exists():
                config = exp.read_json(output/'run_config.json')
                if any(config.get(k) != v for k, v in expected.items()):
                    raise ValueError('interrupted rollout provenance mismatch')
            if summary is not None and summary.get('supervision_status') != 'MONITORING_GAP':
                return summary
            # No other worker owns this hash; no generation-wide drain is needed.
            archive_attempt(run_dir, digest)
        wait_start = time.monotonic()
        while memory_status()['available_bytes'] < plan['memory_reserve_bytes']:
            if time.monotonic()-wait_start > plan['memory_wait_timeout_seconds']:
                raise RuntimeError('less than 1 GiB RAM available for 120s; free RAM before resuming')
            time.sleep(0.25)
        summary = exp.run_rollout(run_dir, policy='gp', partition='train', tree=tree, run_id=run_id)
        exp.write_replace(output/'execution_metrics.json', dict(
            worker_pid=os.getpid(), wall_seconds_including_retries=time.perf_counter()-began,
            evaluator_cpu_seconds=time.process_time()-cpu_start, retries=retries,
            process_query_calls=SCAN['calls']-scan_start['calls'],
            process_query_wall_seconds=SCAN['wall_seconds']-scan_start['wall_seconds']))
        if summary.get('supervision_status') != 'MONITORING_GAP':
            return summary
        if retries >= plan['monitoring_gap_retries']:
            raise RuntimeError(f'{run_id}: repeated MONITORING_GAP; checkpoint preserved, no fitness committed')
        retries += 1
        print(f'{run_id}: retry {retries} in worker {os.getpid()} after MONITORING_GAP', flush=True)


@contextmanager
def worker_pool(count):
    pool = ProcessPoolExecutor(max_workers=count, mp_context=multiprocessing.get_context('spawn'),
                               initializer=worker_initialize)
    try:
        yield pool
    except BaseException:
        # Python 3.14 stops worker processes; their Job handles close, killing
        # their own simulations. Pending evidence is recovered on resume.
        pool.terminate_workers()
        raise
    else:
        pool.shutdown(wait=True, cancel_futures=True)


def prefetch_members(pool, run_dir, state, population, start, stop):
    protocol_sha = state['protocol_sha256']
    seen = set(exp._load_cache(run_dir, 'train', protocol_sha)['entries'])
    futures = {}
    pending = []
    for member in range(start, stop):
        tree = population[member]
        digest = dpdp_gp.tree_hash(tree)
        if digest in seen:
            continue
        seen.add(digest)
        output = run_dir/'rollouts'/'train'/digest/'rollout_summary.json'
        if output.exists() and exp.read_json(output).get('supervision_status') != 'MONITORING_GAP':
            continue
        run_id = f"official_g{state['generation']}_m{member:02d}_train"
        pending.append((member, tree, digest, run_id))
    profile = exp.read_json(run_dir/'protocol.json')['execution'].get('timing_profile')
    durations = profile['seconds_by_tree_sha256'] if profile else {}
    import statistics
    fallback = statistics.median(durations.values()) if durations else 0
    pending.sort(key=lambda row: (-durations.get(row[2], fallback), row[0]))
    for member, tree, digest, run_id in pending:
        futures[member] = pool.submit(evaluate_train, run_dir, protocol_sha, tree, run_id)
    progress_lock = threading.Lock()
    progress = dict(generation=state['generation'], submitted_unique_rollouts=len(futures),
                    finished_unique_rollouts=0, valid_unique_rollouts=0, failed_tasks=0)
    began = time.monotonic()
    last_print = [began]

    def completed(future):
        with progress_lock:
            progress['finished_unique_rollouts'] += 1
            if future.cancelled() or future.exception() is not None:
                progress['failed_tasks'] += 1
            elif future.result().get('valid') is True:
                progress['valid_unique_rollouts'] += 1
            elapsed = time.monotonic()-began
            progress.update(elapsed_seconds=elapsed, updated_at_utc=trainer.utc_now(),
                            valid_J_per_minute=progress['valid_unique_rollouts']*60/max(elapsed, .001))
            exp.write_replace(run_dir/'official_training'/'worker_progress.json', progress)
            if time.monotonic()-last_print[0] >= 10:
                print(f"G{progress['generation']} workers: {progress['finished_unique_rollouts']}/{len(futures)} "
                      f"unique rollouts finished; {progress['valid_J_per_minute']:.1f} valid J/min", flush=True)
                last_print[0] = time.monotonic()

    for future in futures.values():
        future.add_done_callback(completed)
    return futures


def collect_rollout(run_dir, protocol_sha, tree, digest, futures, member, cache_entry, run_id):
    if member in futures:
        futures[member].result()
    elif cache_entry is None:
        evaluate_train(run_dir, protocol_sha, tree, run_id)


def resume_run(run_dir, max_train_members=None):
    checked = verify_run(run_dir)
    workers = checked['protocol']['execution']['train_workers']
    from gp_dpdp_100_pop100_windows import write_replace
    print(f'Process workers: {workers}; Job PID monitoring; retries stay parallel.', flush=True)
    with patch.object(exp, 'write_replace', write_replace), \
         patch.object(watchdog, 'processes', job_processes), \
         patch.object(trainer, 'verify_run', verify_run), \
         patch.object(trainer, 'collect_train_rollout', collect_rollout), \
         patch.object(latest, 'train_worker_pool', worker_pool), \
         patch.object(latest, 'prefetch_train_members', prefetch_members):
        return trainer.run_main(run_dir, train_workers=workers, max_train_members=max_train_members)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'resume', 'status'))
    parser.add_argument('--run-dir', type=Path, default=DEFAULT_RUN)
    parser.add_argument('--train-workers', type=int, default=None, help='prepare only; pinned in protocol')
    parser.add_argument('--max-train-members', type=int)
    args = parser.parse_args()
    if args.action != 'prepare' and args.train_workers is not None:
        parser.error('worker count is read from protocol on resume')
    if args.max_train_members is not None and (args.action != 'resume' or args.max_train_members < 1):
        parser.error('member limit must be positive and used with resume')
    if args.action == 'prepare':
        result = prepare_run(args.run_dir, args.train_workers or 8)
    elif args.action == 'resume':
        result = resume_run(args.run_dir, args.max_train_members)
    else:
        state = exp.read_json(args.run_dir/'official_training'/'resume_checkpoint.json')
        progress_path = args.run_dir/'official_training'/'worker_progress.json'
        result = dict(phase=state['phase'], generation=state['generation'], next_member=state['next_member'],
                      committed_members=1000 if state['phase']=='COMPLETE' else state['generation']*100+state['next_member'],
                      elapsed_wall_seconds=state['elapsed_wall_seconds'], memory=memory_status(),
                      worker_progress=exp.read_json(progress_path) if progress_path.exists() else None)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
