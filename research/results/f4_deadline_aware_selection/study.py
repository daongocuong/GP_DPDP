"""Run E1–E4 against the audited Test25 E0 artifacts."""
import csv
import json
import statistics
import subprocess
import sys
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
from pathlib import Path

ROOT=Path(__file__).resolve().parent
ADAPT=ROOT.parent/'f4_adaptive_multi_scenario'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def csv_read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def csv_save(name,rows):
    with (ROOT/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def run(task):
    pair,method,variant,baseline,old=task
    case=pair['r04_run_id']
    source=subprocess.check_output([sys.executable,'-B',str(ROOT/'replay.py'),method,case,variant],text=True)
    trace=json.loads(source)
    result=trace['result']
    for key in ('hash_s','hash_r','orders_sha256','initial_locations_sha256','simulator_seed','audit'):
        assert result[key]==baseline.get(key,0),(task[:3],key)
    meta=dict(instance=pair['instance'],seed=pair['seed'],method=method,variant=variant)
    groups={}
    for e in trace['decisions']:
        for g in e['chosen']:
            for item in g['items']:
                assert item not in groups
                groups[item]=dict(time=e['time'],vehicle=g['vehicle'])
    original=defaultdict(list)
    for item,spec in trace['items'].items():
        vehicle,arrival=trace['delivery'][item]
        assert groups[item]['vehicle']==vehicle
        original[spec['order']].append((item,vehicle,D(arrival),groups[item]['time']))
    assert set(original)==set(old)
    orders=[]
    for order,events in sorted(original.items()):
        deadline=D(trace['deadlines'][order])
        assert deadline==D(old[order]['deadline_s'])
        arrival=max(event[2] for event in events)
        delay=max(D(0),arrival-deadline)
        previous=D(old[order]['delay_s'])
        status=('new_late' if not previous else 'persistent') if delay else ('resolved' if previous else 'on_time_both')
        orders.append(dict(**meta,order_id=order,deadline_s=str(deadline),arrival_s=str(arrival),
                           delay_s=str(delay),e0_delay_s=str(previous),delta_delay_s=str(delay-previous),
                           status=status,items=json.dumps(events,default=str)))
    late=sum(D(o['delay_s'])>0 for o in orders)
    assert late==int(result['late_original_orders'])
    assert sum(D(o['delay_s']) for o in orders)==D(result['delay_seconds'])
    assert abs(D(result['J'])-(D(result['distance_score'])+D(result['delay_score'])))<D('1e-10')
    metrics=dict(**meta,J=result['J'],late=late,delay_s=result['delay_seconds'],km=result['distance_km'],
                 seconds=result['elapsed_seconds'],new_late=sum(o['status']=='new_late' for o in orders),
                 resolved=sum(o['status']=='resolved' for o in orders),
                 delta_J=str(D(result['J'])-D(baseline['J'])),**trace['parity'])
    for key in ('items','delivery','deadlines'):
        del trace[key]
    return metrics,orders,dict(**meta,**trace)

def main():
    pairs=csv_read(ADAPT/'baseline_pairs_audit.csv')
    assert len(pairs)==25
    prior=defaultdict(dict)
    for row in csv_read(ROOT.parent/'f4_order_failure_analysis/test_orders.csv'):
        prior[row['instance'],row['seed'],row['method']][row['order_id']]=row
    saved={r['run_id']:r for r in read(ADAPT/'r04_test25_extension.json')}
    archive=zipfile.ZipFile(ROOT.parent/'f4_routing_feature_ablation/evidence.zip')
    tasks=[]
    metrics=[]
    for p in pairs:
        case=p['r04_run_id']
        for m in ('r04','adaptive'):
            if m=='adaptive':
                baseline=read(ADAPT/'runs'/p['adaptive_run_id']/'test25.json')
            elif p['reference']=='R13':
                baseline=json.loads(archive.read(f'runs/R13/{case}/test25.json'))
            else:
                baseline=saved[case]
            old=prior[p['instance'],p['seed'],m]
            assert baseline['orders_sha256']==p['test_sha256'] and baseline['initial_locations_sha256']==p['location_sha256']
            assert D(baseline['J'])==D(p[m+'_test_J'])
            assert all(baseline[k]==p[m+'_'+k] for k in ('hash_s','hash_r'))
            assert sum(D(r['delay_s']) for r in old.values())==D(baseline['delay_seconds'])
            metrics.append(dict(instance=p['instance'],seed=p['seed'],method=m,variant='E0',
                J=baseline['J'],late=baseline['late_original_orders'],delay_s=baseline['delay_seconds'],
                km=baseline['distance_km'],seconds=baseline['elapsed_seconds'],new_late=0,resolved=0,
                delta_J='0',s_candidates_checked=0,s_groups_checked=0,r_finalists_checked=0,parity_seconds=0.))
            tasks.extend((p,m,v,baseline,old) for v in ('E1','E2','E3','E4'))
    with ThreadPoolExecutor(max_workers=6) as pool:
        results=list(pool.map(run,tasks))
    assert len(results)==200
    metrics.extend(m for m,_,_ in results)
    csv_save('rollouts',metrics)
    with (ROOT/'decision_trace.jsonl').open('w',encoding='utf8') as f:
        for _,_,trace in results:
            f.write(json.dumps(trace,separators=(',',':'))+'\n')
    csv_save('order_changes',[o for _,orders,_ in results for o in orders])
    groups=defaultdict(list)
    for row in metrics:
        groups['all',row['variant']].append(row)
        groups[row['method'],row['variant']].append(row)
        groups[row['method']+'-I'+row['instance'].zfill(2),row['variant']].append(row)
    summary=[]
    for (method,v),rs in sorted(groups.items()):
        js=[D(r['J']) for r in rs]
        delta=[D(r['delta_J']) for r in rs]
        summary.append(dict(method=method,variant=v,n=len(rs),mean_J=str(statistics.mean(js)),
            std_J=str(statistics.stdev(js)),worst_J=str(max(js)),late=sum(int(r['late']) for r in rs),
            total_delay_s=str(sum(D(r['delay_s']) for r in rs)),km=str(sum(D(r['km']) for r in rs)),
            zero_delay=sum(int(r['late'])==0 for r in rs),better_J=sum(x<0 for x in delta),
            worse_J=sum(x>0 for x in delta),new_late=sum(r['new_late'] for r in rs),
            resolved=sum(r['resolved'] for r in rs),median_seconds=statistics.median(r['seconds'] for r in rs),
            total_seconds=sum(r['seconds'] for r in rs),parity_seconds=sum(r['parity_seconds'] for r in rs),
            s_candidates_checked=sum(r['s_candidates_checked'] for r in rs),
            r_finalists_checked=sum(r['r_finalists_checked'] for r in rs)))
    csv_save('summary',summary)
    print('PASS',len(results),'new rollouts')

if __name__=='__main__':
    main()
