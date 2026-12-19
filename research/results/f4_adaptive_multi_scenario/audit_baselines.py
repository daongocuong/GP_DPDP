"""Run from repository root with the archived Windows campaigns mounted."""
from pathlib import Path
from decimal import Decimal as D
from statistics import mean, median, stdev
import csv, hashlib, io, json, sqlite3, zipfile, zlib

T = Path('D:/LA/experiments/training')
O = Path('research/results/f4_adaptive_multi_scenario')
B = T/'F4-DepthMatchedCross-MixedMut-D2-4_I1-I16_M10_r04'
H = T/'F4-DepthMatched-D2-4_r01'
A = T/O.name
DATA = T.parents[1]/'datasets/huawei-xingtian/benchmark'
SOURCE = T.parents[1]/'reports/benchmarks/new10_windows_release/work/source'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def digest(data):
    return hashlib.sha256(data).hexdigest()

def sha(path):
    return digest(path.read_bytes())

def save(name, records):
    with (O/name).open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)

def payload(records):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(records[0]))
    writer.writeheader()
    writer.writerows(records)
    return digest(stream.getvalue().encode())

def check(condition, detail):
    if not condition:
        raise ValueError(detail)

def score(km, delay, fleet):
    return D(str(km))/fleet + D(str(delay))*10000/3600

def inspect_run(path, test, label, train_hash, test_hash):
    cfg, manifest, snapshot, complete, perf, audit, winner, protocol = [
        read(path/(name+'.json')) for name in ('run_config','manifest','snapshot','complete',
        'performance_summary','audit_summary','winner_asts','protocol')]
    winner = winner['winner']
    check(complete['manifest_sha256']==sha(path/'manifest.json') and complete['audit']==audit['status']=='PASS',path)
    for file, expected in snapshot.items():
        check(sha(path/file)==expected, path/file)
    for file in ('winner_asts.json','performance_summary.json','audit_summary.json'):
        check(sha(path/file)==manifest['artifact_sha256'][file],path/file)
    check(sha(path/'protocol.json')==manifest['protocol_sha256'],path)
    check(manifest['train75_percent_payload_sha256']==train_hash and test['orders_sha256']==cfg['test_payload_sha256']==test_hash,path)
    check(test['initial_locations_sha256']==manifest['initial_locations_sha256'] and int(test.get('simulator_seed',0))==cfg['simulator_seed']==0,path)
    check(test['run_id']==cfg['run_id']==path.name and int(test['gp_seed'])==cfg['gp_seed'] and int(test['instance'])==cfg['instance'],path)
    check(test['audit']=='PASS' and D(test['train_J'])==D(winner['train_J']),path)
    for role, key in [('sequencing','hash_s'),('routing','hash_r')]:
        tree = winner[role]
        check(json.loads(tree['canonical_ast'])==tree['ast'] and digest(tree['canonical_ast'].encode())==tree['sha256']==winner[key]==test[key],path)
    check(abs(score(test['distance_km'],test['delay_seconds'],audit['fleet_count'])-D(test['J']))<D('1e-10'),path)
    check(audit['positions']==1000 and not audit['test25_accessed'] and not audit['validation_used'],path)
    gp = protocol['gp']
    check((gp['population'],gp['generations'],gp['crossover_probability'],gp['mutation_probability'],gp['elitism'],gp['tournament'],gp['max_depth_root_zero'])==(100,'G0-G9',.8,.1,2,3,8),path)
    check(cfg['feature_set']=='F4' and cfg['initial_target_depths']==[2,3,4] and cfg['train_fraction']==.75,path)
    context = manifest['config']['feature_context_hashes']['F4']['definition'].copy()
    preflight = read(path/'preflight_checks.json')
    check(preflight['native_backend_worker_count']==perf['workers_requested']==cfg['workers'],path)
    for filename, checksum in context['native_build_manifest']['binary_hashes'].items():
        check(snapshot[filename]==checksum and preflight['native_binary_hashes'][filename.split('.')[0]]==[checksum],path)
    context.pop('round_a_runner_sha256')
    check(len(context['S_schema'])==len(context['R_schema'])==13,path)
    with sqlite3.connect((path/'ledger.sqlite').as_uri()+'?mode=ro',uri=True) as db:
        calls = db.execute("select count(*) from rollout_calls").fetchone()[0]
        check(calls==audit['physical_attempts'],path)
        population = db.execute("select generation,position,pair_hash from positions order by generation,position").fetchall()
        values = {}
        for ph, blob in db.execute("select pair_hash,result_z from evaluations where source_kind='train'"):
            r = json.loads(zlib.decompress(blob))
            seed = r['simulator_seed']
            check(r['audit_status']=='PASS' and r['orders_sha256']==train_hash and r['physical_deliveries']==audit['items'],path)
            check(abs(score(r['total_distance_km'],r['total_delay_seconds'],audit['fleet_count'])-D(r['J_recalculated']))<D('1e-10'),path)
            if seed==0:
                check(r['initial_locations_sha256']==manifest['initial_locations_sha256'],path)
            values[ph,seed]=(D(r['J_recalculated']),D(r['total_delay_seconds']),r['initial_locations_sha256'])
        sizes={ph:(s+r,hs,hr) for ph,s,r,hs,hr in db.execute('select pair_hash,nodes_s,nodes_r,hash_s,hash_r from pairs')}
    expected=set()
    ranks={}
    elite=[]
    for g in range(10):
        group=[ph for gen,pos,ph in population if gen==g]
        check(len(group)==100 and group[:len(elite)]==elite,(path,g,'elite'))
        unique=sorted(set(group),key=lambda ph:(values[ph,0][0],sizes[ph][1:]))
        expected.update((ph,0) for ph in unique)
        if label=='adaptive':
            threshold=values[unique[min(9,len(unique)-1)],0][0]
            selected=[ph for ph in unique[:15] if values[ph,0][0]<=threshold]
            for ph in selected:
                triple=[values[ph,s] for s in range(3)]
                check(len({v[2] for v in triple})==3,path)
                expected.update((ph,s) for s in (1,2))
                ranks[ph]=(sum(v[0] for v in triple)/3,sum(v[1] for v in triple)/3,*sizes[ph])
            elite=sorted(selected,key=ranks.get)[:2]
        else:
            for ph in unique:
                ranks[ph]=(*values[ph,0][:2],*sizes[ph])
            elite=sorted(group,key=ranks.get)[:2]
    check(set(values)==expected and len(values)==audit['physical_successes'],path)
    best=min(ranks,key=ranks.get)
    check(best==winner['pair_hash'] and ranks[best][0]==D(winner['train_J']),path)
    result=dict(run_id=path.name,snapshot=sha(path/'snapshot.json'),repo_revision=cfg['repo_revision'],
        evaluator_commit=manifest['source_commit'],runner=snapshot['round_a_runner.py'],operator=snapshot['f4_depthmatched_operator.py'],
        hash_s=winner['hash_s'],hash_r=winner['hash_r'],train_J=winner['train_J'],train_J0=str(values[best,0][0]),
        test_J=test['J'],late=int(test['late_original_orders']),delay_s=test['delay_seconds'],km=test['distance_km'],
        workers=perf['workers_requested'],seconds=perf['wall_seconds'],rollouts=calls)
    return result,context,population[:100],values,cfg,snapshot

history={r['run_id']:r for r in rows(Path('reports/f4_depthmatched_20261218/multinstance_test25/results.csv'))}
extension={r['run_id']:r for r in read(O/'r04_test25_extension.json')}
archive=zipfile.ZipFile(O.parent/'f4_routing_feature_ablation/evidence.zip')
records=[]
for pair in rows(O/'paired_results.csv'):
    i,s=int(pair['instance']),int(pair['seed'])
    base=f'F4_DMC_MIXW_D24_I{i:02d}_seed{s}_M10'
    old=f'F4_DMD24_I{i:02d}_seed{s}_M10'
    adaptive=base+'_adaptive'
    folder=DATA/f'instance_{i}'
    orders=next(folder.glob('50_*.csv' if i<9 else '100_*.csv'))
    data=sorted(rows(orders),key=lambda x:tuple(map(int,x['creation_time'].split(':'))))
    cut=len(data)*3//4
    train_hash,test_hash=payload(data[:cut]),payload(data[cut:])
    ref=json.loads(archive.read(f'runs/R13/{base}/test25.json')) if i in (3,10) else extension[base]
    record=dict(instance=i,seed=s,train_sha256=train_hash,test_sha256=test_hash,location_sha256=ref['initial_locations_sha256'],
                reference='R13' if i in (3,10) else 'extension')
    runs={}
    for label,path,test in [('historic',H/old,history[old]),('r04',B/base,ref),('adaptive',A/adaptive,read(O/'runs'/adaptive/'test25.json'))]:
        runs[label]=inspect_run(path,test,label,train_hash,test_hash)
        record.update({label+'_'+k:v for k,v in runs[label][0].items()})
    hist,base_run,arm=runs.values()
    check(hist[1]==base_run[1]==arm[1],(i,s,'context'))
    check(hist[2]==base_run[2]==arm[2],(i,s,'G0'))
    check(arm[4]['baseline_snapshot_sha256']==record['r04_snapshot'],base)
    check(all(arm[4][k]==v for k,v in base_run[4].items() if k not in ('run_id','workers')),base)
    check(all(arm[5][k]==v for k,v in base_run[5].items() if k not in ('run.py','round_a_runner.py','run_config.json')),base)
    check(hist[4]['mutation_operator']=='depth_matched_subtree' and base_run[4]['mutation_operator']=='mixed',base)
    for key in ('winner_asts','snapshot','run_config','manifest','performance_summary'):
        check(read(A/adaptive/(key+'.json'))==read(O/'runs'/adaptive/(key+'.json')),key)
    overlaps=set(base_run[3]) & set(arm[3])
    check(all(base_run[3][k]==arm[3][k] for k in overlaps),base)
    record['common_J0']=len(overlaps)
    check(float(pair['f4_test_J'])==float(ref['J']) and float(pair['f4_train_J0'])==float(record['r04_train_J']) and float(pair['test_J'])==float(record['adaptive_test_J']),base)
    ctx=arm[1]
    for file,expected in ctx['pinned_source_hashes'].items():
        check(sha(SOURCE/file)==expected,file)
    for file,key in [(orders,f'instance{i}_orders'),(next(folder.glob('vehicle_info*.csv')),f'instance{i}_fleet'),(DATA/'factory_info.csv','factory_info'),(DATA/'route_info.csv','route_info')]:
        check(sha(file)==ctx['data_hashes'][key+'_csv_sha256'],file)
    record['evaluator_context_without_runner']=digest(json.dumps(ctx,sort_keys=True).encode())
    records.append(record)
check({(r['instance'],r['seed']) for r in records}=={(i,s) for i in (2,3,8,9,10) for s in range(42,47)} and len(records)==25,'matrix')
save('baseline_pairs_audit.csv',records)
print('PASS',sum(r['common_J0'] for r in records))


summary=[]
for instance in [2,3,8,9,10,None]:
    group=[r for r in records if instance is None or r['instance']==instance]
    for method in ('historic','r04','adaptive'):
        def column(field):
            return [float(r[method+'_'+field]) for r in group]
        values=column('test_J')
        other='adaptive' if method=='r04' else 'r04'
        delta=[D(r[method+'_test_J'])-D(r[other+'_test_J']) for r in group]
        summary.append(dict(instance=f'I{instance:02}' if instance else 'All',method=method,n=len(group),
            mean=mean(values),median=median(values),std=stdev(values),worst=max(values),
            zero_delay=column('delay_s').count(0),late=int(sum(column('late'))),delay_s=sum(column('delay_s')),
            km=sum(column('km')),seconds=round(sum(column('seconds')),2),rollouts=int(sum(column('rollouts'))),
            opponent=other,wins=sum(x<0 for x in delta),ties=delta.count(0),win_rate=sum(x<0 for x in delta)/len(group),
            time_vs_r04=sum(column('seconds'))/sum(r['r04_seconds'] for r in group),
            rollouts_vs_r04=sum(column('rollouts'))/sum(r['r04_rollouts'] for r in group)))
save('baseline_summary.csv',summary)
for r in summary:
    if r['method']!='historic':
        print('| {instance} | {method} | {mean:.2f} | {median:.2f} | {std:.2f} | {worst:.2f} | {zero_delay}/{n} | {late} | {wins}/{n} | {seconds:.2f} | {rollouts} |'.format(**r))
