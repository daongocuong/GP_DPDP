from pathlib import Path
from decimal import Decimal
import csv, json, hashlib, statistics, sys

ROOT=Path(r'D:\LA')
OUT=ROOT/'dvrpsim/research_analysis/TN01_MULTISEED_42_44'
CONFIG={'A1':(55,5,63),'A2':(75,5,63),'C1':(55,8,None),'C2':(75,8,None)}
SOURCES={
42:{'A1':ROOT/'ablation_instance9_matrix_parallel/runs/w16/A1','A2':ROOT/'ablation_instance9_matrix_parallel/runs/w16/A2','C1':ROOT/'ablation_instance9_matrix_parallel/runs/w16/C1','C2':ROOT/'dvrpsim/gp_runs/dpdp_100_orders_pop100_train75_no_validation_depth8_seed42_r05'},
43:{c:ROOT/f'dvrpsim/gp_runs/tn01_multiseed_instance9/seed43/{c}' for c in CONFIG},
44:{c:ROOT/f'dvrpsim/gp_runs/tn01_multiseed_instance9_seed44/seed44/{c}' for c in CONFIG}}
FEATURES=['delta_distance_km','delta_tardiness_seconds','delta_waiting_seconds','new_order_slack_seconds','min_residual_capacity']
READ_FILES=set()
def read(p):
 p=Path(p);READ_FILES.add(p.resolve());return json.loads(p.read_text(encoding='utf-8'))
def digest(p):
 p=Path(p);READ_FILES.add(p.resolve());return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,rows):
 rows=list(rows); p=OUT/'data'/name
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with p.open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=keys or ['status'],extrasaction='ignore');w.writeheader();w.writerows(rows)
def flat(x,p=''):
 d={}
 if isinstance(x,dict):
  for k,v in x.items(): d.update(flat(v,f'{p}.{k}' if p else k))
 elif isinstance(x,list): d[p]=json.dumps(x,ensure_ascii=False,sort_keys=True)
 else:d[p]=x
 return d
def walk(n,ops,feats,erc):
 if not isinstance(n,dict):return
 if 'op' in n:
  ops[n['op']]=ops.get(n['op'],0)+1
  for a in n.get('args',[]):walk(a,ops,feats,erc)
 elif 'feature' in n:feats[n['feature']]=feats.get(n['feature'],0)+1
 elif 'const' in n:erc.append(n['const'])

runs={}; genrows=[]; trees=[]; top10=[]; evidence=[]; inv=[]; pop_feature_rows=[]; best_tree_rows=[]
for seed,cs in SOURCES.items():
 for cfg,base in cs.items():
  key=f'{cfg}_seed{seed}'; od=base/'official_training'; tr=read(od/'training_result.json')
  gp=tr.get('gp_test',tr.get('development',tr))
  if not ('J' in gp or 'development_J' in gp):
   gp=next((v for v in tr.values() if isinstance(v,dict) and ('J' in v or 'development_J' in v)),{})
  j=gp.get('J',gp.get('development_J')); h=tr.get('selected_tree_sha256') or gp.get('tree_sha256')
  select=read(od/'selection_decision.json') if (od/'selection_decision.json').exists() else {}
  tf=next((p for p in (base/'trees').glob('*.json') if h and h in p.name),None)
  if tf is None: tf=next((p for p in (base/'trees').glob('*.json') if read(p).get('tree_sha256')==h),None)
  tree=read(tf) if tf else {}; expr=tree.get('expression',gp.get('expression'))
  bestsofar=None; members_all=[]; feature_cache={}
  for g in range(10):
   p=od/f'g{g}.json'
   if not p.exists():continue
   obj=read(p); ms=obj.get('members',[]); valid=[Decimal(str(m['train_J'])) for m in ms if m.get('train_J') is not None and m.get('valid',True)]
   best=min(valid) if valid else None; bestsofar=min(bestsofar,best) if bestsofar is not None and best is not None else best
   depths=[m['depth'] for m in ms if isinstance(m.get('depth'),int)]; nodes=[m['nodes'] for m in ms if isinstance(m.get('nodes'),int)]; hashes=[m.get('tree_sha256') for m in ms if m.get('tree_sha256')]
   prev=set()
   if g and (od/f'g{g-1}.json').exists():prev={m.get('tree_sha256') for m in read(od/f'g{g-1}.json').get('members',[])}
   vals=sorted(float(v) for v in valid)
   q=lambda frac: (vals[min(len(vals)-1,int((len(vals)-1)*frac))]+vals[min(len(vals)-1,int((len(vals)-1)*frac))+1])/2 if False else (vals[int((len(vals)-1)*frac)]*(1-((len(vals)-1)*frac%1))+vals[min(len(vals)-1,int((len(vals)-1)*frac)+1)]*((len(vals)-1)*frac%1)) if vals else None
   genrows.append({'run':cfg,'seed':seed,'generation':g,'best_J':str(best) if best is not None else None,'mean_J':str(sum(valid)/len(valid)) if valid else None,'median_J':str(statistics.median(valid)) if valid else None,'std_J_sample':statistics.stdev(map(float,valid)) if len(valid)>1 else None,'worst_J':str(max(valid)) if valid else None,'best_so_far_J':str(bestsofar) if bestsofar is not None else None,'distinct_fitness_count':obj.get('distinct_fitness_count'),'P10_J':q(.1),'P25_J':q(.25),'P75_J':q(.75),'P90_J':q(.9),'valid_count':len(valid),'invalid_count':len(ms)-len(valid),'unique_genotypes':len(set(hashes)),'duplicate_count':len(hashes)-len(set(hashes)),'new_vs_previous_gen':sum(hh not in prev for hh in hashes) if g else len(set(hashes)),'mean_depth':statistics.mean(depths) if depths else None,'median_depth':statistics.median(depths) if depths else None,'max_depth':max(depths) if depths else None,'mean_nodes':statistics.mean(nodes) if nodes else None,'median_nodes':statistics.median(nodes) if nodes else None,'max_nodes':max(nodes) if nodes else None,'cache_hits':obj.get('cache_hit_count'),'cache_misses':obj.get('cache_miss_count'),'runtime_s':obj.get('generation_elapsed_wall_seconds'),'rollout_wall_s':obj.get('actual_rollout_wall_seconds')})
   best_member=min((m for m in ms if m.get('train_J') is not None),key=lambda m:Decimal(str(m['train_J'])),default={})
   best_tree_rows.append({'run':cfg,'seed':seed,'generation':g,'best_J':str(best) if best is not None else None,'tree_hash':best_member.get('tree_sha256'),'expression':best_member.get('expression'),'depth':best_member.get('depth'),'nodes':best_member.get('nodes')})
   fc={f:0 for f in FEATURES};fp={f:0 for f in FEATURES}
   for m in ms:
    hh=m.get('tree_sha256');tp=Path(m['tree_path']) if m.get('tree_path') else None
    if hh not in feature_cache and tp and tp.exists():
     try:
      tt=read(tp);oo={};ff={};ee=[];walk(tt.get('tree'),oo,ff,ee);feature_cache[hh]=ff
     except Exception:feature_cache[hh]={}
    ff=feature_cache.get(hh,{})
    for f in FEATURES:fc[f]+=ff.get(f,0)>0;fp[f]+=ff.get(f,0)
   for f in FEATURES:pop_feature_rows.append({'run':cfg,'seed':seed,'generation':g,'feature':f,'individual_prevalence':fc[f]/len(ms) if ms else None,'total_occurrences':fp[f],'population_size':len(ms)})
   members_all.extend((g,m) for m in ms)
  gs={z['generation']:z for z in genrows if z['run']==cfg and z['seed']==seed}
  score=gp.get('independent_score',{})
  rollout=base/'rollouts'/'test'/str(h); raw=read(rollout/'runner'/'result.json') if (rollout/'runner'/'result.json').exists() else {}; rawscore=raw.get('score',{})
  tardies=[float(v) for v in rawscore.get('tardiness_by_original_order_seconds',{}).values()]; late=[v for v in tardies if v>0]
  provenance=(select.get('candidates') or [{}])[0].get('population_provenance',[{}])[0]
  uniq_status={m.get('tree_sha256'):m for _,m in members_all if m.get('tree_sha256')}
  invalid_unique=sum(not m.get('valid',True) for m in uniq_status.values()); timeout_unique=sum(m.get('timeout_status') not in (None,'',False,'NONE') for m in uniq_status.values())
  trace=rollout/'stage_trace.jsonl'
  result={'run':cfg,'seed':seed,'train_size':CONFIG[cfg][0],'max_depth':CONFIG[cfg][1],'max_nodes':CONFIG[cfg][2],'development_J':j,'distance_km':score.get('total_distance_km'),'tardiness_seconds':score.get('total_tardiness_seconds'),'late_original_orders':rawscore.get('late_original_orders'),'on_time_rate':(len(tardies)-len(late))/len(tardies) if tardies else None,'mean_delay_per_late_order_s':sum(late)/len(late) if late else 0,'max_order_delay_s':max(late) if late else 0,'completed_orders':gp.get('completed_orders'),'completed_items':gp.get('completed_items'),'decision_count':gp.get('decision_count'),'candidate_evaluations':gp.get('candidate_evaluations'),'actual_rollout_s':gp.get('actual_wall_seconds'),'evaluator_wall_s':gp.get('total_evaluator_wall_seconds'),'development_decision_trace_sha256':digest(trace) if trace.exists() else 'MISSING','execution_log_sha256':digest(rollout/'runner'/'result.json') if (rollout/'runner'/'result.json').exists() else 'MISSING','route_hash':'UNKNOWN_NOT_RETAINED','feasibility':gp.get('feasibility_status'),'independent_score_matches_runner':gp.get('independent_score_matches_runner'),'best_train_G0':gs.get(0,{}).get('best_J'),'best_train_G9':gs.get(9,{}).get('best_J'),'best_train_improvement':float(gs[0]['best_J'])-float(gs[9]['best_J']) if gs.get(0,{}).get('best_J') and gs.get(9,{}).get('best_J') else None,'mean_train_G0':gs.get(0,{}).get('mean_J'),'mean_train_G9':gs.get(9,{}).get('mean_J'),'median_train_G0':gs.get(0,{}).get('median_J'),'median_train_G9':gs.get(9,{}).get('median_J'),'selected_generation':select.get('selected_generation',select.get('generation',provenance.get('generation'))),'selected_member':select.get('selected_member',select.get('member',provenance.get('member'))),'selected_hash':h,'depth':tree.get('depth'),'nodes':tree.get('nodes'),'expression':expr,'tree_file':str(tf) if tf else None,'invalid_unique_train_rollouts':invalid_unique,'timeout_unique_train_rollouts':timeout_unique,'source_dir':str(base)}
  acceptance=read(od/'acceptance.json') if (od/'acceptance.json').exists() else {}
  selected_gens=[g for g,m in members_all if m.get('tree_sha256')==h]
  result['selected_first_generation']=min(selected_gens) if selected_gens else 'UNKNOWN'
  for field in ['training_wall_seconds','development_wall_seconds','evaluation_requests','unique_train_rollouts','cache_hits','cache_hit_rate','unique_trees','duplicate_tree_ratio','selected_generation','selected_member','selected_depth','selected_nodes','improvement_pct']:
   result[field]=acceptance.get(field,result.get(field))
  gro=[z for z in genrows if z['run']==cfg and z['seed']==seed]
  result['evaluation_requests']=result.get('evaluation_requests') or sum(z['valid_count']+z['invalid_count'] for z in gro)
  result['cache_hits']=result.get('cache_hits') if result.get('cache_hits') is not None else sum(z['cache_hits'] or 0 for z in gro)
  result['unique_train_rollouts']=result.get('unique_train_rollouts') or sum(z['cache_misses'] or 0 for z in gro)
  result['unique_trees']=result.get('unique_trees') or len({m.get('tree_sha256') for _,m in members_all if m.get('tree_sha256')})
  if j is not None and result['distance_km'] is not None and result['tardiness_seconds'] is not None:
   recalc=Decimal(str(result['distance_km']))/5+Decimal(10000)*Decimal(str(result['tardiness_seconds']))/3600;result['recomputed_J']=str(recalc);result['score_match']=recalc==Decimal(str(j))
  else:result['recomputed_J']='MISSING';result['score_match']='UNKNOWN'
  runs[key]=result
  if tf:
   (OUT/'trees'/f'{cfg}_seed{seed}.json').write_text(json.dumps(tree,ensure_ascii=False,indent=2),encoding='utf-8')
   ops={};feats={};erc=[];walk(tree.get('tree'),ops,feats,erc)
   trees.append({'run':cfg,'seed':seed,'tree_hash':h,'AST_JSON':json.dumps(tree.get('tree'),ensure_ascii=False,separators=(',',':')),'expression':expr,'depth':tree.get('depth'),'nodes':tree.get('nodes'),'add':ops.get('+',0),'subtract':ops.get('-',0),'multiply':ops.get('*',0),'divide':ops.get('/',0),'ERC_count':len(erc),'ERC_values':json.dumps(erc),'feature_counts':json.dumps(feats,ensure_ascii=False),'tree_path':str(tf)})
  unique={}
  for g,m in members_all:
   hh=m.get('tree_sha256');v=m.get('train_J')
   if not hh or v is None:continue
   if hh not in unique or Decimal(str(v))<Decimal(unique[hh]['train_J']):unique[hh]={'run':cfg,'seed':seed,'generation':g,'member':m.get('member'),'tree_hash':hh,'train_J':str(v),'depth':m.get('depth'),'nodes':m.get('nodes'),'expression':m.get('expression'),'development_J':str(j) if hh==h else 'NOT_EVALUATED','development_status':'EVALUATED_SELECTED' if hh==h else 'NOT_RUN'}
  for rank,row in enumerate(sorted(unique.values(),key=lambda a:Decimal(a['train_J']))[:10],1):row['train_rank']=rank;top10.append(row)
  for p in [od/'training_result.json',od/'acceptance.json',od/'selection_decision.json',od/'g0.json',od/'g9.json',base/'protocol.json',base/'g0_population_manifest.json',base/'temporal_split_manifest.json']:
   if p.exists():evidence.append({'run':key,'source_path':str(p),'sha256':digest(p),'scope':p.name})
  if tf:evidence.append({'run':key,'source_path':str(tf),'sha256':digest(tf),'scope':'selected tree AST'})
  for p in [rollout/'rollout_summary.json',rollout/'runner'/'result.json',rollout/'stage_trace.jsonl']:
   if p.exists():evidence.append({'run':key,'source_path':str(p),'sha256':digest(p),'scope':'selected Development rollout: '+p.name})
  inv.append({'run':cfg,'seed':seed,'source_dir':str(base),'status':'COMPLETED' if (od/'training_result.json').exists() else 'MISSING','G0_G9_generations':sum((od/f'g{g}.json').exists() for g in range(10)),'protocol_present':(base/'protocol.json').exists(),'selected_tree_present':tf is not None,'development_J':j,'independent_audit':gp.get('independent_score_matches_runner')})

sel=list(runs.values());write('RUN_RESULTS.csv',sel);write('GENERATION_METRICS.csv',genrows);write('TREE_BEST_BY_GENERATION.csv',best_tree_rows);write('POPULATION_FEATURE_FREQUENCY.csv',pop_feature_rows);write('SELECTED_TREES.csv',trees);write('TOP10_TREES_PER_RUN.csv',top10);write('RUN_INVENTORY.csv',inv);write('SOURCE_EVIDENCE.csv',evidence)
write('SCORE_AUDIT.csv',[{'run':r['run'],'seed':r['seed'],'distance_km':r['distance_km'],'tardiness_seconds':r['tardiness_seconds'],'reported_J':r['development_J'],'recomputed_J':r['recomputed_J'],'match_decimal':r['score_match'],'feasibility':r['feasibility'],'independent_score_matches_runner':r['independent_score_matches_runner']} for r in sel])
rank=[]
for s in SOURCES:
 for c in CONFIG:
  v=Decimal(str(runs[f'{c}_seed{s}']['development_J']));rank.append({'seed':s,'run':c,'development_J':str(v),'rank':1+sum(Decimal(str(runs[f'{d}_seed{s}']['development_J']))<v for d in CONFIG)})
write('RANKING_BY_SEED.csv',rank)
stats=[]
for c in CONFIG:
 vals=sorted(float(runs[f'{c}_seed{s}']['development_J']) for s in SOURCES); sd=statistics.stdev(vals); n=len(vals)
 quant=lambda p: vals[int((n-1)*p)]*(1-((n-1)*p%1))+vals[min(n-1,int((n-1)*p)+1)]*((n-1)*p%1)
 rr=[x['rank'] for x in rank if x['run']==c];mean=statistics.mean(vals)
 stats.append({'run':c,'n':n,'mean':mean,'median':statistics.median(vals),'sample_std_ddof1':sd,'min':min(vals),'max':max(vals),'range':max(vals)-min(vals),'Q1_linear':quant(.25),'Q3_linear':quant(.75),'IQR_linear':quant(.75)-quant(.25),'quantile_method':'linear at (n-1)p','CV':sd/mean,'mean_rank':statistics.mean(rr),'wins':sum(x==1 for x in rr),'lasts':sum(x==4 for x in rr)})
write('MULTISEED_STATISTICS.csv',stats)
pairs=[]
for a,b in [('A1','A2'),('C1','C2'),('A1','C1'),('A2','C2'),('A1','C2'),('A2','C1')]:
 for s in SOURCES:
  x=Decimal(str(runs[f'{a}_seed{s}']['development_J']));y=Decimal(str(runs[f'{b}_seed{s}']['development_J']));pairs.append({'left':a,'right':b,'seed':s,'left_J':str(x),'right_J':str(y),'right_minus_left_J':str(y-x),'winner':a if x<y else b if y<x else 'TIE'})
write('PAIRWISE_COMPARISON.csv',pairs)
effects=[]
for s in SOURCES:
 a1,a2,c1,c2=[float(runs[f'{c}_seed{s}']['development_J']) for c in ['A1','A2','C1','C2']]
 effects.append({'seed':s,'train55_mean':(a1+c1)/2,'train75_mean':(a2+c2)/2,'depth5_mean':(a1+a2)/2,'depth8_mean':(c1+c2)/2,'train_effect_75_minus_55':((a2+c2)-(a1+c1))/2,'depth_effect_8_minus_5':((c1+c2)-(a1+a2))/2,'interaction_DID':(c2-c1)-(a2-a1)})
write('FACTORIAL_EFFECTS.csv',effects)
improve=[]
for s in SOURCES:
 for c in CONFIG:
  rr=sorted([z for z in genrows if z['run']==c and z['seed']==s],key=lambda z:z['generation']);steps=[]
  for previous,current in zip(rr,rr[1:]):steps.append((float(previous['best_so_far_J'])-float(current['best_so_far_J']),current['generation']))
  magnitude,generation=max(steps,key=lambda z:z[0]) if steps else (0,None)
  improve.append({'run':c,'seed':s,'generation_of_largest_best_so_far_improvement':generation,'improvement_J':magnitude,'status':'VERIFIED_FROM_GENERATION_RECORDS'})
write('LARGEST_IMPROVEMENT.csv',improve)
diag=[]
for s in SOURCES:
 for c in CONFIG:
  rr=sorted([z for z in genrows if z['run']==c and z['seed']==s],key=lambda z:z['generation']);stalls=[];current=0
  for a,b in zip(rr,rr[1:]):
   if float(b['best_so_far_J'])>=float(a['best_so_far_J']):current+=1
   else:stalls.append(current);current=0
  stalls.append(current);first=min((z['generation'] for z in rr if z['best_J']==z['best_so_far_J']),default=None)
  g0,g9=rr[0],rr[-1]
  diag.append({'run':c,'seed':s,'first_best_so_far_generation':first,'max_consecutive_generations_without_improvement':max(stalls),'final_stagnation_transitions':current,'unique_genotypes_G0':g0['unique_genotypes'],'unique_genotypes_G9':g9['unique_genotypes'],'genotype_diversity_change':g9['unique_genotypes']-g0['unique_genotypes'],'distinct_fitness_vs_genotype_gap_G9':g9['unique_genotypes']-(g9['distinct_fitness_count'] or 0),'mean_depth_G0':g0['mean_depth'],'mean_depth_G9':g9['mean_depth'],'mean_nodes_G0':g0['mean_nodes'],'mean_nodes_G9':g9['mean_nodes'],'interpretation':'descriptive indicators only; no universal premature-convergence/bloat threshold applied'})
write('CONVERGENCE_DIAGNOSTICS.csv',diag)
oprows=[]
for s,cs in SOURCES.items():
 for c,b in cs.items():
  for g in range(1,10):
   p=b/'official_training'/f'breeding_g{g-1}_to_g{g}.json'
   if not p.exists():oprows.append({'run':c,'seed':s,'generation':g,'crossover_requests':'MISSING','mutation_requests':'MISSING','variation_events':'MISSING','hash_changes':'MISSING','variation_rejections':'UNKNOWN'});continue
   ev=read(p).get('lineage_events',[])
   oprows.append({'run':c,'seed':s,'generation':g,'crossover_requests':sum(e.get('operator')=='VARIATION' and bool(e.get('crossover')) for e in ev),'mutation_requests':sum(e.get('operator')=='VARIATION' and bool(e.get('mutation')) for e in ev),'variation_events':sum(e.get('operator')=='VARIATION' for e in ev),'hash_changes':sum(e.get('child_tree_sha256') not in e.get('parent_hashes',[]) for e in ev),'variation_rejections':'UNKNOWN_NOT_EXPLICIT_IN_LINEAGE_LEDGER','elitism_events':sum(e.get('operator')=='ELITE' for e in ev)})
write('OPERATOR_METRICS.csv',oprows)
protocols={}
for s in SOURCES:
 for c,b in SOURCES[s].items():protocols[f'{c}_seed{s}']=flat(read(b/'protocol.json')) if (b/'protocol.json').exists() else {}
protocol_keys=sorted(set().union(*(p.keys() for p in protocols.values())))
write('PROTOCOL_COMPARISON.csv',[{'parameter':k,**{r:d.get(k,'MISSING') for r,d in protocols.items()},'status':'SAME' if len({str(d.get(k,'MISSING')) for d in protocols.values()})==1 else 'DIFF_OR_MISSING'} for k in protocol_keys])
write('TRAIN_DEVELOPMENT_CORRELATION.csv',[{'run':c,'seed':s,'n_scored_unique_trees':1,'spearman':'NOT_ESTIMABLE','kendall':'NOT_ESTIMABLE','status':'MISSING_TOP10_DEVELOPMENT'} for s in SOURCES for c in CONFIG])
evaluated_hashes={r['tree_hash'] for r in top10 if r['development_status']=='EVALUATED_SELECTED'}; plan={}
for r in top10:
 if r['tree_hash'] in evaluated_hashes:continue
 if r['tree_hash'] not in plan:plan[r['tree_hash']]={**r,'source_runs':[]}
 plan[r['tree_hash']]['source_runs'].append(f"{r['run']}_seed{r['seed']}")
write('ADDITIONAL_EVALUATION_PLAN.csv',[{'tree_hash':h,'source_runs':';'.join(z['source_runs']),'representative_run':z['run'],'seed':z['seed'],'train_rank':z['train_rank'],'train_J':z['train_J'],'development_status':'NOT_RUN','plan':'diagnostic Development evaluation; globally deduplicated by tree_hash; NOT_RUN'} for h,z in plan.items()])
protos={}
for s in SOURCES:
 for c,b in SOURCES[s].items():protos[f'{c}_seed{s}']=flat(read(b/'protocol.json')) if (b/'protocol.json').exists() else {}
keys=sorted(set().union(*(p.keys() for p in protos.values())))
write('PROTOCOL_COMPARISON.csv',[{'parameter':k,**{r:d.get(k,'MISSING') for r,d in protos.items()},'status':'SAME' if len({str(d.get(k,'MISSING')) for d in protos.values()})==1 else 'DIFF_OR_MISSING'} for k in keys])
write('SELECTED_TREE_FEATURE_COUNTS.csv',[{'run':r['run'],'seed':r['seed'],'feature':f,'occurrences':json.loads(r['feature_counts']).get(f,0),'meaning':'syntax count only'} for r in trees for f in FEATURES])
tie=[]; byj={}
for r in sel:byj.setdefault(f"{float(r['development_J']):.2f}",[]).append(r)
for rounded,rs in byj.items():
 if len(rs)>1:
  exact=len({Decimal(str(r['development_J'])) for r in rs})==1
  for r in rs:tie.append({'J_exact':r['development_J'],'J_rounded_2dp':rounded,'run':r['run'],'seed':r['seed'],'tree_hash':r['selected_hash'],'expression':r['expression'],'distance_km':r['distance_km'],'tardiness_seconds':r['tardiness_seconds'],'decision_trace_hash':r['development_decision_trace_sha256'],'route_hash':r['route_hash'],'execution_log_hash':r['execution_log_sha256'],'classification':'same exact scalar J; behavioral equivalence UNKNOWN' if exact else 'rounded-only tie; exact J differs'})
write('FITNESS_TIE_ANALYSIS.csv',tie)
late_rows=[];vehicle_rows=[]
for s,cs in SOURCES.items():
 for c,b in cs.items():
  h=runs[f'{c}_seed{s}']['selected_hash'];p=b/'rollouts'/'test'/str(h)/'runner'/'result.json'
  if not p.exists():continue
  rawscore=read(p).get('score',{})
  for oid,delay in rawscore.get('tardiness_by_original_order_seconds',{}).items():late_rows.append({'run':c,'seed':s,'order_id':oid,'tardiness_seconds':delay,'late':float(delay)>0})
  for vid,dist in rawscore.get('distance_by_vehicle_km',{}).items():vehicle_rows.append({'run':c,'seed':s,'vehicle_id':vid,'distance_km':dist,'route_stops':'UNKNOWN_NOT_RETAINED'})
write('ORDER_TARDINESS.csv',late_rows);write('VEHICLE_DISTANCE.csv',vehicle_rows)
indexed={r.get('source_path'):r for r in evidence if r.get('source_path')}
for p in sorted(READ_FILES):
 indexed.setdefault(str(p),{'run':'ALL_SOURCE_INPUTS','source_path':str(p),'sha256':digest(p),'scope':'analyzer input artifact; member, AST, protocol, or rollout record'})
write('SOURCE_EVIDENCE.csv',list(indexed.values()))
audit=OUT/'audit'/'EXECUTION_AUDIT.md'
audit.write_text(f'''# Execution audit\n\n- Unique source artifact paths opened or hashed by `analyze_tn01.py`: **{len(READ_FILES)}**.\n- Population snapshots summarized: **{len(genrows)}** (12 runs × G0–G9).\n- Selected training-result records: **{len(sel)}**.\n- Unique tree JSONs archived for selected runs: **{len(trees)}**.\n- Development rollout summary/result/trace records: up to **{3*len(sel)}**, where present.\n- Score formula matches: **{sum(r['score_match'] is True for r in sel)}/{len(sel)}**.\n- No training or additional rollout was run by this analysis.\n\nThe source paths and SHA-256 values are listed in `data/SOURCE_EVIDENCE.csv`; file sizes and generated artifact hashes are listed in `ARTIFACT_MANIFEST.csv`.\n''',encoding='utf-8')
print(f'Extracted {len(sel)} runs, {len(genrows)} generations, {len(trees)} trees, {len(top10)} top trees; score matches {sum(r["score_match"] is True for r in sel)}/{len(sel)}')
