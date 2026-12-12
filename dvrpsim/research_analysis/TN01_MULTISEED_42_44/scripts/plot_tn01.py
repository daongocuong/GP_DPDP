from pathlib import Path
import csv,json,sys
ROOT=Path(r'D:\LA'); OUT=ROOT/'dvrpsim/research_analysis/TN01_MULTISEED_42_44'
sys.path.insert(0,str(ROOT/'dvrpsim/gp_runs/tn01_multiseed_instance9/.plot_dependencies'))
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
def rows(n):
 with (OUT/'data'/n).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
R=rows('RUN_RESULTS.csv');G=rows('GENERATION_METRICS.csv');T=rows('SELECTED_TREES.csv');F=rows('SELECTED_TREE_FEATURE_COUNTS.csv');P=rows('POPULATION_FEATURE_FREQUENCY.csv')
cfg=['A1','A2','C1','C2']; seeds=[42,43,44]; colors={'A1':'#2878B5','A2':'#E07B39','C1':'#4B9B69','C2':'#9B63A8'}
def val(r,k):return float(r[k])
def save(name):
 for e in ('png','svg','pdf'):plt.savefig(OUT/'figures'/f'{name}.{e}',bbox_inches='tight')
 plt.close()
def new(size=(8,4.5)):return plt.subplots(figsize=size)
# 1 line plot by seed; 2 grouped bars
fig,ax=new()
for c in cfg:ax.plot(seeds,[val(next(r for r in R if r['run']==c and int(r['seed'])==s),'development_J') for s in seeds],marker='o',color=colors[c],label=c)
ax.set_xticks(seeds);ax.set_xlabel('GP seed');ax.set_ylabel('Development J');ax.set_title('Development J theo seed');ax.legend(ncol=4);save('01_development_by_seed')
fig,ax=new();x=np.arange(4);w=.23
for i,s in enumerate(seeds):ax.bar(x+(i-1)*w,[val(next(r for r in R if r['run']==c and int(r['seed'])==s),'development_J') for c in cfg],w,label=f'Seed {s}')
ax.set_xticks(x,cfg);ax.set_ylabel('Development J');ax.set_title('Development J grouped bar chart');ax.legend();save('02_development_grouped_bar')
# 3 strip + mean range, 4 boxplot + points
fig,ax=new()
for i,c in enumerate(cfg):
 v=[val(next(r for r in R if r['run']==c and int(r['seed'])==s),'development_J') for s in seeds];ax.scatter([i]*3,v,color=colors[c]);m=np.mean(v);ax.errorbar(i,m,yerr=[[m-min(v)],[max(v)-m]],fmt='D',color='black',capsize=4)
ax.set_xticks(range(4),cfg);ax.set_ylabel('Development J');ax.set_title('Quan sát từng seed, mean và min–max');save('03_strip_mean_range')
fig,ax=new();dat=[[val(next(r for r in R if r['run']==c and int(r['seed'])==s),'development_J') for s in seeds] for c in cfg];ax.boxplot(dat,tick_labels=cfg,showmeans=True)
for i,v in enumerate(dat,1):ax.scatter([i]*len(v),v,zorder=3)
ax.set_ylabel('Development J');ax.set_title('Boxplot và điểm thật (n=3 mỗi cấu hình)');save('04_boxplot_n3')
# 5 heatmap and 6 bump chart
rank={c:[1+sum(val(q,'development_J')<val(next(r for r in R if r['run']==c and int(r['seed'])==s),'development_J') for q in R if int(q['seed'])==s) for s in seeds] for c in cfg}
fig,ax=new((6,4));m=ax.imshow(np.array([rank[c] for c in cfg]),vmin=1,vmax=4,cmap='YlGnBu_r')
for i in range(4):
 for j in range(3):ax.text(j,i,str(rank[cfg[i]][j]),ha='center',va='center')
ax.set_xticks(range(3),seeds);ax.set_yticks(range(4),cfg);ax.set_title('Thứ hạng theo seed (1 tốt nhất)');save('05_rank_heatmap')
fig,ax=new((7,4))
for c in cfg:ax.plot(seeds,rank[c],marker='o',color=colors[c],label=c)
ax.invert_yaxis();ax.set_xticks(seeds);ax.set_ylabel('Rank');ax.legend(ncol=4);ax.set_title('Thay đổi thứ hạng qua seed');save('06_rank_bump')
# 7 mean and sample SD
fig,ax=new((7,4));means=[np.mean(d) for d in dat];sd=[np.std(d,ddof=1) for d in dat];ax.bar(cfg,means,color=[colors[c] for c in cfg]);ax.errorbar(range(4),means,yerr=sd,fmt='none',ecolor='black',capsize=4);ax.set_ylabel('Development J');ax.set_title('Mean ± sample SD (mô tả, n=3)');save('07_mean_std')
# 8 paired differences
fig,ax=new((7,4));pairs=[('A1','A2'),('C1','C2'),('A1','C1'),('A2','C2')]
for i,(a,b) in enumerate(pairs):ax.scatter([i]*3,[val(next(r for r in R if r['run']==b and int(r['seed'])==s),'development_J')-val(next(r for r in R if r['run']==a and int(r['seed'])==s),'development_J') for s in seeds])
ax.axhline(0,color='black',lw=.8);ax.set_xticks(range(4),['A2−A1','C2−C1','C1−A1','C2−A2']);ax.set_ylabel('J difference');ax.set_title('Chênh lệch ghép cặp theo seed');save('08_pairwise_difference')
# 9 main effect and 10 interaction
tr55=np.mean([val(r,'development_J') for r in R if r['run'] in ('A1','C1')]);tr75=np.mean([val(r,'development_J') for r in R if r['run'] in ('A2','C2')])
fig,ax=new((6,4));ax.bar(['Train55','Train75'],[tr55,tr75]);ax.set_ylabel('Mean Development J');ax.set_title('Main effect Train size (mô tả)');save('09_main_effect')
fig,ax=new((6,4))
for cgroup,label in [(('A1','A2'),'Depth 5'),(('C1','C2'),'Depth 8')]:ax.plot(['Train55','Train75'],[np.mean([val(r,'development_J') for r in R if r['run']==cgroup[0]]),np.mean([val(r,'development_J') for r in R if r['run']==cgroup[1]])],marker='o',label=label)
ax.set_ylabel('Mean Development J');ax.legend();ax.set_title('Train size × structural limit (mô tả)');save('10_interaction')
# 11-13 evolution trajectories
for field,label,nm in [('best_J','Best Train J','11_best_train'),('median_J','Median Train J','12_median_train'),('mean_J','Mean Train J','13_mean_train')]:
 fig,ax=new()
 for c in cfg:
  for s in seeds:
   rr=sorted([r for r in G if r['run']==c and int(r['seed'])==s],key=lambda r:int(r['generation']));ax.plot([int(r['generation']) for r in rr],[val(r,field) for r in rr],color=colors[c],alpha=.3)
  means=[np.mean([val(r,field) for r in G if r['run']==c and int(r['generation'])==g]) for g in range(10)];ax.plot(range(10),means,color=colors[c],lw=2,label=c)
 ax.set_yscale('log');ax.set_xlabel('Generation');ax.set_ylabel(label+' (log)');ax.legend(ncol=4);ax.set_title(label+' across G0–G9');save(nm)
# 14-16 genotype and size
for field,label,nm in [('unique_genotypes','Unique genotype count','14_genotype_diversity'),('mean_depth','Mean depth','15_mean_depth'),('mean_nodes','Mean node count','16_mean_nodes')]:
 fig,ax=new()
 for c in cfg:ax.plot(range(10),[np.mean([float(r[field]) for r in G if r['run']==c and int(r['generation'])==g]) for g in range(10)],marker='o',label=c,color=colors[c])
 ax.set_xlabel('Generation');ax.set_ylabel(label);ax.legend(ncol=4);ax.set_title(label+' across G0–G9');save(nm)
# 17 feature counts, 18 tree size, 20 score decomposition
fig,ax=new((9,4.5));features=['delta_distance_km','delta_tardiness_seconds','delta_waiting_seconds','new_order_slack_seconds','min_residual_capacity']
for c in cfg:ax.plot(range(5),[np.mean([float(r['individual_prevalence']) for r in P if r['run']==c and r['feature']==f]) for f in features],marker='o',label=c,color=colors[c])
ax.set_xticks(range(5),['D distance','T tardiness','W waiting','S slack','C capacity'],rotation=12);ax.set_ylabel('Fraction of population trees containing Feature');ax.legend(ncol=4);ax.set_title('Feature prevalence across G0–G9 (not importance)');save('17_feature_frequency')
fig,ax=new()
for r in R:ax.scatter(int(r['nodes']),int(r['depth']),color=colors[r['run']]);ax.annotate(f"{r['run']}-{r['seed']}",(int(r['nodes']),int(r['depth'])),fontsize=7)
ax.set_xlabel('Nodes');ax.set_ylabel('Depth');ax.set_title('Selected tree size across 12 runs');save('18_selected_tree_size')
fig,ax=new((10,4.5));xx=np.arange(12);ds=[float(r['distance_km'])/5 for r in R];ts=[10000*float(r['tardiness_seconds'])/3600 for r in R];ax.bar(xx,ds,label='distance / 5');ax.bar(xx,ts,bottom=ds,label='10000 × tardiness / 3600');ax.set_xticks(xx,[f"{r['run']}\n{r['seed']}" for r in R],fontsize=7);ax.set_ylabel('Contribution to J');ax.legend();ax.set_title('Development J decomposition');save('20_J_decomposition')
# 19 true A1 selected ASTs
def place(node,l,r,y,edges,nodes):
 i=len(nodes);nodes.append((i,node,(l+r)/2,y));ch=node.get('args',[]) if isinstance(node,dict) else []
 for k,c in enumerate(ch):
  a=l+(r-l)*k/len(ch);b=l+(r-l)*(k+1)/len(ch);j=len(nodes);place(c,a,b,y-1,edges,nodes);edges.append((i,j))
 return nodes
fig,axs=plt.subplots(1,3,figsize=(14,5))
for ax,s in zip(axs,seeds):
 tr=next(t for t in T if t['run']=='A1' and int(t['seed'])==s);root=json.loads(tr['AST_JSON']);ns=[];es=[];place(root,0,1,0,es,ns)
 for i,j in es:ax.plot([ns[i][2],ns[j][2]],[ns[i][3],ns[j][3]],color='#777')
 for i,n,x,y in ns:ax.text(x,y,str(n.get('op',n.get('feature',n.get('const','?')))),ha='center',va='center',fontsize=6,bbox={'boxstyle':'round,pad=.18','fc':'white','ec':'#2878B5'})
 ax.axis('off');ax.set_title(f'A1 seed{s} {tr["tree_hash"][:8]}')
fig.suptitle('AST thật của cây được chọn');save('19_A1_AST_comparison')
# 23 train/development separated by config; 24 runtime/request count
fig,ax=new()
for r in R:ax.scatter(float(r['best_train_G9']),float(r['development_J']),color=colors[r['run']]);ax.annotate(f"{r['run']}-{r['seed']}",(float(r['best_train_G9']),float(r['development_J'])),fontsize=7)
ax.set_xscale('log');ax.set_yscale('log');ax.set_xlabel('Best Train J G9 (split-specific)');ax.set_ylabel('Development J');ax.set_title('Train–Development score; Train sizes not pooled');save('23_train_development')
fig,ax=new()
for r in R:
 if r.get('training_wall_seconds'):
  ax.scatter(float(r['training_wall_seconds']),int(r['unique_train_rollouts']),color=colors[r['run']]);ax.annotate(f"{r['run']}-{r['seed']}",(float(r['training_wall_seconds']),int(r['unique_train_rollouts'])),fontsize=7)
ax.set_xlabel('Training wall time (s; accepted receipts)');ax.set_ylabel('Unique Train rollouts');ax.set_title('Runtime vs unique rollouts (seed42 wall time missing)');save('24_runtime_requests')
print('Generated',len(list((OUT/'figures').glob('*.png'))),'PNG charts plus SVG/PDF vectors')
