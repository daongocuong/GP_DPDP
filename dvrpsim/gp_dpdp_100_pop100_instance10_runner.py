"""Run the Pop100 Train75 protocol against the pinned Xingtian Instance 10."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import gp_dpdp_100_pop100_train75_runner as train75
from dpdp_dataset import rows, seconds, validate_instance


exp = train75.exp
INSTANCE_ID = 10
RUN = train75.RUNS/'dpdp_instance10_pop100_train75_no_validation_depth8_seed42_r01'
SPLIT_BASIS = 'first 75 chronological orders for Train; remaining 25 for Test'


def prepare_split(stage):
    inventory = exp.read_json(exp.SOURCE_INVENTORY)
    instance = inventory['instances'][str(INSTANCE_ID)]
    source = exp._source_paths(INSTANCE_ID)
    expected = {Path(row['file']).name: row['sha256'] for row in instance['files']}
    expected.update({name: row['sha256'] for name, row in inventory['common_csv_comparison'].items()})
    hashes = {name: exp.sha(path) for name, path in source.items()}
    if not inventory['all_verified'] or any(hashes[name] != expected[path.name]
                                            for name, path in source.items()):
        raise ValueError('Instance 10 data do not match the pinned Xingtian inventory')
    raw = validate_instance(source['orders'].parent, exp.BENCHMARK)
    orders = sorted(rows(source['orders'], 'order'),
                    key=lambda row: (seconds(row['creation_time']), row['order_id']))
    if len({row['order_id'] for row in orders}) != 100 or raw['original_orders'] != 100:
        raise ValueError('Instance 10 must contain 100 distinct original orders')
    train, test = orders[:75], orders[75:]
    if seconds(train[-1]['creation_time']) >= seconds(test[0]['creation_time']):
        raise ValueError('The 75/25 boundary would split orders with identical release times')

    partitions = {}
    for name, part in (('train', train), ('test', test)):
        folder = stage/'data'/name
        folder.mkdir(parents=True)
        train75._write_orders(folder/'orders.csv', part)
        (folder/'vehicle_info_5.csv').write_bytes(source['vehicles'].read_bytes())
        loaded = validate_instance(folder, exp.BENCHMARK)
        partitions[name] = exp._partition_summary(name, part, folder, loaded)

    split = dict(
        schema='dpdp-100-temporal-split-train75-test25-v1',
        source=dict(repository='huawei-noah/xingtian', commit=inventory['commit'],
                    benchmark_instance_id=INSTANCE_ID, source_not_subset=True,
                    original_order_file=str(source['orders']), original_vehicle_file=str(source['vehicles']),
                    order_sha256=hashes['orders'], vehicle_sha256=hashes['vehicles'],
                    route_sha256=hashes['routes'], factory_sha256=hashes['factories'],
                    source_manifest_sha256=exp.sha(exp.SOURCE_INVENTORY)),
        selection_rule=dict(basis=SPLIT_BASIS, ordered_by=['creation_time', 'order_id']),
        dimensions=dict(original_orders=100, items=raw['items_after_loader'], vehicles=raw['vehicles'],
                        factories=raw['factories'], capacity=raw['capacity']),
        temporal_split=dict(basis=SPLIT_BASIS, ratios=dict(train='0.75', test='0.25'),
                            identical_release_timestamps_kept_together=True,
                            independent_rollouts=True, fleet_reset_between_partitions=True,
                            no_cross_partition_carryover=True),
        full_instance_release_distribution=exp._release_stats(orders),
        partitions=partitions,
    )
    exp.write_new(stage/'temporal_split_manifest.json', split)
    return split


def verify_run(run_dir, *, check_namespace=True):
    checked = train75.verify_run(run_dir, check_namespace=check_namespace)
    if checked['config']['dataset']['instance_id'] != INSTANCE_ID:
        raise ValueError('The locked benchmark is not Instance 10')
    if checked['protocol']['instance_runner_sha256'] != exp.sha(__file__):
        raise ValueError('The Instance 10 runner changed after protocol lock')
    return checked


def prepare_run(run_dir):
    run_dir = Path(run_dir).resolve()
    if run_dir.exists():
        raise FileExistsError(f'preserving existing run: {run_dir}')
    old_config, _, _, _ = train75._verify_historical_protocol(train75.REFERENCE_RUN)
    source_hashes = train75.current_source_hashes()
    with TemporaryDirectory(prefix=f'.{run_dir.name}.staging_', dir=train75.RUNS) as folder:
        stage = Path(folder)/'run'
        for name in ('trees', 'cache', 'rollouts', 'official_training'):
            (stage/name).mkdir(parents=True)
        split = prepare_split(stage)
        config = train75.build_config(old_config, run_dir, source_hashes)
        config['dataset'] = dict(instance_id=INSTANCE_ID, original_orders=100,
                                 source_commit=split['source']['commit'],
                                 source_order_sha256=split['source']['order_sha256'])
        config['temporal_split']['basis'] = SPLIT_BASIS
        config['evaluation']['vnsme_scope'] = 'one new VNSME rollout on the Instance 10 Test partition'
        exp.write_new(stage/'experiment_config.json', config)
        exp.write_new(stage/'preflight_tree_limits.json', train75.preflight_tree_limits())
        _, _, g0 = train75.save_g0(stage, config)
        fingerprints = train75.evaluation_fingerprints(config, split)
        exp.write_new(stage/'baseline_reference.json', dict(
            baseline_status='PENDING_LOCAL_TEST', rollout_evaluation_fingerprint=fingerprints['vnsme:test']))
        exp.write_new(stage/'baseline_reuse_evidence.json', dict(reused=False, instance_id=INSTANCE_ID))
        exp.write_new(stage/'imported_cache_manifest.json', dict(imported_entry_count=0, entries=[]))
        protocol = dict(
            schema=train75.PROTOCOL_SCHEMA,
            config_sha256=train75.digest_json(config),
            temporal_split_manifest_sha256=exp.sha(stage/'temporal_split_manifest.json'),
            g0_population_manifest_sha256=exp.sha(stage/'g0_population_manifest.json'),
            source_manifest_sha256=split['source']['source_manifest_sha256'],
            source_sha256=source_hashes,
            orchestration_source_sha256=exp.sha(train75.__file__),
            instance_runner_sha256=exp.sha(__file__),
            evaluation_fingerprints=fingerprints,
            evolution_fingerprint=train75.evolution_fingerprint(config, fingerprints),
            baseline_reference_sha256=exp.sha(stage/'baseline_reference.json'),
            baseline_reuse_evidence_sha256=exp.sha(stage/'baseline_reuse_evidence.json'),
            imported_cache_manifest_sha256=exp.sha(stage/'imported_cache_manifest.json'),
            preflight_tree_limits_sha256=exp.sha(stage/'preflight_tree_limits.json'),
            limits=dict(max_depth=8, max_nodes=None, root_depth=0),
            validation=dict(enabled=False, evaluations=0, partition_present=False),
            baseline=dict(status='PENDING_LOCAL_TEST', planned_vnsme_test_evaluations=1),
            protocol_locked_before_rollout=True,
        )
        protocol['protocol_sha256'] = train75.digest_json(protocol)
        exp.write_new(stage/'protocol.json', protocol)
        (stage/'protocol.sha256').write_text(protocol['protocol_sha256']+'\n', encoding='ascii')
        exp.write_new(stage/'cache'/'train.json', dict(protocol_sha256=protocol['protocol_sha256'],
                     evaluation_fingerprint=fingerprints['gp:train'], entries={}))
        train75.initial_checkpoint(stage, protocol, g0, final_directory=run_dir)
        verify_run(stage, check_namespace=False)
        stage.rename(run_dir)
    verify_run(run_dir)
    return dict(status='PREPARED_G0_ONLY', instance_id=INSTANCE_ID, run_directory=str(run_dir),
                protocol_sha256=protocol['protocol_sha256'],
                partitions={name: {k: part[k] for k in ('original_orders', 'items', 'vehicles')}
                            for name, part in split['partitions'].items()})


def write_final_result(run_dir, state):
    checked = verify_run(run_dir)
    training = run_dir/'official_training'
    decision = exp.read_json(training/'selection_decision.json')
    print('Running VNSME on the 25-order Instance 10 Test partition.', flush=True)
    baseline = exp.run_rollout(run_dir, policy='vnsme', partition='test',
                               run_id='instance10_vnsme_test')
    if (baseline['protocol_sha256'] != state['protocol_sha256']
            or baseline['policy'] != 'vnsme' or baseline['partition'] != 'test'):
        raise ValueError('VNSME Test provenance mismatch')
    baseline['baseline_status'] = 'COMPLETED_LOCAL_TEST' if baseline['valid'] else 'FAILED_LOCAL_TEST'
    state['baseline_reference'] = baseline
    result = dict(
        status='COMPLETED' if baseline['valid'] else 'VNSME_TEST_INVALID', instance_id=INSTANCE_ID,
        protocol_sha256=state['protocol_sha256'], evaluation_fingerprints=checked['evaluation_fingerprints'],
        generations_completed=len(state['generation_history']), population_size=train75.POPULATION_SIZE,
        train_orders=75, test_orders=25, validation_rollouts=0,
        selected_train_J=decision['train_J'], selected_tree_sha256=decision['selected_tree_sha256'],
        selection_decision=decision, gp_test=state['gp_test'], baseline_reference=baseline,
        baseline_status=baseline['baseline_status'],
        cache_statistics=dict(new_rollouts=state['new_rollouts'], within_run_hits=state['within_run_cache_hits']),
        gp_elapsed_wall_seconds=state['elapsed_wall_seconds'],
        vnsme_elapsed_wall_seconds=baseline['total_evaluator_wall_seconds'],
        completed_at_utc=train75.utc_now(),
    )
    exp.write_replace(training/'training_result.json', result)
    (run_dir/'REPORT.md').write_text('\n'.join([
        '# Pop100 Instance 10 (Train 75 / Test 25)', '',
        f"- Status: {result['status']}",
        f"- Train J: {result['selected_train_J']}",
        f"- GP Test J: {result['gp_test']['J']}",
        f"- VNSME Test J: {baseline['J']} ({baseline['baseline_status']})", '',
    ]), encoding='utf-8')
    return result


def resume_run(run_dir, train_workers, max_train_members):
    run_dir = Path(run_dir).resolve()
    verify_run(run_dir)
    checkpoint = run_dir/'official_training'/'resume_checkpoint.json'
    state = exp.read_json(checkpoint)
    if state['phase'] == 'COMPLETE' and not state.get('final_result_path'):
        with train75.latest.active_lock(run_dir):
            state = exp.read_json(checkpoint)
            result = write_final_result(run_dir, state)
            state['final_result_path'] = str(checkpoint.with_name('training_result.json'))
            exp.write_replace(checkpoint, state)
            return result
    # Use the shared trainer's finalization hook for the new Test baseline.
    with patch.object(train75, 'write_final_result', write_final_result):
        return train75.run_main(run_dir, train_workers=train_workers, max_train_members=max_train_members)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'resume'))
    parser.add_argument('--run-dir', type=Path, default=RUN)
    parser.add_argument('--train-workers', type=int, default=8)
    parser.add_argument('--max-train-members', type=int)
    args = parser.parse_args()
    if args.train_workers < 1 or (args.max_train_members is not None and (
            args.action != 'resume' or args.max_train_members < 1)):
        parser.error('worker count and resume member limit must be positive')
    if os.name == 'nt':
        from gp_dpdp_100_pop100_windows import write_replace
        exp.write_replace = write_replace
    result = (prepare_run(args.run_dir) if args.action == 'prepare'
              else resume_run(args.run_dir, args.train_workers, args.max_train_members))
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == '__main__':
    main()
