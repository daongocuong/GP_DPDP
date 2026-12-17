from pathlib import Path
import csv,hashlib
OUT=Path(r'D:\LA\dvrpsim\research_analysis\TN01_MULTISEED_42_44')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
dest=OUT/'data'/'SOURCE_EVIDENCE.csv'
with dest.open(encoding='utf-8-sig',newline='') as f:rows=[r for r in csv.DictReader(f) if r.get('run')!='ALL']
charts=sorted((OUT/'figures').glob('*.png'))
mapsets={
 '01_':'Development J by configuration and seed','02_':'Development J grouped bars','03_':'Development J distribution, mean and range','04_':'Development J boxplot n=3','05_':'rank heatmap','06_':'rank bump chart','07_':'mean and sample standard deviation','08_':'paired differences','09_':'Train size descriptive main effect','10_':'interaction plot','11_':'best Train J by generation','12_':'median Train J by generation','13_':'mean Train J by generation','14_':'genotype diversity','15_':'mean depth','16_':'mean node count','17_':'population Feature prevalence','18_':'selected tree size','19_':'selected A1 ASTs','20_':'Development J distance/tardiness decomposition','23_':'Train–Development comparison','24_':'runtime and rollout count'}
sourcefiles={'RUN_RESULTS.csv','GENERATION_METRICS.csv','SELECTED_TREES.csv','SELECTED_TREE_FEATURE_COUNTS.csv','PAIRWISE_COMPARISON.csv','FACTORIAL_EFFECTS.csv','RANKING_BY_SEED.csv'}
for chart in charts:
 label=next((v for k,v in mapsets.items() if chart.stem.startswith(k)),chart.stem)
 data='GENERATION_METRICS.csv' if chart.stem[:2] in ('11','12','13','14','15','16') else 'POPULATION_FEATURE_FREQUENCY.csv' if chart.stem.startswith('17') else 'SELECTED_TREES.csv' if chart.stem.startswith('19') else 'PAIRWISE_COMPARISON.csv' if chart.stem.startswith('08') else 'FACTORIAL_EFFECTS.csv' if chart.stem.startswith(('09','10')) else 'RUN_RESULTS.csv'
 rows.append({'run':'ALL','artifact':f'data/{data}','sha256':sha(OUT/'data'/data),'scope':f'figure {chart.stem}: {label}'})
with dest.open('w',newline='',encoding='utf-8-sig') as f:
 keys=list(dict.fromkeys(k for r in rows for k in r));w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='ARTIFACT_MANIFEST.csv')
with (OUT/'ARTIFACT_MANIFEST.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=['path','bytes','sha256']);w.writeheader()
 for p in files:w.writerow({'path':str(p.relative_to(OUT)),'bytes':p.stat().st_size,'sha256':sha(p)})
print(f'Manifested {len(files)} files; {sum(p.stat().st_size for p in files)} bytes')
