"""Instance 10 with R05's process workers, monitoring, retry and scheduling."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import gp_dpdp_100_pop100_fast_runner as fast
import gp_dpdp_100_pop100_instance10_runner as instance10

exp = fast.exp
trainer = fast.trainer
RUN = trainer.RUNS/'dpdp_instance10_pop100_train75_no_validation_depth8_seed42_r02'


def timing_profile(reference=instance10.RUN):
    checked = instance10.verify_run(reference)
    protocol = checked['protocol']
    durations = {}
    for path in (reference/'rollouts'/'train').glob('*/rollout_summary.json'):
        summary = exp.read_json(path)
        if (summary.get('protocol_sha256') != protocol['protocol_sha256']
                or summary.get('tree_sha256') != path.parent.name
                or summary.get('partition') != 'train' or summary.get('policy') != 'gp'):
            raise ValueError(f'Instance 10 timing provenance mismatch: {path}')
        seconds = float(summary.get('total_evaluator_wall_seconds') or 0)
        if summary.get('valid') and seconds > 0:
            durations[path.parent.name] = seconds
    if not durations:
        raise ValueError('no completed Instance 10 training times')
    return dict(source_run_directory=str(reference),
                source_protocol_sha256=protocol['protocol_sha256'],
                evaluation_fingerprint=checked['evaluation_fingerprints']['gp:train'],
                seconds_by_tree_sha256=durations)


def verify_run(run_dir):
    checked = fast.verify_run(run_dir)
    if checked['config']['dataset']['instance_id'] != 10:
        raise ValueError('wrong instance')
    if checked['protocol'].get('fast_instance_runner_sha256') != exp.sha(__file__):
        raise ValueError('Instance 10 fast runner changed after protocol lock')
    if checked['protocol'].get('instance_runner_sha256') != exp.sha(instance10.__file__):
        raise ValueError('Instance 10 setup/finalizer changed after protocol lock')
    return checked


def prepare_run(run_dir=RUN, workers=16):
    plan = fast.execution_plan(workers, timing_profile())
    original_digest = trainer.digest_json

    def digest_with_execution(value):
        if (isinstance(value, dict) and value.get('schema') == trainer.PROTOCOL_SCHEMA
                and 'config_sha256' in value):
            if plan['timing_profile']['evaluation_fingerprint'] != value['evaluation_fingerprints']['gp:train']:
                raise ValueError('Instance 10 Train fingerprint differs from timing profile')
            value['execution'] = plan
            value['fast_instance_runner_sha256'] = exp.sha(__file__)
        return original_digest(value)

    with patch.object(trainer, 'digest_json', digest_with_execution):
        result = instance10.prepare_run(run_dir)
    verify_run(run_dir)
    return dict(result, workers=workers, timing_profile_tree_count=len(
        plan['timing_profile']['seconds_by_tree_sha256']))


def resume_run(run_dir=RUN, max_train_members=None):
    checked = verify_run(run_dir)
    state = exp.read_json(Path(run_dir)/'official_training'/'resume_checkpoint.json')
    if state['phase'] == 'COMPLETE':
        return exp.read_json(Path(run_dir)/'official_training'/'training_result.json')
    with patch.object(trainer, 'write_final_result', instance10.write_final_result):
        return fast.resume_run(run_dir, max_train_members)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'resume', 'status'))
    parser.add_argument('--run-dir', type=Path, default=RUN)
    parser.add_argument('--max-train-members', type=int)
    args = parser.parse_args()
    if args.max_train_members is not None and (args.action != 'resume' or args.max_train_members < 1):
        parser.error('--max-train-members requires resume and a positive value')
    if args.action == 'prepare':
        result = prepare_run(args.run_dir)
    elif args.action == 'resume':
        result = resume_run(args.run_dir, args.max_train_members)
    else:
        checked = verify_run(args.run_dir)
        state = exp.read_json(args.run_dir/'official_training'/'resume_checkpoint.json')
        progress = args.run_dir/'official_training'/'worker_progress.json'
        result = dict(phase=state['phase'], generation=state['generation'],
            next_member=state['next_member'], workers=checked['protocol']['execution']['train_workers'],
            worker_progress=exp.read_json(progress) if progress.exists() else None)
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == '__main__':
    main()
