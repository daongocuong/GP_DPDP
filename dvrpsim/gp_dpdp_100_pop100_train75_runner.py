"""Pop100 Instance 9 runner: merged Train 75/Test 25, no Validation, depth cap 8.

This orchestration reuses the current optimized Pop100 breeder, rollout cache,
checkpointing, artifact guards and supervisor. It locks a new protocol because
the Train partition and tree limits differ from earlier runs.
"""
import argparse
import csv
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time

import dpdp_gp
import gp_dpdp_100_feasibility as exp
import gp_dpdp_100_pop100_runner as latest
from dpdp_contract import EXECUTION_CONTRACT
from dpdp_dataset import rows, seconds, validate_instance
from dpdp_gp import Limits, Node, TreeError, TreeRanker, canonical, tree_hash, validate_tree


ROOT = exp.ROOT
RUNS = ROOT/'gp_runs'
REFERENCE_RUN = RUNS/'dpdp_100_orders_pop100_g10_seed42_r06'
RUN_BASENAME = 'dpdp_100_orders_pop100_train75_no_validation_depth8_seed42'
POPULATION_SIZE = 100
GENERATIONS = 10
GP_SEED = 42
SIMULATOR_SEED = 0
LIMITS = Limits(max_depth=8, max_nodes=None)
CHECKPOINT_SCHEMA = 'dpdp-gp-100-pop100-train75-checkpoint-v1'
PROTOCOL_SCHEMA = 'dpdp-gp-100-pop100-train75-no-validation-depth8-v1'
EVALUATION_SCHEMA = 'dpdp-rollout-evaluation-fingerprint-v2'
EVOLUTION_SCHEMA = 'dpdp-gp-evolution-fingerprint-v2'
VNSME_SEMANTIC_SOURCE_FILES = (
    'dpdp_contract.py',
    'dpdp_v3_supervisor.py',
    'examples/case_studies/dpdp/dpdp_main.py',
    'examples/case_studies/dpdp/dpdp_problemdata.py',
    'examples/case_studies/dpdp/dpdp_routing.py',
    'src/baselines/vnsme.py',
    'build_vnsme.py',
    'third_party/vnsme/build_manifest.json',
    'third_party/vnsme/original/main_algorithm.java',
)

# The feasibility module's rollout entry points use this split inventory. The
# mutation is local to this dedicated runner process and never changes old runs.
exp.SPLITS = ('train', 'test')
exp.LIMITS = LIMITS
latest.LIMITS = LIMITS


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest_json(value):
    return hashlib.sha256(exp.canonical_json(value).encode('utf-8')).hexdigest()


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def tupleize(value):
    return tuple(tupleize(item) for item in value) if isinstance(value, list) else value


def current_source_hashes():
    return {name: sha(ROOT/name) for name in exp.SOURCE_FILES}


def choose_run_directory(requested=None):
    if requested:
        return Path(requested).resolve()
    base = RUNS/f'{RUN_BASENAME}_r01'
    if not base.exists():
        return base
    revision = 2
    while True:
        candidate = RUNS/f'{RUN_BASENAME}_r{revision:02d}'
        if not candidate.exists():
            return candidate
        revision += 1


def evaluation_payload(config, manifest, policy, partition, source_hashes=None):
    part = manifest['partitions'][partition]
    evaluation = config['evaluation']
    source_hashes = source_hashes or config['source']['source_sha256']
    payload = dict(
        schema=EVALUATION_SCHEMA,
        policy=policy,
        partition=partition,
        instance_id=config['dataset']['instance_id'],
        source_commit=config['dataset']['source_commit'],
        original_order_sha256=config['dataset']['source_order_sha256'],
        partition_order_sha256=part['orders_sha256'],
        vehicle_sha256=part['vehicles_sha256'],
        route_sha256=manifest['source']['route_sha256'],
        factory_sha256=manifest['source']['factory_sha256'],
        simulator_seed=evaluation['simulator_seed'],
        time_slot_seconds=evaluation['time_slot_seconds'],
        decision_timeout_seconds=evaluation['decision_timeout_seconds'],
        rollout_timeout_seconds=evaluation['rollout_timeout_seconds'],
        runner_wall_guard_seconds=evaluation['runner_wall_guard_seconds'],
        simulation_horizon_seconds=evaluation['simulation_horizon_seconds'],
        execution_contract=EXECUTION_CONTRACT,
        objective='raw independently verified total_score J; minimize',
        no_partial_or_invalid_J=True,
        source_sha256=source_hashes,
    )
    if policy == 'gp':
        payload.update(features=list(config['gp']['features']),
                       primitives=list(config['gp']['primitives']),
                       numeric_policy=dpdp_gp.NUMERIC_POLICY,
                       tree_limits=dict(max_depth=8, max_nodes=None))
    else:
        payload['vnsme_epoch_budget_seconds'] = 600
    return payload


def evaluation_fingerprints(config, manifest):
    current = config['source']['source_sha256']
    vnsme_sources = {name: current[name] for name in VNSME_SEMANTIC_SOURCE_FILES}
    return {
        'gp:train': digest_json(evaluation_payload(config, manifest, 'gp', 'train')),
        'gp:test': digest_json(evaluation_payload(config, manifest, 'gp', 'test')),
        'vnsme:test': digest_json(evaluation_payload(
            config, manifest, 'vnsme', 'test', source_hashes=vnsme_sources)),
    }


def evolution_fingerprint(config, fingerprints):
    gp = config['gp']
    return digest_json(dict(
        schema=EVOLUTION_SCHEMA,
        population_size=gp['population_size'],
        evaluated_generations=gp['evaluated_generations'],
        generation_labels=gp['generation_labels'],
        seed=gp['seed'],
        elitism=gp['elitism'],
        tournament_size=gp['tournament_size'],
        crossover_probability=gp['crossover_probability'],
        mutation_probability=gp['mutation_probability'],
        initial_depths=gp['initial_depths'],
        maximum_depth=gp['maximum_depth'],
        initialization=gp['initialization'],
        fitness=gp['fitness'],
        selection=gp['selection'],
        evaluation_fingerprints=fingerprints,
    ))


def full_tree(depth):
    if depth == 0:
        return Node('const', 0.001)
    child = full_tree(depth-1)
    return Node('+', args=(child, child))


def preflight_tree_limits():
    """Prove an unrestricted-by-node-count depth-8 model saves, loads and scores."""
    tree8 = full_tree(8)
    nodes, depth = validate_tree(tree8, LIMITS)
    if (nodes, depth) != (511, 8):
        raise ValueError(f'depth-8/no-node-cap preflight shape mismatch: {nodes}/{depth}')
    features = {name: 0.0 for name in dpdp_gp.FEATURES}
    score = TreeRanker(tree8)(features)
    with tempfile.TemporaryDirectory(prefix='pop100_train75_depth_preflight_', dir=RUNS) as folder:
        model = Path(folder)/'depth8_511_nodes.json'
        dpdp_gp.save_tree(model, tree8, training={'preflight': True}, limits=LIMITS)
        loaded, payload = dpdp_gp.load_tree(model)
        if tree_hash(loaded) != tree_hash(tree8) or payload['nodes'] != 511 or payload['depth'] != 8:
            raise ValueError('depth-8 tree save/load round trip failed')
        if TreeRanker(loaded)(features) != score:
            raise ValueError('depth-8 tree score changed after load')
    tree9 = full_tree(9)
    for operation, call in (
        ('validate', lambda: validate_tree(tree9, LIMITS)),
        ('save', lambda: dpdp_gp.save_tree(RUNS/'_must_not_exist_depth9.json', tree9,
                                           limits=LIMITS)),
        ('score', lambda: TreeRanker(tree9)),
    ):
        try:
            call()
        except TreeError:
            continue
        finally:
            (RUNS/'_must_not_exist_depth9.json').unlink(missing_ok=True)
        raise ValueError(f'depth-9 tree was accepted by {operation}')
    return dict(status='PASS', depth8=dict(depth=depth, nodes=nodes, score=score,
                save_load_score_round_trip=True, max_nodes=None),
                depth9=dict(validate_rejected=True, save_rejected=True, score_rejected=True),
                root_depth=0)


def _write_orders(path, order_rows):
    with Path(path).open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(order_rows[0]))
        writer.writeheader()
        writer.writerows(order_rows)


def prepare_partitions(stage, old_manifest):
    old_train = rows(REFERENCE_RUN/'data'/'train'/'orders.csv', 'order')
    old_validation = rows(REFERENCE_RUN/'data'/'validation'/'orders.csv', 'order')
    old_test = rows(REFERENCE_RUN/'data'/'test'/'orders.csv', 'order')
    combined = sorted(old_train+old_validation,
                      key=lambda row: (seconds(row['creation_time']), row['order_id']))
    test = sorted(old_test, key=lambda row: (seconds(row['creation_time']), row['order_id']))
    expected_train_ids = set(old_manifest['partitions']['train']['order_ids']) | set(
        old_manifest['partitions']['validation']['order_ids'])
    expected_test_ids = set(old_manifest['partitions']['test']['order_ids'])
    if (len(combined) != 75 or len({row['order_id'] for row in combined}) != 75
            or {row['order_id'] for row in combined} != expected_train_ids
            or len(test) != 25 or {row['order_id'] for row in test} != expected_test_ids):
        raise ValueError('old 55/20/25 partition membership changed')
    train_releases = [seconds(row['creation_time']) for row in combined]
    if train_releases != sorted(train_releases):
        raise ValueError('merged Train orders are not chronological')
    if sha(REFERENCE_RUN/'data'/'test'/'orders.csv') != old_manifest['partitions']['test']['orders_sha256']:
        raise ValueError('reference Test file is not bound to the locked split manifest')

    part_rows = {}
    for name, part in (('train', combined), ('test', test)):
        folder = stage/'data'/name
        folder.mkdir(parents=True)
        if name == 'train':
            _write_orders(folder/'orders.csv', part)
            (folder/'vehicle_info_5.csv').write_bytes(
                (REFERENCE_RUN/'data'/'train'/'vehicle_info_5.csv').read_bytes())
        else:
            # Keep the exact old Test CSV bytes and fleet file.
            (folder/'orders.csv').write_bytes((REFERENCE_RUN/'data'/'test'/'orders.csv').read_bytes())
            (folder/'vehicle_info_5.csv').write_bytes(
                (REFERENCE_RUN/'data'/'test'/'vehicle_info_5.csv').read_bytes())
        loaded = validate_instance(folder, exp.BENCHMARK)
        part_rows[name] = exp._partition_summary(name, part, folder, loaded)
    if (part_rows['test']['orders_sha256'] != old_manifest['partitions']['test']['orders_sha256']
            or part_rows['test']['vehicles_sha256'] != old_manifest['partitions']['test']['vehicles_sha256']):
        raise ValueError('Test partition bytes differ from the old 25-order Test')

    source = deepcopy(old_manifest['source'])
    split = dict(
        schema='dpdp-100-temporal-split-train75-test25-v1',
        source=source,
        selection_rule=dict(
            basis='preserve old temporal split membership; concatenate old Train and Validation',
            original_train_orders=55,
            original_validation_orders=20,
            merged_train_orders=75,
            preserved_test_orders=25,
            train_sorted_by=['creation_time', 'order_id'],
            test_order_ids_preserved=True,
        ),
        dimensions=dict(original_orders=100, items=old_manifest['dimensions']['items'],
                        vehicles=old_manifest['dimensions']['vehicles'],
                        factories=old_manifest['dimensions']['factories'],
                        active_factories=old_manifest['dimensions']['active_factories'],
                        factory_ids_in_network=old_manifest['dimensions']['factory_ids_in_network']),
        temporal_split=dict(
            basis='chronological merge of previously locked Train and Validation intervals',
            ratios=dict(train='0.75', test='0.25'),
            identical_release_timestamps_kept_together=True,
            independent_rollouts=True, fleet_reset_between_partitions=True,
            no_cross_partition_carryover=True,
            original_split_manifest_sha256=sha(REFERENCE_RUN/'temporal_split_manifest.json'),
        ),
        full_instance_release_distribution=old_manifest['full_instance_release_distribution'],
        partitions=part_rows,
    )
    exp.write_new(stage/'temporal_split_manifest.json', split)
    return split, dict(train_ids=[r['order_id'] for r in combined],
                       test_ids=[r['order_id'] for r in test],
                       train_source_ids=dict(old_train=len(old_train), old_validation=len(old_validation)),
                       test_orders_sha256=part_rows['test']['orders_sha256'])


def _verify_historical_protocol(old_run):
    config, manifest, g0, protocol = exp.verify_locked_run(old_run, check_current_source=False)
    for split in ('train', 'validation', 'test'):
        info = manifest['partitions'][split]
        folder = old_run/'data'/split
        if (sha(folder/'orders.csv') != info['orders_sha256']
                or sha(folder/'vehicle_info_5.csv') != info['vehicles_sha256']):
            raise ValueError(f'historical {split} partition hash mismatch')
    if protocol.get('schema') != 'dpdp-gp-100-pop100-official-protocol-v1':
        raise ValueError('unexpected historical Pop100 protocol')
    if (config['dataset']['instance_id'] != 9
            or [manifest['partitions'][x]['original_orders'] for x in ('train', 'validation', 'test')]
               != [55, 20, 25]):
        raise ValueError('historical run is not the expected Instance 9 55/20/25 split')
    return config, manifest, g0, protocol


def verify_reusable_vnsme(old_config, old_manifest, old_protocol, split, current_hashes):
    baseline = exp.read_json(REFERENCE_RUN/'baseline_reference.json')
    baseline_summary_path = Path(baseline['source_summary_path']).resolve()
    baseline_runner_path = Path(baseline['source_runner_result_path']).resolve()
    if exp.sha(REFERENCE_RUN/'baseline_reference.json') != old_protocol['baseline_reference_sha256']:
        raise ValueError('historical VNSME reference file does not match Pop100 protocol')
    if not baseline_summary_path.is_file() or not baseline_runner_path.is_file():
        raise ValueError('historical VNSME Test artifacts are missing')
    if (sha(baseline_summary_path) != baseline['source_summary_sha256']
            or sha(baseline_runner_path) != baseline['source_runner_result_sha256']):
        raise ValueError('historical VNSME Test artifact hashes changed')

    semantic_diffs = {name: dict(historical=old_protocol['source_sha256'].get(name),
                                 current=current_hashes.get(name))
                      for name in VNSME_SEMANTIC_SOURCE_FILES
                      if old_protocol['source_sha256'].get(name) != current_hashes.get(name)}
    if semantic_diffs:
        raise ValueError(f'VNSME behavior source changed: {semantic_diffs}')
    for key in ('simulator_seed', 'time_slot_seconds', 'decision_timeout_seconds',
                'rollout_timeout_seconds', 'runner_wall_guard_seconds',
                'simulation_horizon_seconds'):
        if old_config['evaluation'][key] != dict(
                simulator_seed=SIMULATOR_SEED, time_slot_seconds=600,
                decision_timeout_seconds=600, rollout_timeout_seconds=3600,
                runner_wall_guard_seconds=3660, simulation_horizon_seconds=604800)[key]:
            raise ValueError(f'VNSME evaluation condition changed: {key}')
    if (split['partitions']['test']['orders_sha256'] != old_manifest['partitions']['test']['orders_sha256']
            or split['partitions']['test']['vehicles_sha256']
               != old_manifest['partitions']['test']['vehicles_sha256']):
        raise ValueError('new Test inputs differ from historical VNSME Test inputs')

    summary = exp.read_json(baseline_summary_path)
    runner = exp.read_json(baseline_runner_path)
    expected = dict(
        source_run_verified=baseline.get('baseline_status') == 'REUSED_VERIFIED',
        protocol_fingerprint=baseline.get('rollout_evaluation_fingerprint')
                             == old_protocol['evaluation_fingerprints']['vnsme:test'],
        summary_runner_artifact_hashes=True,
        completed=summary.get('status') == 'COMPLETED' and summary.get('valid') is True,
        policy_partition=summary.get('policy') == 'vnsme' and summary.get('partition') == 'test',
        feasibility=summary.get('feasibility_status') == 'PASS',
        independent_score=summary.get('independent_score_matches_runner') is True,
        no_timeout=summary.get('timeout_status') is None,
        full_test=summary.get('completed_orders') == 25 and summary.get('completed_items') == 34,
        runner_contract=runner.get('status') == 'COMPLETED' and runner.get('valid') is True
                        and runner.get('partial') is False and runner.get('contract_complete') is True
                        and runner.get('completed_original_orders') == 25
                        and runner.get('completed_items') == 34,
        test_order_bytes_preserved=(sha(REFERENCE_RUN/'data'/'test'/'orders.csv')
                                    == split['partitions']['test']['orders_sha256']),
        test_vehicle_bytes_preserved=(sha(REFERENCE_RUN/'data'/'test'/'vehicle_info_5.csv')
                                      == split['partitions']['test']['vehicles_sha256']),
        source_vnsme_semantics_unchanged=not semantic_diffs,
    )
    score = runner.get('score') or {}
    if score.get('total_score') != summary.get('J'):
        expected['runner_score_matches_summary'] = False
    else:
        expected['runner_score_matches_summary'] = True
    if not all(expected.values()):
        raise ValueError(f'historical VNSME Test is not reusable: {expected}')

    # Re-run the independent score and feasibility audit over saved evidence only.
    from verify_dpdp_score import verify as verify_score
    from dpdp_v3_independent_audit import audit
    runner_dir = baseline_runner_path.parent
    rescore = verify_score(runner_dir/'simulation.log',
        REFERENCE_RUN/'data'/'test'/'orders.csv',
        REFERENCE_RUN/'data'/'test'/'vehicle_info_5.csv', exp.BENCHMARK/'route_info.csv')
    audit_result = audit(runner_dir, dict(
        orders=str((REFERENCE_RUN/'data'/'test'/'orders.csv').resolve()),
        vehicles=str((REFERENCE_RUN/'data'/'test'/'vehicle_info_5.csv').resolve()),
        routes=str((exp.BENCHMARK/'route_info.csv').resolve())), policy='vnsme')
    if (str(rescore['total_score']) != str(summary['J'])
            or audit_result.get('status') != 'PASS'):
        raise ValueError(f'current independent audit rejects historical VNSME Test: {audit_result}')

    new_vnsme_fingerprint = digest_json(evaluation_payload(
        dict(old_config, source=dict(source_sha256=current_hashes)),
        split, 'vnsme', 'test', source_hashes={name: current_hashes[name]
                                               for name in VNSME_SEMANTIC_SOURCE_FILES}))
    # Reconstruct the same scoped fingerprint from the historical code pin.
    old_scoped = digest_json(evaluation_payload(
        old_config, old_manifest, 'vnsme', 'test',
        source_hashes={name: old_protocol['source_sha256'][name]
                       for name in VNSME_SEMANTIC_SOURCE_FILES}))
    if new_vnsme_fingerprint != old_scoped:
        raise ValueError('VNSME scoped evaluation fingerprint changed')

    baseline['baseline_status'] = 'REUSED_VERIFIED'
    baseline['historical_rollout_evaluation_fingerprint'] = baseline['rollout_evaluation_fingerprint']
    baseline['rollout_evaluation_fingerprint'] = new_vnsme_fingerprint
    baseline['current_independent_score'] = rescore
    baseline['current_independent_audit'] = audit_result
    baseline['verification_checks'] = dict(baseline.get('verification_checks', {}), **expected,
                                           current_independent_score=True,
                                           current_independent_audit=True,
                                           same_scoped_vnsme_evaluation=True)
    baseline['reuse_evidence'] = dict(
        same_test_order_and_vehicle_hashes=True,
        same_route_and_factory_hashes=(split['source']['route_sha256'] == old_manifest['source']['route_sha256']
                                       and split['source']['factory_sha256'] == old_manifest['source']['factory_sha256']),
        same_seed_timeouts_horizon=True,
        same_vnsme_runtime_sources=True,
        gp_only_source_changes_do_not_affect_vnsme=True,
        current_independent_score_and_audit_pass=True,
        vnsme_epoch_budget_seconds=600,
        source_run_directory=baseline['source_run_directory'],
    )
    return baseline, summary, dict(checks=expected, independent_score=rescore,
                                   independent_audit=audit_result,
                                   scoped_evaluation_fingerprint=new_vnsme_fingerprint,
                                   historical_full_fingerprint=old_protocol['evaluation_fingerprints']['vnsme:test'],
                                   unchanged_semantic_sources=list(VNSME_SEMANTIC_SOURCE_FILES),
                                   excluded_nonbehavioral_sources=dict(
                                       dpdp_gp='GP-only tree parser/ranker; VNSME policy does not construct or score GP trees',
                                       dpdp_feasibility='GP insertion feasibility; VNSME uses its locked Java policy',
                                       dpdp_insertion='GP candidate ranking; not invoked by VNSME policy',
                                       dpdp_schedule='independent post-run schedule replay; current audit is rerun and passes',
                                       dpdp_v3_independent_audit='evidence parser changes; current audit is rerun and passes',
                                       run_dpdp_insertion='shared Git metadata changes artifact storage only'))


def build_config(old_config, run_dir, source_hashes):
    config = deepcopy(old_config)
    config['schema'] = PROTOCOL_SCHEMA
    config['artifact_storage'] = 'gzip_verified_train'
    config['run_namespace'] = os.path.relpath(run_dir, ROOT)
    config['frozen_at_utc'] = utc_now()
    config['temporal_split'] = dict(ratios=[0.75, 0.25],
                                   basis='old Train plus old Validation, sorted by creation_time; old Test retained')
    gp = config['gp']
    gp['population_size'] = POPULATION_SIZE
    gp['evaluated_generations'] = GENERATIONS
    gp['generation_labels'] = [f'G{i}' for i in range(GENERATIONS)]
    gp['breeding_transitions'] = GENERATIONS-1
    gp['seed'] = GP_SEED
    gp['initial_depths'] = [2, 3, 4]
    gp['initialization'] = 'ramped half-and-half; 50 Full and 50 Grow; target depths 2,3,4'
    gp['maximum_depth'] = 8
    gp.pop('maximum_nodes', None)
    gp['selection'] = 'minimum Train J across valid unique trees from G0-G9; ties by node count, canonical tree'
    evaluation = config['evaluation']
    evaluation['simulator_seed'] = SIMULATOR_SEED
    evaluation.pop('validation', None)
    evaluation.pop('validation_top_k', None)
    evaluation['selection'] = gp['selection']
    evaluation['vnsme_scope'] = 'Test only; reuse verified historical Test result; no VNSME Train or Validation'
    config['source'] = dict(
        git_revision=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT,
                                             text=True, stderr=subprocess.DEVNULL).strip(),
        source_sha256=source_hashes,
        python=sys.version,
        executable=str(Path(sys.executable).resolve()),
        packages={name: importlib.metadata.version(name) for name in ('dvrpsim', 'simpy')},
    )
    return config


def save_g0(run_dir, config):
    rng, population, details = exp.initial_population(
        seed=GP_SEED, size=POPULATION_SIZE,
        depths=tuple(config['gp']['initial_depths']), limits=LIMITS)
    members = []
    counts = {str(depth): {'Full': 0, 'Grow': 0} for depth in config['gp']['initial_depths']}
    for member, (tree, detail) in enumerate(zip(population, details)):
        nodes, depth = validate_tree(tree, LIMITS)
        method = 'Full' if detail['full_method'] or detail['fallback'] else 'Grow'
        counts[str(depth)][method] += 1
        row = dict(detail)
        row.update(member=member, initialization_method=method, canonical=canonical(tree),
                   canonical_sha256=tree_hash(tree), nodes=nodes, depth=depth,
                   expression=tree.text())
        members.append(row)
        dpdp_gp.save_tree(run_dir/'trees'/f'g0_m{member:02d}.json', tree,
            training=dict(generation=0, member=member, gp_seed=GP_SEED,
                          initialization='ramped half-and-half'), limits=LIMITS)
    if sum(x['Full'] for x in counts.values()) != 50 or sum(x['Grow'] for x in counts.values()) != 50:
        raise ValueError(f'G0 Full/Grow total is not 50/50: {counts}')
    if any(int(d['depth']) != int(d['target_depth']) for d in members):
        raise ValueError('G0 contains a member outside its requested target depth')
    manifest = dict(
        schema='dpdp-gp-100-pop100-g0-ramped-half-and-half-depth8-v1',
        population_size=POPULATION_SIZE, gp_seed=GP_SEED,
        initialization=config['gp']['initialization'],
        initial_depths=list(config['gp']['initial_depths']),
        maximum_depth=8,
        distinct_tree_hash_count=len({row['canonical_sha256'] for row in members}),
        method_counts_by_depth=counts,
        duplicate_members=[dict(member=i, first_member=[r['canonical_sha256'] for r in members].index(row['canonical_sha256']),
                                tree_sha256=row['canonical_sha256'])
                           for i, row in enumerate(members)
                           if [r['canonical_sha256'] for r in members].index(row['canonical_sha256']) != i],
        members=members,
        gp_random_state=rng.getstate(),
    )
    exp.write_new(run_dir/'g0_population_manifest.json', manifest)
    return rng, population, manifest


def prepare_run(requested=None):
    run_dir = choose_run_directory(requested)
    if run_dir.exists():
        raise FileExistsError(f'preserving existing run directory: {run_dir}')
    RUNS.mkdir(parents=True, exist_ok=True)
    tree_preflight = preflight_tree_limits()
    old_config, old_manifest, _, old_protocol = _verify_historical_protocol(REFERENCE_RUN)
    source_hashes = current_source_hashes()
    staging = Path(tempfile.mkdtemp(prefix=f'.{run_dir.name}.staging_', dir=RUNS))
    try:
        for name in ('trees', 'cache', 'rollouts', 'official_training'):
            (staging/name).mkdir()
        split, split_membership = prepare_partitions(staging, old_manifest)
        baseline, baseline_summary, baseline_evidence = verify_reusable_vnsme(
            old_config, old_manifest, old_protocol, split, source_hashes)
        config = build_config(old_config, run_dir, source_hashes)
        if config['evaluation']['simulator_seed'] != SIMULATOR_SEED:
            raise ValueError('simulator seed mismatch')
        if 'maximum_nodes' in config['gp'] or config['gp']['maximum_depth'] != 8:
            raise ValueError('tree limit config is not depth-only')
        exp.write_new(staging/'experiment_config.json', config)
        exp.write_new(staging/'baseline_reference.json', baseline)
        exp.write_new(staging/'baseline_reuse_evidence.json', baseline_evidence)
        exp.write_new(staging/'preflight_tree_limits.json', tree_preflight)
        exp.write_new(staging/'split_membership_verification.json', split_membership)
        exp.write_new(staging/'imported_cache_manifest.json', dict(
            schema='dpdp-gp-train-cache-import-v1',
            source_run_directory=str(REFERENCE_RUN),
            imported_entry_count=0,
            reason='75-order Train evaluation fingerprint differs from old 55-order Train and old Validation',
            entries=[]))
        rng, population, g0 = save_g0(staging, config)
        fps = evaluation_fingerprints(config, split)
        old_scoped_vnsme = baseline['rollout_evaluation_fingerprint']
        if fps['vnsme:test'] != old_scoped_vnsme:
            raise ValueError('reused VNSME baseline does not match the new scoped Test fingerprint')
        evolution = evolution_fingerprint(config, fps)
        exp.write_new(staging/'cache'/'train.json', dict(
            protocol_sha256='LOCK_PENDING', evaluation_fingerprint=fps['gp:train'], entries={}))
        # The cache binds to the final protocol hash, so it is replaced once after lock creation.
        protocol_payload = dict(
            schema=PROTOCOL_SCHEMA,
            config_sha256=digest_json(config),
            temporal_split_manifest_sha256=sha(staging/'temporal_split_manifest.json'),
            g0_population_manifest_sha256=sha(staging/'g0_population_manifest.json'),
            source_sha256=source_hashes,
            source_manifest_sha256=old_protocol['source_manifest_sha256'],
            orchestration_source_sha256=sha(__file__),
            evolution_fingerprint=evolution,
            evaluation_fingerprints=fps,
            baseline_reference_sha256=sha(staging/'baseline_reference.json'),
            baseline_reuse_evidence_sha256=sha(staging/'baseline_reuse_evidence.json'),
            imported_cache_manifest_sha256=sha(staging/'imported_cache_manifest.json'),
            preflight_tree_limits_sha256=sha(staging/'preflight_tree_limits.json'),
            initialization_population=[dict(member=row['member'],
                                             canonical_sha256=row['canonical_sha256'])
                                       for row in g0['members']],
            limits=dict(max_depth=8, root_depth=0, max_nodes=None),
            selection=dict(primary='raw Train J ascending', tie_break=['node_count_ascending',
                           'canonical_tree_ascending'], candidate_scope='valid unique trees observed in G0-G9'),
            validation=dict(enabled=False, partition_present=False, evaluations=0),
            cache=dict(scope='new run-local cache; no historical Train fitness imported',
                       timeout_tree_retry=False),
            trainer=dict(population_size=POPULATION_SIZE, evaluated_generations=GENERATIONS,
                         total_member_positions=POPULATION_SIZE*GENERATIONS,
                         elite_reuse_requests=GENERATIONS-1),
            baseline=dict(status='REUSED_VERIFIED', vnsme_test_evaluations_this_run=0,
                          historical_summary_sha256=baseline['source_summary_sha256']),
            protocol_locked_before_rollout=True,
        )
        protocol_sha = digest_json(protocol_payload)
        protocol = dict(protocol_payload, protocol_sha256=protocol_sha)
        exp.write_new(staging/'protocol.json', protocol)
        (staging/'protocol.sha256').write_text(protocol_sha+'\n', encoding='ascii')
        cache = exp.read_json(staging/'cache'/'train.json')
        cache['protocol_sha256'] = protocol_sha
        exp.write_replace(staging/'cache'/'train.json', cache)
        state = initial_checkpoint(staging, protocol, g0, final_directory=run_dir)
        verify_run(staging, check_namespace=False)
        if source_hashes != current_source_hashes() or sha(__file__) != protocol['orchestration_source_sha256']:
            raise ValueError('source changed during preflight; run not promoted')
        os.replace(staging, run_dir)
        verify_run(run_dir)
        return dict(run_directory=str(run_dir), protocol_sha256=protocol_sha,
                    status='PREPARED_G0_ONLY', instance_id=9,
                    partitions={'train_orders': 75, 'test_orders': 25, 'validation_orders': 0},
                    g0_members=POPULATION_SIZE,
                    g0_method_counts_by_depth=g0['method_counts_by_depth'],
                    distinct_g0_hashes=g0['distinct_tree_hash_count'],
                    baseline_status=baseline['baseline_status'],
                    preflight_tree_limits=tree_preflight,
                    checkpoint_phase=state['phase'], rollouts_started=0)
    except BaseException:
        # Preserve any failed staging directory for inspection; no existing run is overwritten.
        raise


def initial_checkpoint(run_dir, protocol=None, g0=None, *, final_directory=None):
    run_dir = Path(run_dir)
    final_directory = Path(final_directory or run_dir).resolve()
    if protocol is None:
        checked = verify_run(run_dir)
        protocol, g0 = checked['protocol'], checked['g0']
    path = run_dir/'official_training'/'resume_checkpoint.json'
    if path.exists():
        raise FileExistsError(f'preserving existing checkpoint: {path}')
    records = [latest.tree_record(run_dir, 0, i,
                dpdp_gp.load_tree(run_dir/'trees'/f'g0_m{i:02d}.json')[0], create=False)
               for i in range(POPULATION_SIZE)]
    # The run is assembled in a staging directory, then atomically promoted.
    # Checkpoints must point at the final directory, never at that temporary path.
    for row in records:
        row['tree_path'] = str(final_directory/'trees'/Path(row['tree_path']).name)
    state = dict(
        schema=CHECKPOINT_SCHEMA,
        run_directory=str(final_directory),
        protocol_sha256=protocol['protocol_sha256'],
        orchestration_source_sha256=sha(__file__),
        phase='TRAIN', generation=0, next_member=0,
        population=records, populations=[records],
        generation_member_rows=[], generation_history=[], lineage_by_generation=[],
        fitness_by_tree_hash={}, imported_tree_hashes=[], used_imported_tree_hashes=[],
        cross_run_cache_hits=0, within_run_cache_hits=0,
        new_rollouts=0, recovered_rollout_artifacts=0,
        historical_rollout_wall_reused_seconds=0.0, actual_new_rollout_wall_seconds=0.0,
        elapsed_wall_seconds=0.0, generation_elapsed_seconds=0.0,
        training_started_at_utc=utc_now(), gp_random_state=g0['gp_random_state'],
        validation_index=0, validation_records=[], selected_tree_sha256=None,
        gp_test=None, gp_test_invocation_count=0,
        baseline_reference=exp.read_json(run_dir/'baseline_reference.json'),
        train_cache_path=str((final_directory/'cache'/'train.json').resolve()),
        train_cache_sha256=sha(run_dir/'cache'/'train.json'),
        training_trace_path=str((final_directory/'official_training'/'training_trace.jsonl').resolve()),
        training_trace_sha256=None,
    )
    exp.write_new(path, state)
    (run_dir/'official_training'/'training_trace.jsonl').open('x', encoding='utf-8').close()
    state['training_trace_sha256'] = sha(run_dir/'official_training'/'training_trace.jsonl')
    exp.write_replace(path, state)
    return state


def verify_run(run_dir, check_namespace=True, *, check_orchestration=True):
    run_dir = Path(run_dir).resolve()
    config, manifest, g0, protocol = exp.verify_locked_run(run_dir)
    if protocol.get('schema') != PROTOCOL_SCHEMA:
        raise ValueError('wrong Train75/NoValidation/Depth8 protocol schema')
    if check_orchestration and protocol.get('orchestration_source_sha256') != sha(__file__):
        raise ValueError('specialized Pop100 runner changed after protocol lock')
    if check_namespace and config.get('run_namespace') != os.path.relpath(run_dir, ROOT):
        raise ValueError('protocol run namespace mismatch')
    gp = config['gp']
    if ('maximum_nodes' in gp or gp.get('maximum_depth') != 8
            or gp.get('population_size') != POPULATION_SIZE
            or gp.get('evaluated_generations') != GENERATIONS):
        raise ValueError('GP configuration mismatch')
    if set(manifest['partitions']) != {'train', 'test'}:
        raise ValueError('new run must contain only Train and Test partitions')
    if (manifest['partitions']['train']['original_orders'] != 75
            or manifest['partitions']['test']['original_orders'] != 25
            or (run_dir/'data'/'validation').exists()):
        raise ValueError('partition count or Validation removal mismatch')
    if len(g0['members']) != POPULATION_SIZE:
        raise ValueError('G0 count mismatch')
    for row in g0['members']:
        tree, payload = dpdp_gp.load_tree(run_dir/'trees'/f"g0_m{row['member']:02d}.json")
        nodes, depth = validate_tree(tree, LIMITS)
        if (depth > 8 or payload['limits'].get('max_nodes') is not None
                or nodes != row['nodes'] or depth != row['depth']):
            raise ValueError('G0 tree violates depth-only limit or node stats')
    if sha(run_dir/'baseline_reference.json') != protocol['baseline_reference_sha256']:
        raise ValueError('VNSME reference changed after protocol lock')
    if sha(run_dir/'baseline_reuse_evidence.json') != protocol['baseline_reuse_evidence_sha256']:
        raise ValueError('VNSME reuse evidence changed after protocol lock')
    if sha(run_dir/'imported_cache_manifest.json') != protocol['imported_cache_manifest_sha256']:
        raise ValueError('imported-cache manifest changed after protocol lock')
    fps = evaluation_fingerprints(config, manifest)
    if fps != protocol['evaluation_fingerprints']:
        raise ValueError('evaluation fingerprint mismatch')
    if evolution_fingerprint(config, fps) != protocol['evolution_fingerprint']:
        raise ValueError('evolution fingerprint mismatch')
    cache = exp.read_json(run_dir/'cache'/'train.json')
    if cache.get('protocol_sha256') != protocol['protocol_sha256']:
        raise ValueError('Train cache protocol mismatch')
    if cache.get('evaluation_fingerprint') != fps['gp:train']:
        raise ValueError('Train cache evaluation fingerprint mismatch')
    return dict(config=config, manifest=manifest, g0=g0, protocol=protocol,
                evaluation_fingerprints=fps)


def _selection_records(run_dir, state):
    actual = {}
    cache = exp._load_cache(run_dir, 'train', state['protocol_sha256'])['entries']
    for generation, population in enumerate(state['populations']):
        for rec in population:
            digest = rec['tree_sha256']
            fit = state['fitness_by_tree_hash'].get(digest)
            entry = cache.get(digest)
            if not fit or not entry or fit.get('status') != 'COMPLETED' or fit.get('valid') is not True:
                continue
            if fit.get('J') is None or entry.get('J') != fit.get('J'):
                continue
            summary = exp.read_json(entry['summary_path'])
            if (summary.get('partition') != 'train' or summary.get('policy') != 'gp'
                    or summary.get('protocol_sha256') != state['protocol_sha256']
                    or summary.get('valid') is not True or summary.get('J') != fit['J']
                    or summary.get('feasibility_status') != 'PASS'
                    or summary.get('independent_score_matches_runner') is not True
                    or summary.get('timeout_status') is not None):
                continue
            tree = dpdp_gp.load_tree(run_dir/rec['tree_path'])[0]
            if tree_hash(tree) != digest:
                raise ValueError('selection candidate tree hash mismatch')
            nodes, depth = validate_tree(tree, LIMITS)
            item = actual.setdefault(digest, dict(tree=tree, train_J=fit['J'], nodes=nodes,
                                                    depth=depth, provenance=[]))
            item['provenance'].append(dict(generation=generation, member=rec['member']))
    return sorted(actual.values(), key=lambda x:(Decimal(x['train_J']), x['nodes'], canonical(x['tree'])))


def select_best_train_tree(run_dir, state, checkpoint, session_start, elapsed_base):
    protocol = verify_run(run_dir)['protocol']
    candidates = _selection_records(run_dir, state)
    if not candidates:
        raise RuntimeError('no valid Train candidate across G0-G9')
    rows = [dict(rank=index+1, tree_sha256=tree_hash(item['tree']),
                 expression=item['tree'].text(), train_J=item['train_J'],
                 nodes=item['nodes'], depth=item['depth'],
                 population_provenance=item['provenance'])
            for index, item in enumerate(candidates)]
    candidate_record = dict(protocol_sha256=protocol['protocol_sha256'],
        selection_basis='valid unique trees observed in G0-G9; raw Train J ascending',
        tie_break_order=['node_count_ascending', 'canonical_tree_ascending'],
        candidates=rows)
    candidate_path = Path(run_dir)/'official_training'/'train_candidates.json'
    latest.write_if_same(candidate_path, candidate_record)
    selected = candidates[0]
    tree = selected['tree']
    digest = tree_hash(tree)
    decision = dict(
        protocol_sha256=protocol['protocol_sha256'],
        selection_timestamp_utc=utc_now(),
        selected_expression=tree.text(),
        selected_tree_sha256=digest,
        train_J=selected['train_J'],
        nodes=selected['nodes'], depth=selected['depth'],
        tie_break_reason='minimum Train J; then node count; then canonical tree representation',
        candidate_count=len(rows),
        candidates=rows,
    )
    decision_path = Path(run_dir)/'official_training'/'selection_decision.json'
    if decision_path.exists():
        prior = exp.read_json(decision_path)
        if dict(prior, selection_timestamp_utc=None) != dict(decision, selection_timestamp_utc=None):
            raise ValueError('existing Train selection decision conflicts with recomputed result')
        decision = prior
    else:
        exp.write_new(decision_path, decision)
    selected_path = Path(run_dir)/'trees'/'selected_official_tree.json'
    if selected_path.exists():
        old_tree, _ = dpdp_gp.load_tree(selected_path)
        if tree_hash(old_tree) != digest:
            raise ValueError('existing selected tree conflicts with Train selection')
    else:
        dpdp_gp.save_tree(selected_path, tree, training=dict(
            protocol_sha256=protocol['protocol_sha256'], train_J=selected['train_J'],
            selection=decision['tie_break_reason']), limits=LIMITS)
    state['selected_tree_sha256'] = digest
    state['phase'] = 'GP_TEST'
    state['elapsed_wall_seconds'] = elapsed_base+(time.monotonic()-session_start)
    state['training_trace_sha256'] = sha(Path(run_dir)/'official_training'/'training_trace.jsonl')
    exp.write_replace(checkpoint, state)
    latest.ensure_trace_event(Path(run_dir)/'official_training'/'training_trace.jsonl',
        dict(event='TRAIN_SELECTION', selected_tree_sha256=digest,
             train_J=selected['train_J'], nodes=selected['nodes'], candidate_count=len(rows)))
    state['training_trace_sha256'] = sha(Path(run_dir)/'official_training'/'training_trace.jsonl')
    exp.write_replace(checkpoint, state)
    print(f"Selected {digest} Train J={selected['train_J']} nodes={selected['nodes']}; selection saved before Test", flush=True)


def write_final_result(run_dir, state):
    decision = exp.read_json(Path(run_dir)/'official_training'/'selection_decision.json')
    protocol = verify_run(run_dir)['protocol']
    result = dict(
        status='COMPLETED' if state['gp_test'].get('status') == 'COMPLETED'
               and state['gp_test'].get('J') is not None else 'INCOMPLETE',
        protocol_sha256=protocol['protocol_sha256'],
        evaluation_fingerprints=protocol['evaluation_fingerprints'],
        evolution_fingerprint=protocol['evolution_fingerprint'],
        instance_id=9, original_orders=100, train_orders=75, test_orders=25,
        validation_enabled=False, validation_rollouts=0,
        population_size=POPULATION_SIZE, generations_completed=len(state['generation_history']),
        total_member_positions=POPULATION_SIZE*GENERATIONS,
        train_rollout_requests=POPULATION_SIZE*GENERATIONS,
        generation_summaries=state['generation_history'],
        selected_expression=decision['selected_expression'],
        selected_tree_sha256=decision['selected_tree_sha256'],
        selected_train_J=decision['train_J'], selection_decision=decision,
        gp_test=state['gp_test'], baseline_status=state['baseline_reference']['baseline_status'],
        baseline_reference=state['baseline_reference'],
        cache_statistics=dict(cross_run_hits=0, within_run_hits=state['within_run_cache_hits'],
            new_rollouts=state['new_rollouts'], recovered_rollout_artifacts=state['recovered_rollout_artifacts'],
            distinct_evaluated_trees=len(state['fitness_by_tree_hash']),
            actual_new_rollout_wall_seconds=state['actual_new_rollout_wall_seconds']),
        elapsed_wall_seconds=state['elapsed_wall_seconds'], completed_at_utc=utc_now(),
    )
    result_path = Path(run_dir)/'official_training'/'training_result.json'
    exp.write_replace(result_path, result)
    exp.write_replace(Path(run_dir)/'official_training'/'resume_result.json', result)
    selected = exp.read_json(Path(run_dir)/'trees'/'selected_official_tree.json')
    test = state['gp_test']
    report = '\n'.join([
        '# Pop100 Instance 9 — Train 75 / Test 25', '',
        f"- Status: {result['status']}",
        f"- Protocol SHA-256: `{protocol['protocol_sha256']}`",
        '- Split: 55 old Train + 20 old Validation merged by time; the old 25 Test orders retained byte-for-byte.',
        '- Validation: removed; no validation rollout is configured.',
        '- GP: population 100; G0–G9; GP seed 42; simulator seed 0; max_depth 8 (root depth 0); no max_nodes limit.',
        f"- G0 Full/Grow counts by depth: `{json.dumps(exp.read_json(Path(run_dir)/'g0_population_manifest.json')['method_counts_by_depth'], sort_keys=True)}`",
        f"- Selected tree: `{decision['selected_tree_sha256']}`; Train J `{decision['train_J']}`; nodes {decision['nodes']}; depth {decision['depth']}.",
        f"- GP Test J: `{test.get('J')}`; VNSME Test J reused from verified baseline: `{state['baseline_reference']['score']['J']}`.",
        f"- Selection tie-break: {decision['tie_break_reason']}.",
        '- The selection decision was persisted before the single GP Test invocation.',
        '',
    ])
    (Path(run_dir)/'REPORT.md').write_text(report, encoding='utf-8', newline='\n')
    return result


def collect_train_rollout(run_dir, protocol_sha, tree, digest, futures, member, cache_entry, run_id):
    future = futures.get(member)
    if future is not None:
        future.result()
    marker = latest.parallel_train_marker(run_dir, digest)
    if cache_entry or not marker.is_file():
        return
    summary_path = run_dir/'rollouts'/'train'/digest/'rollout_summary.json'
    expected = dict(protocol_sha256=protocol_sha, tree_sha256=digest)
    summary = exp.read_json(summary_path) if summary_path.is_file() else None
    if exp.read_json(marker) != expected or (summary is not None and any(
            summary.get(key) != value for key, value in expected.items())):
        raise ValueError(f'parallel Train artifact provenance mismatch: {summary_path}')
    if summary is not None and summary.get('supervision_status') != 'MONITORING_GAP':
        return

    # The monitor can miss its heartbeat under contention. Drain the workers,
    # archive the failed attempt, and use a solo evaluation for fitness.
    latest.prepare_prefetched_train_result(run_dir, protocol_sha, digest,
                                           futures, member, cache_entry)
    retry_reason = 'MONITORING_GAP' if summary is not None else 'interrupted rollout'
    print(f'{run_id}: retrying in isolation after {retry_reason}', flush=True)
    summary = latest.prefetch_train_rollout(run_dir, protocol_sha, tree, run_id)
    if summary.get('supervision_status') == 'MONITORING_GAP':
        raise RuntimeError(f'{run_id}: monitoring gap during isolated evaluation')


def run_main(run_dir, *, train_workers=1, max_train_members=None):
    run_dir = Path(run_dir).resolve()
    checkpoint = run_dir/'official_training'/'resume_checkpoint.json'
    with latest.active_lock(run_dir), latest.train_worker_pool(train_workers) as pool:
        state = exp.read_json(checkpoint)
        complete = state.get('phase') == 'COMPLETE'
        checked = verify_run(run_dir, check_orchestration=not complete)
        if state.get('schema') != CHECKPOINT_SCHEMA or state.get('protocol_sha256') != checked['protocol']['protocol_sha256']:
            raise ValueError('checkpoint schema or protocol mismatch')
        if state.get('orchestration_source_sha256') != checked['protocol']['orchestration_source_sha256']:
            raise ValueError('checkpoint runner source mismatch')
        if complete:
            return exp.read_json(run_dir/'official_training'/'training_result.json')
        latest.maybe_reconcile_cache(run_dir, state)
        session_start = time.monotonic()
        elapsed_base = float(state.get('elapsed_wall_seconds', 0.0))
        members_evaluated = 0
        if state['phase'] == 'TRAIN':
            print(f'Train rollout workers: {train_workers}', flush=True)

        while state['phase'] == 'TRAIN':
            generation = int(state['generation'])
            records = list(state['population'])
            population = [dpdp_gp.load_tree(run_dir/row['tree_path'])[0] for row in records]
            member_rows = list(state['generation_member_rows'])
            member_start = int(state['next_member'])
            generation_start = time.monotonic()
            generation_base = float(state.get('generation_elapsed_seconds', 0.0))
            stop = POPULATION_SIZE
            if max_train_members is not None:
                stop = min(stop, member_start+max_train_members-members_evaluated)
            futures = (latest.prefetch_train_members(pool, run_dir, state, population, member_start, stop)
                       if train_workers > 1 else {})
            for member in range(member_start, stop):
                tree = population[member]
                saved = latest.save_tree_artifact(run_dir, generation, member, tree)
                digest = tree_hash(tree)
                cache = exp._load_cache(run_dir, 'train', state['protocol_sha256'])['entries']
                entry = cache.get(digest)
                local_summary = run_dir/'rollouts'/'train'/digest/'rollout_summary.json'
                run_id = f'official_g{generation}_m{member:02d}_train'
                call_start = time.monotonic()
                collect_train_rollout(run_dir, state['protocol_sha256'], tree, digest,
                                      futures, member, entry, run_id)
                origin = ('new_rollout' if member in futures else
                          latest.cache_origin_for(state, digest, entry, local_summary.is_file()))
                summary = exp.evaluate_cached(run_dir, 'train', tree, run_id)
                call_wall = time.monotonic()-call_start
                latest.parallel_train_marker(run_dir, digest).unlink(missing_ok=True)
                row = exp._member_record(generation, member, tree, summary)
                row.update(valid=summary.get('valid'), expression=tree.text(), tree_path=saved['tree_path'],
                    cache_origin=origin, evaluation_call_wall_seconds=call_wall,
                    new_rollout_wall_seconds=(summary.get('actual_wall_seconds') or 0)
                        if origin in ('new_rollout', 'within_run_recovered') else 0.0,
                    historical_rollout_wall_seconds=0.0,
                    decision_count=summary.get('decision_count'),
                    feasibility_status=summary.get('feasibility_status'),
                    independent_score_matches_runner=summary.get('independent_score_matches_runner'),
                    completed_orders=summary.get('completed_orders'), completed_items=summary.get('completed_items'),
                    timeout_status=summary.get('timeout_status'), peak_memory_bytes=summary.get('peak_memory_bytes'))
                member_rows.append(row)
                state['fitness_by_tree_hash'][digest] = dict(
                    status=row['status'], valid=row['valid'], J=row['train_J'],
                    summary_path=str((run_dir/'rollouts'/'train'/digest/'rollout_summary.json').resolve()),
                    cache_origin=origin)
                if origin == 'within_run_recovered':
                    state['within_run_cache_hits'] += 1
                    state['recovered_rollout_artifacts'] += 1
                elif origin == 'within_run':
                    state['within_run_cache_hits'] += 1
                else:
                    state['new_rollouts'] += 1
                    state['actual_new_rollout_wall_seconds'] += float(summary.get('actual_wall_seconds') or 0)
                latest.ensure_trace_event(run_dir/'official_training'/'training_trace.jsonl',
                                          dict(event='TRAIN_MEMBER', **row))
                state['generation_member_rows'] = member_rows
                state['next_member'] = member+1
                state['elapsed_wall_seconds'] = elapsed_base+(time.monotonic()-session_start)
                state['generation_elapsed_seconds'] = generation_base+(time.monotonic()-generation_start)
                state['train_cache_sha256'] = sha(run_dir/'cache'/'train.json')
                state['training_trace_sha256'] = sha(run_dir/'official_training'/'training_trace.jsonl')
                exp.write_replace(checkpoint, state)
                generation_base = state['generation_elapsed_seconds']
                generation_start = time.monotonic()
                print(f"G{generation} M{member}: {row['status']} J={row['train_J']} "
                      f"{generation*POPULATION_SIZE+member+1}/{GENERATIONS*POPULATION_SIZE}", flush=True)
                members_evaluated += 1
                if members_evaluated == max_train_members:
                    return dict(status='PAUSED_AFTER_TRAIN_MEMBERS', generation=generation,
                                next_member=state['next_member'], members_evaluated=members_evaluated,
                                elapsed_wall_seconds=state['elapsed_wall_seconds'])

            lineage = state['lineage_by_generation'][generation] if generation < len(state['lineage_by_generation']) else []
            generation_elapsed = generation_base+(time.monotonic()-generation_start)
            cumulative_elapsed = elapsed_base+(time.monotonic()-session_start)
            generation_row = latest.generation_statistics(generation, member_rows, lineage,
                                                           generation_elapsed, cumulative_elapsed)
            generation_path = run_dir/'official_training'/f'g{generation}.json'
            if generation_path.exists():
                prior = exp.read_json(generation_path)
                comparable_prior, comparable_current = dict(prior), dict(generation_row)
                for field in ('generation_elapsed_wall_seconds', 'cumulative_wall_seconds'):
                    comparable_prior.pop(field, None)
                    comparable_current.pop(field, None)
                if comparable_prior != comparable_current:
                    raise ValueError(f'conflicting generation artifact: {generation_path}')
                generation_row = prior
            else:
                exp.write_new(generation_path, generation_row)
            if not any(row.get('generation') == generation for row in state['generation_history']):
                state['generation_history'].append(generation_row)
            state['generation_history'].sort(key=lambda row: row['generation'])
            latest.ensure_trace_event(run_dir/'official_training'/'training_trace.jsonl',
                dict(event='GENERATION_COMPLETE', generation=generation,
                     valid_count=generation_row['valid_count'], best_J=generation_row['best_J']))
            if generation_row['valid_count'] == 0:
                state['phase'] = 'FAILED'
                state['failure'] = f'no valid parent in G{generation}'
                exp.write_replace(checkpoint, state)
                raise RuntimeError(state['failure'])
            if generation == GENERATIONS-1:
                state['phase'] = 'SELECTION'
                state['generation_elapsed_seconds'] = generation_elapsed
                state['elapsed_wall_seconds'] = cumulative_elapsed
                exp.write_replace(checkpoint, state)
                print(f"G{generation}: valid={generation_row['valid_count']}/{POPULATION_SIZE}", flush=True)
                break
            evaluated = [(Decimal(row['train_J']), dpdp_gp.load_tree(run_dir/row['tree_path'])[0])
                for row in member_rows if row.get('status') == 'COMPLETED'
                and row.get('valid') is True and row.get('train_J') is not None]
            rng = random.Random()
            rng.setstate(tupleize(state['gp_random_state']))
            next_population, lineage_next = latest.verify_breed_trace(rng, evaluated)
            next_generation = generation+1
            next_records = [latest.save_tree_artifact(run_dir, next_generation, index, tree)
                            for index, tree in enumerate(next_population)]
            transition = dict(generation_from=generation, generation_to=next_generation,
                population_size=POPULATION_SIZE, elitism=1, tournament_size=3,
                crossover_probability=.8, mutation_probability=.3,
                rng_state_before_sha256=digest_json(state['gp_random_state']),
                rng_state_after=rng.getstate(), lineage_events=lineage_next,
                next_population=next_records)
            latest.write_if_same(run_dir/'official_training'/f'breeding_g{generation}_to_g{next_generation}.json', transition)
            state['lineage_by_generation'].append(lineage_next)
            state['populations'].append(next_records)
            state['population'] = next_records
            state['generation'] = next_generation
            state['next_member'] = 0
            state['generation_member_rows'] = []
            state['gp_random_state'] = rng.getstate()
            state['generation_elapsed_seconds'] = 0.0
            latest.ensure_trace_event(run_dir/'official_training'/'training_trace.jsonl',
                dict(event='BREED', generation=generation, next_generation=next_generation,
                     offspring_tree_hashes=[row['tree_sha256'] for row in next_records]))
            state['elapsed_wall_seconds'] = elapsed_base+(time.monotonic()-session_start)
            state['train_cache_sha256'] = sha(run_dir/'cache'/'train.json')
            state['training_trace_sha256'] = sha(run_dir/'official_training'/'training_trace.jsonl')
            exp.write_replace(checkpoint, state)

        if state['phase'] == 'SELECTION':
            select_best_train_tree(run_dir, state, checkpoint, session_start, elapsed_base)

        if state['phase'] == 'GP_TEST':
            tree, _ = dpdp_gp.load_tree(run_dir/'trees'/'selected_official_tree.json')
            digest = tree_hash(tree)
            if state.get('selected_tree_sha256') != digest:
                raise ValueError('saved Train selection does not match selected tree')
            attempt_path = run_dir/'official_training'/'gp_test_attempt.json'
            summary_path = run_dir/'rollouts'/'test'/digest/'rollout_summary.json'
            if attempt_path.exists():
                attempt = exp.read_json(attempt_path)
                if attempt.get('tree_sha256') != digest or attempt.get('protocol_sha256') != state['protocol_sha256']:
                    raise ValueError('existing GP Test attempt is bound to a different selection')
                if not summary_path.is_file():
                    raise RuntimeError('GP Test was already attempted; refusing a second invocation')
                summary = exp.read_json(summary_path)
            else:
                attempt = dict(protocol_sha256=state['protocol_sha256'], tree_sha256=digest,
                               selection_decision_sha256=sha(run_dir/'official_training'/'selection_decision.json'),
                               attempt_started_at_utc=utc_now(), invocation_count=1)
                exp.write_new(attempt_path, attempt)
                state['gp_test_invocation_count'] = 1
                exp.write_replace(checkpoint, state)
                try:
                    summary = exp.run_rollout(run_dir, policy='gp', partition='test', tree=tree,
                                              run_id='official_selected_gp_test_once')
                except BaseException as exc:
                    attempt.update(status='FAILED_NO_RETRY', error=f'{type(exc).__name__}: {exc}')
                    exp.write_replace(attempt_path, attempt)
                    raise
                attempt.update(status=summary.get('status'), summary_sha256=sha(summary_path)
                               if summary_path.is_file() else None)
                exp.write_replace(attempt_path, attempt)
            state['gp_test'] = summary
            state['phase'] = 'COMPLETE' if summary.get('status') == 'COMPLETED' and summary.get('J') is not None else 'FAILED'
            if state['phase'] == 'FAILED':
                state['failure'] = 'single selected GP Test was incomplete or invalid; no retry'
            state['elapsed_wall_seconds'] = elapsed_base+(time.monotonic()-session_start)
            latest.ensure_trace_event(run_dir/'official_training'/'training_trace.jsonl',
                dict(event='GP_TEST_ONCE', status=summary.get('status'), J=summary.get('J'), tree_sha256=digest))
            state['training_trace_sha256'] = sha(run_dir/'official_training'/'training_trace.jsonl')
            exp.write_replace(checkpoint, state)
            if state['phase'] == 'FAILED':
                raise RuntimeError(state['failure'])

        if state['phase'] == 'COMPLETE':
            result = write_final_result(run_dir, state)
            state['final_result_path'] = str((run_dir/'official_training'/'training_result.json').resolve())
            exp.write_replace(checkpoint, state)
            print(f"Pop100 Train75 run {result['status']}.", flush=True)
            return result
        return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'resume'))
    parser.add_argument('--run-dir', default=None)
    parser.add_argument('--train-workers', type=int, default=1,
                        help='maximum simultaneous Train rollouts on resume')
    parser.add_argument('--max-train-members', type=int,
                        help='pause after this many Train members are checkpointed')
    args = parser.parse_args()
    if args.train_workers < 1 or (args.action == 'prepare' and args.train_workers != 1):
        parser.error('--train-workers requires resume and a positive count')
    if args.max_train_members is not None and (
            args.action != 'resume' or args.max_train_members < 1):
        parser.error('--max-train-members requires resume and a positive count')
    if args.action == 'prepare':
        result = prepare_run(args.run_dir)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        if not args.run_dir:
            parser.error('--run-dir is required for resume')
        result = run_main(args.run_dir, train_workers=args.train_workers,
                          max_train_members=args.max_train_members)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False, default=str))
    return 0


if __name__ == '__main__':
    if os.name == 'nt':
        from gp_dpdp_100_pop100_windows import write_replace
        exp.write_replace = write_replace
    raise SystemExit(main())
