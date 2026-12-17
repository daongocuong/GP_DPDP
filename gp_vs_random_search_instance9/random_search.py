"""Deterministic fitness-independent candidate preparation; no simulator imports.

Evaluation is intentionally not launched while campaign prerequisites are unmet.
"""
import argparse,csv,hashlib,json,random
from pathlib import Path
B=Path(__file__).resolve().parent
A=Path(r'D:\LA\ablation_instance9_e1')
M=Path(r'D:\LA\ablation_instance9_matrix')
P=Path(r'D:\LA\dvrpsim')
R=P/'gp_runs/dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def hash_value(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write_new_or_same(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():
        if read(p)!=value:raise ValueError('Preserving different existing artifact: '+str(p))
    else:p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def table(p,rows):
    if p.exists():return
    with p.open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def tree(rng,depth,full,features):
    if depth==0 or (not full and rng.random()<.35):
        if rng.random()<.8:return dict(feature=rng.choice(features))
        return dict(const=round(rng.uniform(-2,2),3))
    return dict(op=rng.choice(['+','-','*','/']),args=[tree(rng,depth-1,full,features),tree(rng,depth-1,full,features)])
def shape(t):
    children=[shape(c) for c in t.get('args',[])]
    return 1+sum(n for n,d in children),max([d+1 for n,d in children],default=0)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','sample']);parser.add_argument('--additional',type=int,default=12);args=parser.parse_args()
    source=read(R/'experiment_config.json');protocol=read(R/'protocol.json');cfg=read(M/'ABLATION_CONFIGS/C2.json')
    frozen=dict(schema='gp-vs-rs-preregistered-v1',selected_configuration='C2',selection_reason='Matches historical audited Train75/depth8 native NEW; not chosen by Test or an ablation winner',status='BLOCKED_EVALUATION_PREREQUISITES',train_orders=75,validation=None,test_orders=25,maximum_depth=8,maximum_nodes=None,primary_selection='valid unique trees sorted Decimal Train J, nodes, canonical AST',gp_seed=42,rs_additional_seed=42,rs_rng_stream='fresh independent random.Random(42) after fixed G0, not GP breeding RNG',simulator_seed=0,time_slot_seconds=600,methods={'RS100':100,'RS1000':1000,'GP100':100,'GP1000':1000},g0_manifest_sha256=sha(R/'g0_population_manifest.json'),g0_reference_sha256=cfg['g0_reference']['sha256'],dataset=cfg['dataset'],test=cfg['test'],common=cfg['common'],features=source['gp']['features'],primitives=source['gp']['primitives'],source_files=cfg['source_files'],source_metadata=str(R/'experiment_config.json'),historical_evaluation_fingerprint=protocol['evaluation_fingerprints']['gp:train'],campaign_evaluation_fingerprint=None,rs_sampling=dict(target_depth='uniform integer 0..8 independently per request101..1000',method='Full/Grow Bernoulli 0.5 independently',grow_stop_probability=.35,leaf_feature_probability=.8,constant='round(uniform(-2,2),3)',deduplicate=False,maximum_binary_nodes=511,rationale='Broad depth support including depth8; Full component covers large trees, Grow covers small irregular trees. Not uniform over all ASTs and not matched to fitness-adaptive GP complexity distribution.'),reuse_status='NOT_ACCEPTED; historical GP is reference only until full provenance gate',workers=None,pilot_workers_proposed=1,stop_conditions=['trainer state unverified','source or dataset mismatch','invalid pilot or unresolved behavior difference'],test_observed_historically=True)
    write_new_or_same(B/'RANDOM_SEARCH_CONFIG.json',frozen)
    for entry in frozen['source_files']:
        assert sha(entry['path'])==entry['sha256'],entry['path']
    for entry in [*frozen['dataset'].values(),*frozen['test'].values(),*frozen['common'].values()]:
        if isinstance(entry,dict) and 'path' in entry:assert sha(entry['path'])==entry['sha256']
    g0=read(R/'g0_population_manifest.json')['members'];assert len(g0)==100
    out=[]
    for i,m in enumerate(g0,1):
        t=json.loads(m['canonical']);assert hash_value(t)==m['canonical_sha256'];n,d=shape(t)
        assert n==m['nodes'] and d==m['depth']
        write_new_or_same(B/'trees'/f'request_{i:04d}.json',dict(tree=t,tree_hash=hash_value(t),request=i,origin='shared G0',nodes=n,depth=d))
        out.append(dict(request=i,tree_hash=hash_value(t),nodes=n,depth=d,origin='shared G0',seed=42,train_J='',valid_J='',test_J='',wall_seconds='',rollout_seconds='',cache_hit='',status='PENDING_PROVENANCE_OR_EVALUATION'))
    if args.action=='sample':
        if not 1<=args.additional<=900:parser.error('additional must be 1..900')
        rng=random.Random(42)
        for offset in range(args.additional):
            d=rng.randint(0,8);full=rng.random()<.5;t=tree(rng,d,full,frozen['features']);n,actual=shape(t)
            assert actual<=8 and n<=511 and n%2==1
            i=101+offset
            write_new_or_same(B/'trees'/f'request_{i:04d}.json',dict(tree=t,tree_hash=hash_value(t),request=i,origin='independent RS',target_depth=d,method='Full' if full else 'Grow',nodes=n,depth=actual,seed=42))
            out.append(dict(request=i,tree_hash=hash_value(t),nodes=n,depth=actual,origin='independent RS',seed=42,train_J='',valid_J='',test_J='',wall_seconds='',rollout_seconds='',cache_hit='',status='GENERATED_NOT_EVALUATED'))
        write_new_or_same(B/f'SAMPLER_PILOT_{args.additional}.json',dict(additional_generated=args.additional,rollouts=0,fitness_evaluations=0,hashes=[x['tree_hash'] for x in out[100:]],coverage_target_depth=sorted({read(B/'trees'/f'request_{i:04d}.json')['target_depth'] for i in range(101,101+args.additional)}),max_observed_nodes=max(x['nodes'] for x in out[100:]),note='Sampler structural checks only; evaluator pilot NOT RUN. Do not tune sampling based on fitness.'))
    # Canonical 1000-request table: untouched future slots are explicitly pending.
    existing={x['request']:x for x in out}
    template=out[0]
    allrows=[]
    for i in range(1,1001):
        row=existing.get(i)
        if row is None:row={k:'' for k in template};row.update(request=i,seed=42,origin='independent RS',status='NOT_GENERATED_NOT_EVALUATED')
        allrows.append(row)
    # Separate sample tables preserve previous preparation, never overwrite scores.
    filename='RANDOM_SEARCH_RESULTS.csv' if args.action=='prepare' else f'SAMPLER_REQUESTS_{args.additional}.csv'
    table(B/filename,allrows)
    if args.action=='sample':
        main=B/'RANDOM_SEARCH_RESULTS.csv'
        current=list(csv.DictReader(main.open(encoding='utf-8')))
        for row,new in zip(current,allrows):
            if not new['tree_hash']:continue
            if row['tree_hash'] and row['tree_hash']!=new['tree_hash']:raise ValueError('Inventory hash mismatch')
            if row['train_J']:continue
            row.update({k:str(v) for k,v in new.items()})
        temporary=main.with_suffix('.csv.tmp')
        with temporary.open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(current[0]));w.writeheader();w.writerows(current)
        temporary.replace(main)
    print('Prepared',len(out),'trees; simulation rollouts=0; config sha256='+sha(B/'RANDOM_SEARCH_CONFIG.json'))
if __name__=='__main__':main()
