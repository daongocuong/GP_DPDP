"""Regression probes for process ownership, cleanup and retry ordering."""
import json
from concurrent.futures import Future
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import gp_dpdp_100_pop100_fast_runner as fast


class FastSupervisorTests(unittest.TestCase):
    def test_schedule_prioritizes_runtime_and_deduplicates_hashes(self):
        class Pool:
            def __init__(self):
                self.trees = []
            def submit(self, function, run_dir, protocol, tree, run_id):
                self.trees.append(tree)
                return Future()
        with tempfile.TemporaryDirectory() as folder:
            pool = Pool()
            protocol = dict(execution=dict(timing_profile=dict(
                seconds_by_tree_sha256={'slow': 9, 'fast': 1})))
            with patch.object(fast.dpdp_gp, 'tree_hash', side_effect=lambda t: t), \
                 patch.object(fast.exp, '_load_cache', return_value={'entries': {}}), \
                 patch.object(fast.exp, 'read_json', return_value=protocol):
                futures = fast.prefetch_members(pool, Path(folder), dict(protocol_sha256='p', generation=0),
                                                 ['fast', 'slow', 'slow', 'unknown'], 0, 4)
            self.assertEqual(pool.trees, ['slow', 'unknown', 'fast'])
            self.assertEqual(set(futures), {0, 1, 3})

    def test_job_membership_and_descendant_timeout(self):
        with tempfile.TemporaryDirectory() as folder:
            unrelated = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(20)'])
            try:
                code = ('import subprocess,sys,time; '
                        'subprocess.Popen([sys.executable,"-c","import time; time.sleep(20)"]); time.sleep(20)')
                with patch.object(fast.watchdog, 'processes', fast.job_processes):
                    result = fast.watchdog.supervise([sys.executable, '-c', code], Path(folder)/'probe',
                                                     1.5, .05, 3)
                self.assertEqual(result['state'], 'TIMEOUT')
                pids = {p['pid'] for sample in result['samples'] for p in sample['processes']}
                self.assertGreaterEqual(len(pids), 2)
                self.assertNotIn(unrelated.pid, pids)
                self.assertIsNone(unrelated.poll())
                self.assertEqual(result['remaining_job_processes'], [])
                self.assertFalse(result['valid_supervision'])
            finally:
                unrelated.terminate()
                unrelated.wait()

    def test_monitor_gap_still_invalidates(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(fast.watchdog, 'processes', fast.job_processes):
            result = fast.watchdog.supervise([sys.executable, '-c', 'import time; time.sleep(20)'],
                                             Path(folder)/'gap', 5, .05, .2, test_stall=.4)
            self.assertEqual(result['state'], 'MONITORING_GAP')
            self.assertFalse(result['valid_supervision'])
            self.assertEqual(result['remaining_job_processes'], [])

    def test_normal_exit(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(fast.watchdog, 'processes', fast.job_processes):
            result = fast.watchdog.supervise([sys.executable, '-c', 'print(42)'], Path(folder)/'ok', 5, .05, 3)
            self.assertEqual(result['state'], 'EXITED')
            self.assertTrue(result['valid_supervision'])
            self.assertEqual(result['exit_code'], 0)

    def test_gap_retry_owns_one_hash_and_preserves_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root/'official_training').mkdir()
            (root/'rollouts'/'train').mkdir(parents=True)
            tree = object()
            digest = 'a'*64
            calls = []
            def rollout(*args, **kwargs):
                calls.append(kwargs)
                output = root/'rollouts'/'train'/digest
                output.mkdir()
                summary = dict(protocol_sha256='p', tree_sha256=digest,
                               supervision_status='MONITORING_GAP' if len(calls)==1 else 'EXITED')
                fast.exp.write_new(output/'rollout_summary.json', summary)
                return summary
            checked = dict(protocol=dict(protocol_sha256='p', execution=fast.execution_plan(8)))
            with patch.object(fast, 'verify_run', return_value=checked), \
                 patch.object(fast.dpdp_gp, 'tree_hash', return_value=digest), \
                 patch.object(fast.exp, 'run_rollout', side_effect=rollout):
                result = fast.evaluate_train(root, 'p', tree, 'probe')
            self.assertEqual(result['supervision_status'], 'EXITED')
            self.assertEqual(len(calls), 2)
            archives = list((root/'rollouts'/'parallel_attempts').glob('*/rollout_summary.json'))
            self.assertEqual(len(archives), 1)
            self.assertEqual(json.loads(archives[0].read_text())['supervision_status'], 'MONITORING_GAP')

    def test_repeated_gaps_stop_without_publishing_fitness(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root/'official_training').mkdir()
            (root/'rollouts'/'train').mkdir(parents=True)
            digest = 'b'*64
            calls = []
            def rollout(*args, **kwargs):
                calls.append(kwargs)
                output = root/'rollouts'/'train'/digest
                output.mkdir()
                summary = dict(protocol_sha256='p', tree_sha256=digest,
                               supervision_status='MONITORING_GAP', valid=False, J=None)
                fast.exp.write_new(output/'rollout_summary.json', summary)
                return summary
            checked = dict(protocol=dict(protocol_sha256='p', execution=fast.execution_plan(8)))
            with patch.object(fast, 'verify_run', return_value=checked), \
                 patch.object(fast.dpdp_gp, 'tree_hash', return_value=digest), \
                 patch.object(fast.exp, 'run_rollout', side_effect=rollout):
                with self.assertRaisesRegex(RuntimeError, 'repeated MONITORING_GAP'):
                    fast.evaluate_train(root, 'p', object(), 'probe')
            self.assertEqual(len(calls), 3)
            self.assertEqual(len(list((root/'rollouts'/'parallel_attempts').iterdir())), 2)
            self.assertFalse((root/'cache').exists())


if __name__ == '__main__':
    unittest.main()
