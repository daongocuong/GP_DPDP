"""Cold-cache comparison of identical Instance 9 G0 trees and valid J throughput."""
import argparse
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import statistics
import threading
import time
from unittest.mock import patch

import gp_dpdp_100_pop100_fast_runner as fast


class ResourceMonitor:
    def __init__(self):
        self.done = threading.Event()
        self.samples = []
        self.thread = threading.Thread(target=self.sample, daemon=True)

    def sample(self):
        prior = None
        get_times = fast.watchdog.api('GetSystemTimes', wintypes.BOOL,
                                     [ctypes.POINTER(wintypes.FILETIME)]*3)
        while not self.done.is_set():
            idle, kernel, user = [wintypes.FILETIME() for _ in range(3)]
            fast.watchdog.check(get_times(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)),
                                'GetSystemTimes')
            current = (fast.watchdog.ft(idle), fast.watchdog.ft(kernel)+fast.watchdog.ft(user))
            memory = fast.memory_status()
            cpu = None
            if prior and current[1] > prior[1]:
                cpu = 100*(1-(current[0]-prior[0])/(current[1]-prior[1]))
            self.samples.append(dict(monotonic=time.monotonic(), cpu_percent=cpu, **memory))
            prior = current
            self.done.wait(.5)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.done.set()
        self.thread.join()


def measure(output, label, workers, members, optimized):
    run = output/label
    if optimized:
        fast.prepare_run(run, workers)
    else:
        fast.trainer.prepare_run(run)
    scan = dict(calls=0, wall_seconds=0.0)
    scan_lock = threading.Lock()
    original = fast.watchdog.processes

    def timed_processes(job):
        started = time.perf_counter()
        try:
            return original(job)
        finally:
            with scan_lock:
                scan['calls'] += 1
                scan['wall_seconds'] += time.perf_counter()-started

    began = time.perf_counter()
    with ResourceMonitor() as resources:
        if optimized:
            fast.resume_run(run, members)
        else:
            from gp_dpdp_100_pop100_windows import write_replace
            with patch.object(fast.exp, 'write_replace', write_replace), \
                 patch.object(fast.watchdog, 'processes', timed_processes):
                fast.trainer.run_main(run, train_workers=workers, max_train_members=members)
    elapsed = time.perf_counter()-began
    state = fast.exp.read_json(run/'official_training'/'resume_checkpoint.json')
    rows = state['generation_member_rows']
    metrics = [fast.exp.read_json(p) for p in (run/'rollouts'/'train').glob('*/execution_metrics.json')]
    if optimized:
        scan = dict(calls=sum(m['process_query_calls'] for m in metrics),
                    wall_seconds=sum(m['process_query_wall_seconds'] for m in metrics))
    attempts = [fast.exp.read_json(p) for p in (run/'rollouts'/'parallel_attempts').glob('*/rollout_summary.json')]
    valid = sum(r['valid'] is True and r['train_J'] is not None for r in rows)
    result = dict(label=label, workers=workers, optimized=optimized, members=members,
        elapsed_wall_seconds=elapsed, valid_count=valid, valid_J_per_minute=valid*60/elapsed,
        process_query_calls=scan['calls'], process_query_wall_seconds=scan['wall_seconds'],
        monitoring_gap_attempts=sum(s['supervision_status']=='MONITORING_GAP' for s in attempts),
        interrupted_worker_seconds=sum(s.get('actual_wall_seconds') or 0 for s in attempts),
        mean_system_cpu_percent=statistics.mean(s['cpu_percent'] for s in resources.samples if s['cpu_percent'] is not None),
        minimum_available_ram_bytes=min(s['available_bytes'] for s in resources.samples),
        initial_available_ram_bytes=resources.samples[0]['available_bytes'],
        maximum_used_ram_percent=max(s['used_percent'] for s in resources.samples),
        results=[dict(member=r['member'], tree_sha256=r['tree_sha256'], J=r['train_J'], valid=r['valid']) for r in rows])
    fast.exp.write_new(run/'benchmark_resources.json', resources.samples)
    fast.exp.write_new(run/'benchmark_result.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--members', type=int, default=32)
    parser.add_argument('--repeats', type=int, default=1)
    parser.add_argument('--cases', nargs='+', choices=('old8', 'fast8', 'fast12', 'fast16'),
                        default=['old8', 'fast8', 'fast12', 'fast16'])
    parser.add_argument('--reference', type=Path, help='earlier benchmark_result.json for identical-score checks')
    args = parser.parse_args()
    if not 16 <= args.members < 100 or args.repeats < 1:
        parser.error('use 16..99 G0 members and at least one repeat')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    cases = [('old8', 8, False), ('fast8', 8, True), ('fast12', 12, True), ('fast16', 16, True)]
    cases = [case for case in cases if case[0] in args.cases]
    results = []
    reference = None
    if args.reference:
        reference_row = fast.exp.read_json(args.reference)
        reference = [(r['tree_sha256'], r['J'], r['valid']) for r in reference_row['results']]
    for repeat in range(args.repeats):
        for name, workers, optimized in (cases if repeat % 2 == 0 else list(reversed(cases))):
            label = f'{name}_repeat{repeat+1}'
            print(f'BENCHMARK {label}', flush=True)
            row = measure(output, label, workers, args.members, optimized)
            signature = [(r['tree_sha256'], r['J'], r['valid']) for r in row['results']]
            if reference is None:
                reference = signature
            row['matches_reference_scores'] = signature == reference
            results.append(row)
            fast.exp.write_replace(output/'results.json', results)
            print(json.dumps({k:v for k,v in row.items() if k != 'results'}), flush=True)
            if row['valid_count'] != args.members or not row['matches_reference_scores']:
                raise RuntimeError('benchmark scores invalid or disagree; do not recommend a configuration')


if __name__ == '__main__':
    main()
