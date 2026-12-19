"""Replay frozen Test25 champions using the archived native runner."""
import importlib
import json
import os
import re
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'f4_adaptive_multi_scenario'))
from audit_support import run_path

def replay(method, case, variant):
    directory = run_path(method, case)
    os.environ['GP_DPDP_TEST25_CAMPAIGN'] = str(directory.parent)
    import score_test25
    workspace = directory.parents[3]
    score_test25.SOURCE = workspace/'reports/benchmarks/new10_windows_release/work/source'
    score_test25.DATA = workspace/'datasets/huawei-xingtian/benchmark'
    score = score_test25.score
    sys.path.insert(0, str(directory))
    runner = importlib.import_module('round_a_runner')
    initializer = runner.worker_init
    captured = {}
    groups = []

    def initialize(*args):
        initializer(*args)
        e = runner._E04
        original_verify = e.runner.verify
        factory = e.runner.RunModel
        from selection import install
        captured['parity'], captured['priorities'], captured['r_options'] = install(runner,variant)
        make_source = runner.core.make_candidate_source

        def model_factory(*args, **kwargs):
            model = factory(*args, **kwargs)
            captured['model'] = model
            return model

        def verify(log, orders, *args):
            result = original_verify(log, orders, *args)
            from verify_dpdp_score import read_orders
            items, deadlines = read_orders(orders)
            raw = Path(log).read_bytes()
            log_text = raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
            captures = re.findall(r'(?m)\b(V_\d+)\s*\|\s*delivery time of order (\S+) has been set to ([\d.]+)', log_text)
            delivery = {item:(vehicle,arrival) for vehicle,item,arrival in captures}
            if len(captures)!=len(items) or set(delivery)!=set(items):
                raise ValueError('Missing or duplicate item arrivals')
            captured.update(items=items, deadlines=deadlines, delivery=delivery)
            return result

        def traced_source(*args):
            source = make_source(*args)
            def generate(snap, plans, group, admitted, before, stats, **kwargs):
                keys = ('examined','feasible','rejected')
                old = {k:stats.get(k,0) for k in keys}
                reasons = dict(stats['reasons'])
                candidates = []
                for c in source(snap,plans,group,admitted,before,stats,**kwargs):
                    # Separate forecast object so observing alternatives cannot prime the live cache.
                    forecast = snap.metrics(c.plans, frozenset(admitted | set(group.items)))
                    candidates.append(dict(vehicle=c.vehicle,pickup_index=c.pickup_index,
                        delivery_index=c.delivery_index,forecast=forecast['latest']))
                    yield c
                groups.append(dict(time=snap.now,order=group.order,group=group.index,
                    items=list(group.items),prior_forecast=dict(before['latest']),
                    prior_routes={str(v):[z.factory for z in p.future] for v,p in plans.items()},
                    counts={k:stats.get(k,0)-old[k] for k in keys},
                    rejections={k:n-reasons.get(k,0) for k,n in stats['reasons'].items() if n>reasons.get(k,0)},
                    finalists=candidates))
            return generate
        e.runner.RunModel = model_factory
        e.runner.verify = verify
        runner.core.make_candidate_source = traced_source

    runner.worker_init = initialize
    result = score(directory.name)
    decisions = captured.pop('model').policy.decisions
    priorities = captured.pop('priorities')
    for epoch in decisions:
        for g in epoch['chosen']:
            key=(epoch['simulation_seconds'],g['order'],g['group'],g['vehicle'],g['pickup_index'],g['delivery_index'])
            g['priority']=priorities.get(key)
    output = dict(result=result, groups=groups,
        decisions=[dict(time=d['simulation_seconds'], chosen=d['chosen'], deferred=d['deferred'])
                   for d in decisions if d['chosen'] or d['deferred']], **captured)
    print(json.dumps(output,default=str,allow_nan=False))

if __name__=='__main__':
    replay(*sys.argv[1:])




