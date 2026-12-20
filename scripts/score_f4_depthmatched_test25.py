import csv,io,json,os,sys,time
from pathlib import Path
from decimal import Decimal
from statistics import mean,stdev
from concurrent.futures import ThreadPoolExecutor
import subprocess
from resume_f4_depthmatched_i1_i16 import ROOT,SOURCE,DATA,read,sha,digest,completed,verify_snapshot,count_items
out=ROOT.parents[2]/'GP_DPDP/reports/f4_depthmatched_20261218/multinstance_test25'
if os.environ.get("GP_DPDP_TEST25_CAMPAIGN"):
 ROOT=Path(os.environ["GP_DPDP_TEST25_CAMPAIGN"])
 out=ROOT
def score(case):
 d=ROOT/case
 c=read(d/'run_config.json')
 verify_snapshot(d)
 assert completed(d)
 w=read(d/'winner_asts.json')['winner']
 assert sha(d/'winner_asts.json')==read(d/'manifest.json')['artifact_sha256']['winner_asts.json']
 sys.path.insert(0,str(d))
 import round_a_runner as a
 a.FEATURE_SETS=('F4',)
 a.worker_init(str(SOURCE),str(DATA),str(d))
 e=a._E04
 f,=(DATA/f'instance_{a.INSTANCE}').glob(f'{a.TOTAL_SOURCE_ORDERS}_*.csv')
 rows=sorted(e.dataset_rows(f,'order'), key=lambda r:e.seconds(r['creation_time']))[a.TRAIN_ORDER_COUNT:]
 buf=io.StringIO(newline='')
 writer=csv.DictWriter(buf,fieldnames=list(rows[0]))
 writer.writeheader()
 writer.writerows(rows)
 payload=buf.getvalue().encode()
 h=digest(payload)
 assert h==c['test_payload_sha256'] and len(rows)==c['test_orders']
 p=dict(a._TRAIN_PARTITION,orders=rows,order_ids=[r['order_id'] for r in rows],orders_count=len(rows),items=count_items(rows),payload=payload,partition_orders_sha256=h)
 a._TRAIN_PARTITION=p
 a.TRAIN_ORDER_COUNT=p['orders_count']
 a.EXPECTED_TRAIN_ITEMS=p['items']
 key=digest((case+h).encode())
 t=time.perf_counter()
 r=a.worker_rollout(dict(eval_key=key,architecture='Q1p',seed_gp=c['gp_seed'],instance=a.INSTANCE,partition='test25',feature_set='F4',trees=[w['sequencing']['ast'],w['routing']['ast']]))
 j=a.validate_rollout_result(r,key,p,[w['hash_s'],w['hash_r']])
 loc=r['initial_locations_sha256']
 assert loc==read(d/'run_control_manifest.json')['initial_locations_sha256']
 km,delay=map(lambda x:Decimal(str(x)),[r['total_distance_km'],r['total_delay_seconds']])
 return dict(instance=a.INSTANCE, mutation=c['mutation'], run_id=case,gp_seed=c['gp_seed'],feature_set='F4',generations='G0-G9',train_J=w['train_J'],first_generation=w['first_generation'],hash_s=w['hash_s'],hash_r=w['hash_r'],test_orders=len(rows),test_items=p['items'],distance_km=str(km),distance_score=str(km/Decimal(a.FLEET_COUNT)),delay_seconds=str(delay),delay_score=str(delay*10000/3600),late_original_orders=r['late_original_orders'],J=j,J_reported=r['J_reported'],J_error=str(abs(Decimal(j)-Decimal(str(r['J_reported'])))),audit='PASS',audit_decisions=r['audit_decisions'],physical_deliveries=r['physical_deliveries'],initial_locations_sha256=loc,orders_sha256=h,elapsed_seconds=round(time.perf_counter()-t,6),attempt_status='PASS')
def save(path, rows):
 tmp=path.with_suffix('.tmp')
 with tmp.open('w',newline='',encoding='utf8') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]))
  writer.writeheader()
  writer.writerows(rows)
 tmp.replace(path)
if len(sys.argv)>1:
 print(json.dumps(score(sys.argv[1])))
else:
 rows={}
 if (out/'results.csv').exists():
  with (out/'results.csv').open(newline='') as f:
   rows={r['run_id']:r for r in csv.DictReader(f) if r['audit']==r['attempt_status']=='PASS'}
 cases=read(ROOT/'matrix.json')
 print(f'Reused {len(rows)}',flush=True)
 def run(c):
  return json.loads(subprocess.check_output([sys.executable,'-B',__file__,c['run_id']],text=True).splitlines()[-1])
 with ThreadPoolExecutor(max_workers=6) as pool:
  for r in pool.map(run,[c for c in cases if c['run_id'] not in rows]):
   rows[r['run_id']]=r
   if len(rows)%10==0: print(len(rows),flush=True)
 assert set(rows)=={c['run_id'] for c in cases}
 save(out/'results.csv',[rows[c['run_id']] for c in cases])
 summary=[]
 for i,m in sorted({(c['instance'],c['mutation']) for c in cases}):
   v=[Decimal(str(r['J'])) for r in rows.values() if int(r['instance'])==i and float(r['mutation'])==m]
   assert len(v)==5
   summary.append(dict(instance=i,mutation=f'{m:.0%}',n=len(v),mean_test25_J=f'{mean(v):.6f}',sample_sd_test25_J=f'{stdev(v):.6f}'))
 save(out/'mean_sd_by_instance.csv',summary)
