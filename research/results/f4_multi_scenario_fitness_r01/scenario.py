import csv
import io
import json
import os
import random
import shutil
import sqlite3
import sys
from decimal import Decimal
from pathlib import Path

SEEDS = (0, 1, 2)

def rollout(a, task):
    seed = task.get('simulator_seed', 0)
    e = a._E04
    original = e.runner.read_dpdp_problem
    def load(*args, **kwargs):
        problem = original(*args, **kwargs)
        if seed:
            rng = random.Random(seed)
            locations = list(problem['locations'].values())
            for vehicle in problem['vehicles'].values():
                vehicle['initial_location'] = locations[rng.randrange(len(locations))]['id']
        return problem
    previous = e.SIMULATOR_SEED
    e.SIMULATOR_SEED = seed
    e.runner.read_dpdp_problem = load
    try:
        return e.run_rollout(task)
    finally:
        e.runner.read_dpdp_problem = original
        e.SIMULATOR_SEED = previous

def mean(values):
    return sum(map(Decimal, values), Decimal(0)) / len(values)

def batch(a, pool, db, entries, partition, kind, *args):
    flat = []
    for entry in entries:
        for seed in SEEDS:
            identity = dict(entry['identity'], simulator_seed=seed, scenario_member=True)
            key = a.sha_bytes(a.canon(identity).encode())
            task = dict(entry['task'], eval_key=key, simulator_seed=seed, scenario_member=True)
            flat.append(dict(entry, identity=identity, key=key, task=task))
    rows, *stats = a.run_eval_batch(pool, db, flat, partition, kind, *args)
    results = []
    for index, entry in enumerate(entries):
        group = rows[index*3:index*3+3]
        scenarios = [dict(eval_key=r['eval_key'], seed=r['simulator_seed'], J=r['J_recalculated'],
                          delay=r['total_delay_seconds'], location=r['initial_locations_sha256'])
                     for r in group]
        if tuple(x['seed'] for x in scenarios) != SEEDS or len({x['location'] for x in scenarios}) != 3:
            raise RuntimeError('Scenario identity or starting locations failed')
        aggregate = dict(group[0], eval_key=entry['key'], scenarios=scenarios,
                         fitness_mean_J=str(mean([x['J'] for x in scenarios])),
                         fitness_mean_delay_seconds=str(mean([x['delay'] for x in scenarios])))
        a.save_eval_result(db, entry, aggregate, 'scenario_mean')
        results.append(aggregate)
    db.commit()
    return results, *stats

def main():
    import round_a_runner as a
    d = Path(__file__).resolve().parent
    mode, base, *extra = sys.argv[1:]
    base = Path(base)
    config = a.read_json(d/'run_config.json')
    a.FEATURE_SETS = ('F4',)
    source = os.environ['GP_DPDP_SOURCE_ROOT']
    data = Path(os.environ['GP_DPDP_DATA_ROOT'])
    a.worker_init(source, str(data), str(d))
    def score(winner, seed):
        key = a.sha_bytes(f'{winner["pair_hash"]}:{seed}'.encode())
        result = a.worker_rollout(dict(eval_key=key, architecture='Q1p', seed_gp=config['gp_seed'],
            feature_set='F4', simulator_seed=seed, trees=[winner['sequencing']['ast'],winner['routing']['ast']]))
        a.validate_rollout_result(result,key,a._TRAIN_PARTITION,[winner['hash_s'],winner['hash_r']])
        result.pop('feature_diagnostics', None)
        return result
    if mode == 'smoke':
        winner = a.read_json(base/'winner_asts.json')['winner']
        rows = [score(winner, s) for s in SEEDS]
        if mean([rows[0]['J_recalculated']]) != Decimal(winner['train_J']):
            raise RuntimeError('Seed 0 did not reproduce baseline champion J')
        if rows[0]['initial_locations_sha256'] != a.read_json(base/'run_control_manifest.json')['initial_locations_sha256']:
            raise RuntimeError('Seed 0 location mismatch')
        if len({r['initial_locations_sha256'] for r in rows}) != 3:
            raise RuntimeError('Starting locations are not distinct')
        a.write_json(d/'smoke.json',dict(status='PASS',baseline_J=winner['train_J'], scenarios=rows))
        print('Smoke PASS', flush=True)
        return
    out = Path(extra[0])
    out.mkdir(parents=True, exist_ok=True)
    manifest = a.read_json(d/'manifest.json')
    if a.read_json(d/'complete.json')['manifest_sha256'] != a.sha_file(d/'manifest.json'):
        raise RuntimeError('Completion manifest mismatch')
    with sqlite3.connect(d/'ledger.sqlite') as db:
        records = []
        ranks = {}
        cached = {}
        for generation, position, key in db.execute('SELECT generation,position,eval_key FROM positions ORDER BY generation,position'):
            if key not in cached:
                result = a.fetch_eval(db,key)
                scenarios = result['scenarios']
                if tuple(x['seed'] for x in scenarios) != SEEDS:
                    raise RuntimeError('Invalid scenario set')
                for x in scenarios:
                    member = a.fetch_eval(db,x['eval_key'])
                    a.validate_rollout_result(member,x['eval_key'],a._TRAIN_PARTITION,result['tree_hashes_ordered'])
                    if (member['simulator_seed'], member['J_recalculated'], member['initial_locations_sha256']) != (x['seed'],x['J'],x['location']):
                        raise RuntimeError('Scenario evidence mismatch')
                avg = mean([x['J'] for x in scenarios])
                if avg != Decimal(result['fitness_mean_J']):
                    raise RuntimeError('Invalid mean')
                cached[key] = (result,avg)
            result, avg = cached[key]
            hs, hr = result['tree_hashes_ordered']
            records.append(dict(generation=generation,position=position,hash_s=hs,hash_r=hr,
                                J0=result['scenarios'][0]['J'],J1=result['scenarios'][1]['J'],
                                J2=result['scenarios'][2]['J'],mean_J=str(avg)))
            ranks[hs,hr] = result
        if len(records) != 1000:
            raise RuntimeError('Incomplete population')
        counts = dict(db.execute('SELECT status,COUNT(*) FROM rollout_calls GROUP BY status'))
        if counts.get('PASS') != len(cached)*3:
            raise RuntimeError('Physical rollout counts mismatch')
    a.write_csv(out/'population.csv',records,list(records[0]))
    for name in ('run_config.json','protocol.json','snapshot.json','manifest.json','complete.json',
                 'generation_stats.csv','performance_summary.json','performance.csv','audit_summary.json',
                 'accounting.csv','progress.csv','selection_lock.json','top5_selection_lock.json','winner_asts.json','top5_pairs.json','smoke.json'):
        if (d/name).exists():
            shutil.copyfile(d/name,out/name)
    top = a.read_json(d/'top5_pairs.json')['entries']
    for w in top:
        r = ranks[w['hash_s'],w['hash_r']]
        w.update(mean_J=r['fitness_mean_J'],scenarios=r['scenarios'])
        if Decimal(w['train_J']) != Decimal(w['mean_J']):
            raise RuntimeError('Top5 fitness mismatch')
    winner = a.read_json(d/'winner_asts.json')['winner']
    if top[0]['pair_hash'] != winner['pair_hash']:
        raise RuntimeError('Champion differs from Top5 rank 1')
    a.write_json(out/'top5_scenarios.json',top)
    if not (out/'test25.json').exists():
        e = a._E04
        f, = (data/f'instance_{a.INSTANCE}').glob(f'{a.TOTAL_SOURCE_ORDERS}_*.csv')
        rows = sorted(e.dataset_rows(f,'order'),key=lambda r:e.seconds(r['creation_time']))[a.TRAIN_ORDER_COUNT:]
        buffer = io.StringIO(newline='')
        writer = csv.DictWriter(buffer,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        payload = buffer.getvalue().encode()
        checksum = a.sha_bytes(payload)
        if checksum != config['test_payload_sha256'] or len(rows) != config['test_orders']:
            raise RuntimeError('Test25 payload mismatch')
        a.TRAIN_ORDER_COUNT = len(rows)
        a.EXPECTED_TRAIN_ITEMS = sum(int(r[k]) for r in rows for k in ('q_standard','q_small','q_box'))
        a._TRAIN_PARTITION = dict(a._TRAIN_PARTITION,orders=rows,payload=payload,
            order_ids=[r['order_id'] for r in rows],partition_orders_sha256=checksum,
            orders_count=len(rows),items=a.EXPECTED_TRAIN_ITEMS)
        test = score(winner,0)
        if test['initial_locations_sha256'] != a.read_json(base/'run_control_manifest.json')['initial_locations_sha256']:
            raise RuntimeError('Test25 starting locations mismatch')
        a.write_json(out/'test25.json',test)
    a.write_json(out/'scenario_audit.json',dict(status='PASS', positions=len(records), unique_pairs=len(cached),
        actual_training_rollouts=counts, champion_mean_J=top[0]['mean_J'], test_seed=0))

if __name__ == '__main__':
    main()

