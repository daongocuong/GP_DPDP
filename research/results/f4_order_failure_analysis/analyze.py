"""Build order, decision and Train75 selection evidence for b02ee39."""
import csv
import json
import sqlite3
import subprocess
from statistics import correlation
import sys
import zipfile
import zlib
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
from pathlib import Path

from audit_support import run_path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent/'f4_adaptive_multi_scenario'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def rows(path):
    return list(csv.DictReader(path.open(encoding='utf-8-sig', newline='')))

def save(name, records):
    with (OUT/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)

def replay(task):
    pair,method = task
    name = pair['r04_run_id']
    evidence = json.loads(subprocess.check_output(
        [sys.executable,'-B',str(OUT/'replay.py'),method,name],text=True))
    result = evidence['result']
    for field in ('test_J','late','delay_s','km'):
        key = dict(test_J='J',late='late_original_orders',delay_s='delay_seconds',km='distance_km')[field]
        assert D(str(result[key]))==D(pair[method+'_'+field]),(name,method,field)
    for key in ('hash_s','hash_r'):
        assert result[key]==pair[method+'_'+key]
    assert result['orders_sha256']==pair['test_sha256']
    assert result['initial_locations_sha256']==pair['location_sha256']
    assert result['audit']=='PASS'
    label = dict(instance=pair['instance'],seed=pair['seed'],method=method)
    items = defaultdict(list)
    chosen = {}
    deferred = Counter()
    for epoch in evidence['decisions']:
        for group in epoch['chosen']:
            chosen[epoch['time'],group['order'],group['group']] = group
            for item in group['items']:
                items[item].append((epoch['time'],group))
        for group in epoch['deferred']:
            deferred[group['order']]+=1
    orders = defaultdict(list)
    for item,spec in evidence['items'].items():
        vehicle,arrival = evidence['delivery'][item]
        [(at,decision)] = items[item]
        assert decision['vehicle']==vehicle
        orders[spec['order']].append((item,vehicle,D(arrival),at,spec['release']))
    output = []
    for order,events in sorted(orders.items()):
        deadline = D(evidence['deadlines'][order])
        last = max(x[2] for x in events)
        delay = max(D(0),last-deadline)
        output.append(dict(**label,order_id=order,release_s=events[0][4],deadline_s=str(deadline),
            arrival_s=str(last),delay_s=str(delay),vehicles='|'.join(sorted({x[1] for x in events})),
            insertion_times_s='|'.join(map(str,sorted({x[3] for x in events}))),
            last_item_vehicles='|'.join(sorted({x[1] for x in events if x[2]==last})),
            deferred_epochs=deferred[order],item_events=json.dumps(events,default=str)))
    assert sum(D(r['delay_s'])>0 for r in output)==int(result['late_original_orders'])
    assert sum(D(r['delay_s']) for r in output)==D(result['delay_seconds'])
    trace = []
    for failure in (r for r in output if D(r['delay_s'])>0):
        order = failure['order_id']
        due = D(failure['deadline_s'])
        for g in evidence['groups']:
            if g['order']!=order and order not in g['prior_forecast']:
                continue
            decision = chosen.get((g['time'],g['order'],g['group']))
            finalists = g['finalists']
            selected = next((c for c in finalists if decision and all(c[k]==decision[k] for k in
                       ('vehicle','pickup_index','delivery_index'))),None)
            prior = g['prior_forecast'].get(order)
            after = selected['forecast'].get(order) if selected else None
            feasible_on_time = sum(order in c['forecast'] and D(str(c['forecast'][order]))<=due for c in finalists)
            if g['order']!=order and (prior is None or after is None or prior==after):
                continue
            trace.append(dict(**label,late_order=order,inserted_order=g['order'],time_s=g['time'],group=g['group'],
                feasible_before_S=g['counts']['feasible'],examined=g['counts']['examined'],
                rejection_counts=json.dumps(g['rejections']),routing_finalists=len(finalists),
                on_time_finalists=feasible_on_time,prior_arrival_s=prior,selected_arrival_s=after,
                selected_vehicle=selected['vehicle'] if selected else '',selected_R_score=decision['ranking_score'] if decision else '',
                prior_routes=json.dumps(g['prior_routes']),finalists=json.dumps([
                    {**{k:v for k,v in c.items() if k!='forecast'},'arrival':c['forecast'].get(order)} for c in finalists])))
    return output,trace

def population(pair,method):
    path=run_path(method,pair['r04_run_id'])
    winner=read(path/'winner_asts.json')['winner']
    top=read(path/'top5_pairs.json')['entries']
    data=defaultdict(dict)
    with sqlite3.connect((path/'ledger.sqlite').as_uri()+'?mode=ro',uri=True) as db:
        for ph,blob in db.execute("select pair_hash,result_z from evaluations where source_kind='train'"):
            r=json.loads(zlib.decompress(blob))
            data[ph][r['simulator_seed']]=(D(r['J_recalculated']),int(r['late_original_orders']))
    champ=data[winner['pair_hash']]
    adaptive=method=='adaptive'
    def fitness(s):
        return sum(x[0] for x in s.values())/len(s)
    def late(s):
        return sum(x[1] for x in s.values())
    eligible={ph:s for ph,s in data.items() if not adaptive or set(s)=={0,1,2}}
    assert fitness(champ)==D(winner['train_J'])
    top_hashes={r['pair_hash'] for r in top}
    candidates=[]
    for ph,s in eligible.items():
        if late(s)<late(champ) and fitness(s)>fitness(champ):
            candidates.append(dict(instance=pair['instance'],seed=pair['seed'],method=method,
                pair_hash=ph,top5=int(ph in top_hashes),late_sum=late(s),fitness=str(fitness(s)),
                champion_late_sum=late(champ),champion_fitness=str(fitness(champ))))
    return dict(instance=pair['instance'],seed=pair['seed'],method=method,population=len(data),
                comparable=len(eligible),champion_train_late_seed0=champ[0][1],
                champion_train_late_sum=late(champ),test_late=pair[method+'_late'],
                population_fewer_late_seed0=sum(s[0][1]<champ[0][1] for s in data.values()),
                fewer_late_higher_fitness=len(candidates),
                top5_fewer_late_higher_fitness=sum(c['top5'] for c in candidates)),candidates

def main():
    pairs=rows(ROOT/'baseline_pairs_audit.csv')
    tasks=[(p,m) for p in pairs for m in ('r04','adaptive')]
    with ThreadPoolExecutor(max_workers=6) as pool:
        results=list(pool.map(replay,tasks))
    orders=[row for group,_ in results for row in group]
    traces=[row for _,group in results for row in group]
    failures=[r for r in orders if D(r['delay_s'])>0]
    save('test_orders',orders)
    save('late_orders',failures)
    save('decision_trace',traces)
    repeats=[]
    for instance,order in sorted({(r['instance'],r['order_id']) for r in failures}):
        group=[r for r in failures if (r['instance'],r['order_id'])==(instance,order)]
        repeats.append(dict(instance=instance,order_id=order,
            r04_seeds='|'.join(r['seed'] for r in group if r['method']=='r04'),
            adaptive_seeds='|'.join(r['seed'] for r in group if r['method']=='adaptive'),
            total=len(group),max_delay_s=str(max(D(r['delay_s']) for r in group))))
    save('recurrence',repeats)
    pops=[population(p,m) for p,m in tasks]
    selection=[r for r,_ in pops]
    save('train_selection',selection)
    counts=[]
    for method in ('r04','adaptive'):
        for instance in ('all','2','3','8','9','10'):
            matched=[r for r in selection if r['method']==method and
                     (instance=='all' or r['instance']==instance)]
            train=[int(r['champion_train_late_seed0']) for r in matched]
            test=[int(r['test_late']) for r in matched]
            counts.append(dict(method=method,instance=instance,n=len(matched),
                               pearson=correlation(train,test) if len(set(train))>1 and len(set(test))>1 else '',
                               train_total=sum(train),test_total=sum(test)))
    save('train_test_correlation',counts)
    candidates=[c for _,cs in pops for c in cs]
    if candidates:
        save('train_selection_candidates',candidates)
    comparison=[]
    archive=zipfile.ZipFile(OUT.parent/'f4_routing_feature_ablation/evidence.zip')
    for i in sorted({p['instance'] for p in pairs}):
        key=f'vnsme/I{int(i):02d}/test25/comparison.json'
        if key not in archive.namelist():
            continue
        ref=json.loads(archive.read(key))
        p=next(p for p in pairs if p['instance']==i)
        assert ref['orders_sha256']==p['test_sha256'] and ref['initial_locations_sha256']==p['location_sha256']
        comparison.append(dict(instance=i,J=ref['J'],late=ref['late_orders'],delay_s=ref['delay_seconds'],
                               distance_km=ref['km'],orders_sha256=ref['orders_sha256'],
                               location_sha256=ref['initial_locations_sha256']))
    save('vnsme',comparison)
    print(len(results),len(orders),len(failures),len(traces),len(repeats),len(candidates))

if __name__=='__main__':
    main()

