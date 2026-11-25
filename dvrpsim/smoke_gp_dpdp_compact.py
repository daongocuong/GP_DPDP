"""Compare both storage modes with one tiny synthetic GP generation on Windows."""
import argparse
import json
from pathlib import Path
import random
from unittest.mock import patch

import gp_dpdp_100_feasibility as exp
import gp_dpdp_100_pop100_runner as trainer
from dpdp_gp import Node, tree_hash
from dpdp_rollout_manifest import git_snapshot_path, read_manifest, store_git_metadata
from dpdp_v3_independent_audit import audit


def byte_count(path):
    return sum(f.stat().st_size for f in path.rglob('*') if f.is_file())


def prepare_smoke(run, compact):
    sources = trainer.current_source_hashes()
    config = dict(dataset=dict(instance_id=0, original_orders=1,
                               source_commit='synthetic', source_order_sha256='synthetic'),
                  gp=dict(population_size=7, evaluated_generations=1,
                          seed=42, features=trainer.FEATURES, primitives=trainer.PRIMITIVES,
                          elitism=1, tournament_size=3, crossover_probability=.8,
                          mutation_probability=.3, initial_depths=[2, 3, 4],
                          maximum_depth=5, maximum_nodes=63,
                          initialization='fixed synthetic trees', fitness='minimize independently verified J',
                          generation_labels=['G0'], breeding_transitions=0),
                  source=dict(source_sha256=sources),
                  evaluation=dict(simulator_seed=0, time_slot_seconds=600,
                                  decision_timeout_seconds=10, rollout_timeout_seconds=25,
                                  runner_wall_guard_seconds=20, simulation_horizon_seconds=86400))
    if compact:
        config['artifact_storage'] = 'compact'
    exp.write_new(run/'experiment_config.json', config)
    input_dir = run.parent/'input'
    manifest = dict(source=dict(route_sha256=exp.sha(input_dir/'route_info.csv'),
                                factory_sha256=exp.sha(input_dir/'factory_info.csv')),
                    partitions={})
    for part in exp.SPLITS:
        folder = run/'data'/part
        folder.mkdir(parents=True)
        for name in ('orders.csv', 'vehicle_info_5.csv'):
            (folder/name).write_bytes((input_dir/name).read_bytes())
        manifest['partitions'][part] = dict(original_orders=1, items=1,
            orders_sha256=exp.sha(folder/'orders.csv'),
            vehicles_sha256=exp.sha(folder/'vehicle_info_5.csv'))
    exp.write_new(run/'temporal_split_manifest.json', manifest)
    trees = [Node('const', i) for i in (5, 2, 9, 7, 4, 1, 2)]
    members = []
    (run/'trees').mkdir()
    for i, tree in enumerate(trees):
        exp.save_tree(run/'trees'/f'g0_m{i:02d}.json', tree, limits=trainer.LIMITS)
        members.append(dict(member=i, canonical_sha256=tree_hash(tree)))
    exp.write_new(run/'g0_population_manifest.json', dict(members=members,
                  gp_random_state=random.Random(42).getstate()))
    exp.write_new(run/'baseline_reference.json', dict(baseline_status='NOT_RUN_SYNTHETIC_SMOKE'))
    exp.write_new(run/'imported_cache_manifest.json', dict(entries=[]))
    fps = trainer.evaluation_fingerprints(config, manifest)
    protocol = dict(schema='dpdp-gp-100-pop100-official-protocol-v1',
        source_sha256=sources, orchestration_source_sha256=trainer.sha(trainer.__file__),
        config_sha256=trainer.digest_json(config), temporal_split_manifest_sha256=exp.sha(run/'temporal_split_manifest.json'),
        g0_population_manifest_sha256=exp.sha(run/'g0_population_manifest.json'),
        baseline_reference_sha256=exp.sha(run/'baseline_reference.json'),
        imported_cache_manifest_sha256=exp.sha(run/'imported_cache_manifest.json'),
        evaluation_fingerprints=fps, evolution_fingerprint=trainer.evolution_fingerprint(config, fps))
    protocol['protocol_sha256'] = trainer.digest_json(protocol)
    exp.write_new(run/'protocol.json', protocol)
    (run/'protocol.sha256').write_text(protocol['protocol_sha256']+'\n', encoding='ascii')
    exp.write_new(run/'cache'/'train.json', dict(entries={}, protocol_sha256=protocol['protocol_sha256'],
                  evaluation_fingerprint=fps['gp:train']))
    (run/'official_training').mkdir()
    (run/'official_training'/'training_trace.jsonl').touch()
    trainer.initial_checkpoint(run)
    return trees


def inspect_manifests(root):
    root.mkdir()
    paths = []
    for i, diff in enumerate(('line 1\r\n', 'line 1\r\n', 'different\n')):
        p = root/'rollouts'/'train'/str(i)/'runner'/'manifest.json'
        data = dict(tracked_diff=diff, git_status=f'working tree status {i}')
        store_git_metadata(p, data)
        exp.write_new(p, data)
        inline = read_manifest(p, inline_git=True)
        assert inline['tracked_diff'] == diff and inline['git_status'] == f'working tree status {i}'
        paths.append(p)
    assert len(list((root/'git_diffs').glob('*.diff'))) == 2
    assert len(list((root/'git_statuses').glob('*.status'))) == 3
    old = root/'old.json'
    exp.write_new(old, dict(tracked_diff='old inline diff'))
    assert read_manifest(old)['tracked_diff'] == 'old inline diff'
    blob = git_snapshot_path(paths[-1], read_manifest(paths[-1])['tracked_diff_ref']['sha256'], 'tracked_diff')
    for expected in ('SHA-256 mismatch', 'cannot read referenced'):
        if expected == 'SHA-256 mismatch':
            blob.write_text('modified', encoding='utf-8')
        else:
            blob.unlink()
        try:
            read_manifest(paths[-1])
        except ValueError as exc:
            assert expected in str(exc)
        else:
            raise AssertionError(expected)


def smoke(root):
    root.mkdir(parents=True, exist_ok=False)
    input_dir = root/'input'
    input_dir.mkdir()
    csv_inputs = {
        'factory_info.csv': 'factory_id,longitude,latitude,port_num\nA,0,0,2\nB,1,1,2\n',
        'route_info.csv': 'route_code,start_factory_id,end_factory_id,distance,time\na,A,B,1,60\nb,B,A,1,60\n',
        'vehicle_info_5.csv': 'car_num,capacity,operation_time,gps_id\nV_1,15,24,G_1\n',
        'orders.csv': 'order_id,q_standard,q_small,q_box,demand,creation_time,committed_completion_time,load_time,unload_time,pickup_id,delivery_id\nO1,1,0,0,1,00:00:30,04:00:00,240,240,A,B\n',
    }
    for name, content in csv_inputs.items():
        (input_dir/name).write_text(content, encoding='ascii')
    inspect_manifests(root/'manifest_checks')
    full, compact = root/'full', root/'compact'
    retained_failure = compact/'rollouts'/'train'/('a'*64)
    retained_pending = compact/'rollouts'/'train'/('b'*64)
    before = {}
    real_unlink = Path.unlink
    interrupted = False

    def interrupt_unlink(path, *args, **kwargs):
        nonlocal interrupted
        if compact in path.parents and path.name == 'commitments.json' and not interrupted:
            interrupted = True
            raise KeyboardInterrupt('synthetic interruption after first evidence file was removed')
        return real_unlink(path, *args, **kwargs)

    real_compact = exp.compact_train_rollouts

    def measure_then_compact(run, protocol, candidates):
        before.setdefault(run, byte_count(run/'rollouts'/'train'))
        return real_compact(run, protocol, candidates)

    with patch.multiple(trainer, POPULATION_SIZE=7, GENERATIONS=1), patch.object(exp, 'BENCHMARK', input_dir):
        prepare_smoke(full, False)
        trees = prepare_smoke(compact, True)
        for path in (retained_failure, retained_pending):
            exp.write_new(path/'runner'/'failure.json', dict(reason='synthetic failure fixture'))
        exp.write_new(retained_failure/'rollout_summary.json', dict(status='TIMEOUT'))
        full_result = trainer.run_main(full)
        with patch.object(exp, 'compact_train_rollouts', side_effect=measure_then_compact):
            with patch.object(Path, 'unlink', interrupt_unlink):
                try:
                    trainer.run_main(compact)
                except KeyboardInterrupt:
                    pass
            assert interrupted
            phase = exp.read_json(compact/'official_training'/'resume_checkpoint.json')['phase']
            assert phase == 'VALIDATION'
            assert any(exp.read_json(p)['status'] == 'compacting'
                       for p in compact.glob('rollouts/train/*/retention.json'))
            result = trainer.run_main(compact, resume=True)
            assert trainer.run_main(compact, resume=True) == result
        for path in (retained_failure, retained_pending):
            assert (path/'runner'/'failure.json').is_file()
        retention = exp.read_json(compact/'official_training'/'train_retention.json')
        nonfinal = [h for h, row in retention['rollouts'].items() if row['status'] == 'compacted']
        assert len(nonfinal) == 1 and len(retention['candidates']) == 5
        assert all(r['status'] == 'replay_files_present' for r in retention['candidates'].values())
        tree = next(t for t in trees if tree_hash(t) == nonfinal[0])
        cached = exp.evaluate_cached(compact, 'train', tree, 'cache-check-after-compaction')
        assert cached['cache_hit'] and cached['feasibility_status'] == 'PASS'
        assert audit(compact/'rollouts'/'train'/nonfinal[0]/'runner', {}, policy='gp')['status'] == 'UNVERIFIABLE'

    def results(run, final):
        generation = final['generation_summaries'][0]
        candidates = exp.read_json(run/'official_training'/'validation_candidates.json')['candidates']
        return dict(train=[(m['tree_sha256'], m['train_J'], m['status']) for m in generation['members']],
                    candidates=candidates,
                    validation=[(v['tree_sha256'], v['validation_J']) for v in final['validation_candidates']],
                    selected=final['selected_tree_sha256'], test_J=final['gp_test']['J'])

    measurements = dict(full_train_bytes=byte_count(full/'rollouts'/'train'),
        compact_train_before_bytes=before[compact],
        compact_train_after_bytes=byte_count(compact/'rollouts'/'train'),
        shared_diff_bytes=byte_count(compact/'git_diffs'),
        shared_status_bytes=byte_count(compact/'git_statuses'),
        full_run_bytes=byte_count(full), compact_run_bytes=byte_count(compact))
    assert results(full, full_result) == results(compact, result)
    assert measurements['compact_run_bytes'] < measurements['full_run_bytes']
    print(json.dumps(dict(status='PASS', measurements=measurements, results=results(compact, result)), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='new directory for both tiny runs')
    smoke(parser.parse_args().output.resolve())
