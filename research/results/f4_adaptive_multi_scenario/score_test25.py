import csv,io,json,os,sys,time
from pathlib import Path
from decimal import Decimal
from statistics import mean,stdev
from concurrent.futures import ThreadPoolExecutor
import subprocess
from support import ROOT,SOURCE,DATA,read,sha,digest,completed,verify_snapshot,count_items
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
 return dict(instance=a.INSTANCE, mutation=c['mutation'], run_id=case,gp_seed=c['gp_seed'],feature_set='F4',generations=read(d/'audit_summary.json')['generations'],simulator_seed=0,train_J=w['train_J'],first_generation=w['first_generation'],hash_s=w['hash_s'],hash_r=w['hash_r'],test_orders=len(rows),test_items=p['items'],distance_km=str(km),distance_score=str(km/Decimal(a.FLEET_COUNT)),delay_seconds=str(delay),delay_score=str(delay*10000/3600),late_original_orders=r['late_original_orders'],J=j,J_reported=r['J_reported'],J_error=str(abs(Decimal(j)-Decimal(str(r['J_reported'])))),audit='PASS',audit_decisions=r['audit_decisions'],physical_deliveries=r['physical_deliveries'],initial_locations_sha256=loc,orders_sha256=h,elapsed_seconds=round(time.perf_counter()-t,6),attempt_status='PASS')
if __name__ == '__main__':
 print(json.dumps(score(sys.argv[1])))


