from pathlib import Path
import csv, re, shutil
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parents[3]
out=Path(__file__).resolve().parent
old=root/'reports/algorithm_report/20261203'
e=root/'dvrpsim/evolution_analysis_20261201'
keep={'A1','A2','C1','C2'}
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(name,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
runs=read(e/'RUN_INVENTORY.csv')
metrics=read(e/'E2_2/GENERATION_METRICS.csv')
ops=read(e/'E2_3/OPERATOR_EFFECTIVENESS.csv')
trans=read(e/'E2_3/REPLAY_TRANSITIONS.csv')
assert {r['run'] for r in runs}==keep
assert all(r['run'] in keep for rows in (metrics,ops,trans) for r in rows)
write('GENERATION_METRICS_CURRENT.csv',metrics)
write('OPERATOR_CURRENT.csv',ops)
write('EXPERIMENT_INVENTORY.csv',[dict(experiment=r['run'],objective='Train size và giới hạn cấu trúc',status=r['status'],artifact=r['path'],origin=r['origin'],train=r['train_orders'],depth=r['maximum_depth'],nodes=r['maximum_nodes'],research_use='KEEP',evidence=r['evidence']) for r in runs]+[
 dict(experiment=x,objective='Ablation lịch sử',status='OUT_OF_SCOPE',artifact='REMOVED_OR_NOT_IN_CURRENT_RUN_INVENTORY',origin='HISTORICAL',train='UNKNOWN',depth='8',nodes='63',research_use='EXCLUDE',evidence='historical reports') for x in ('B1','B2')])
assets=out/'assets'
assets.mkdir(exist_ok=True)
shutil.copytree(old/'assets/tex',assets/'tex',dirs_exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
for key,title in [('best_J','Best Train J'),('unique_genotype_count','Số genotype khác nhau'),('mean_nodes','Số nút trung bình'),('mean_depth','Độ sâu trung bình')]:
 fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
 for ax,split in zip(axes,['55','75']):
  for run in ('A1','C1') if split=='55' else ('A2','C2'):
   rows=[r for r in metrics if r['run']==run]
   ax.plot([int(r['generation']) for r in rows],[float(r[key]) for r in rows],marker='o',label=run)
  ax.set_title('Train'+split);ax.set_xlabel('Generation');ax.set_ylabel(title);ax.grid(alpha=.2);ax.legend()
 fig.savefig(assets/'tex'/f'current_{key}.pdf');fig.savefig(assets/f'current_{key}.png',dpi=160);plt.close(fig)

selection=read(old/'FIGURE_SELECTION.csv')
bad={'E2_2-P07_TREE_NODES_EVOLUTION','E2_4-NODE_CAP_AST','E2_2-P15_SELECTED_TREES','E2_2-P09_TERMINAL_FREQUENCY'}
selection=[r for r in selection if r['figure_id'] not in bad]
for r in selection:
 r['embedded_path']='../20261203/'+r['embedded_path']
write('FIGURE_SELECTION.csv',selection)
mapping=read(old/'TASK_FIGURE_MAPPING.csv')
for r in mapping:
    r['existing_figures']=' | '.join(s['figure_id'] for s in selection if s['section']==r['task'])
    r['source']=' | '.join(s['source_path'] for s in selection if s['section']==r['task'])
    r['more_figures']='Biểu đồ bốn run đã dựng lại' if r['task'] in ('7','8') else r['more_figures']
write('TASK_FIGURE_MAPPING.csv',mapping)
figs=read(old/'FIGURE_INVENTORY.csv')
for r in figs:
 text=' '.join(str(r.get(k,'')) for k in ('run_id','content','source_data','figure_id'))
 if re.search(r'(?<![A-Za-z0-9])B[12](?![A-Za-z0-9])|P15_SELECTED_TREES|P09_TERMINAL_FREQUENCY|P07_TREE_NODES_EVOLUTION|NODE_CAP_AST',text,re.I):
  r['disposition']='OUT_OF_SCOPE'
 elif r.get('run_id') in ('UNKNOWN','A1|A2|B1|B2|C1|C2') and 'B1|B2' in r.get('run_id',''):
  r['disposition']='OUT_OF_SCOPE'
write('FIGURE_INVENTORY.csv',figs)
trees=read(old/'GP_TREE_INVENTORY.csv')
for r in trees:
 r['scope']='OUT_OF_SCOPE' if re.search(r'(?<![A-Za-z0-9])B[12](?![A-Za-z0-9])',r['run_id']+' '+r['path']) else 'CURRENT_OR_UNKNOWN'
write('GP_TREE_INVENTORY.csv',trees)
evidence=read(old/'SOURCE_EVIDENCE.csv')
for r in evidence:
 r['scope_status']='HISTORICAL_REVIEW_REQUIRED' if re.search(r'B1|B2|A1–C2|A1--C2',str(r)) else 'CURRENT_OR_UNKNOWN'
write('SOURCE_EVIDENCE.csv',evidence)
tex=(old/'REPORT_20261203.tex').read_text(encoding='utf-8')
tex=tex.replace('Chiến dịch A1--C2','A1, A2, C1, C2').replace('Giao thức A1--C2','A1, A2, C1, C2')
tex=tex.replace('A1--C2 cùng khởi tạo, khác split và giới hạn cây','Bốn cấu hình còn sử dụng')
tex=tex.replace('A1, B1, C1','A1, C1').replace('A2, B2, C2','A2, C2').replace('Cả sáu run','Bốn cấu hình')
tex=tex.replace('B2 đi 369,9 km và trễ 5.068 s, nên J = 14.151,76.','A1 là kết quả Test25 đã quan sát.')
tex=tex.replace('    B1 G9/M94 & Lượt 1 có 67 nút vượt trần 63. Lượt 2 có 61 nút, được nhận.\\\\\n','')
frames=re.compile(r'\\begin\{frame\}(\[[^\]]*\])?\{([^}]*)\}.*?\\end\{frame\}',re.S)
replace={
'Ablation scope: 2x2':'',
'4.060 lượt ghép đổi hash trong 4.301 lần gọi':r'''\begin{frame}{Thống kê operator của bốn cấu hình}
\begin{itemize}
\item 36 transitions, 3.600 vị trí con, trong đó 36 elite.
\item Crossover 2.866 lần, 2.702 đổi hash, 164 giữ hash.
\item 3.148 lượt thử crossover, 282 lượt bị loại do depth, không fallback.
\item Mutation 1.090 lần, 1.055 đổi hash, 35 giữ hash.
\end{itemize}
\src{E2.3 / OPERATOR\_CURRENT.csv · A1, A2, C1 và C2 · C2 là historical reuse.}
\end{frame}''',
'Khi nào trần 63 nút có tác dụng?':r'''\begin{frame}{Giới hạn cây trong phạm vi còn lại}
\[
n(\tau)\leq \sum_{j=0}^{d_{\max}}2^j=2^{d_{\max}+1}-1.
\]
\begin{itemize}
\item A1/A2 có depth 5 và cap 63. Depth 5 đã giới hạn tối đa 63 nút.
\item C1/C2 có depth 8 và không đặt cap nút riêng, tối đa 511 nút theo cấu trúc nhị phân.
\item Hai nhóm thay đổi đồng thời depth và cap nút. Dữ liệu còn lại chưa cô lập ảnh hưởng riêng của từng yếu tố.
\end{itemize}
\src{RUN\_INVENTORY.csv · Gốc độ sâu 0}
\end{frame}''',
'B1 và C1 tăng số nút trung bình sau G0':r'''\begin{frame}{Số nút thay đổi khác nhau giữa các run}
\visual{current_mean_nodes}{.54\paperheight}{A1/C1 dùng Train55, A2/C2 dùng Train75. Đọc xu hướng theo từng split và giữ nguyên run ID.}
\src{GENERATION\_METRICS\_CURRENT.csv · Bốn run · C2 là historical reuse}
\end{frame}''',
'Trần 63 nút làm hai run chọn nhánh khác nhau':'',
'Cây sâu hơn vẫn có thể có ít nút hơn':'',
'Giới hạn tree và fitness phải đọc theo từng split':'',
'Sự xuất hiện của terminal mô tả cấu trúc cây':'',
}
def sub(m):
 title=m.group(2)
 if title in replace:return replace[title]
 frame=m.group(0)
 if 'B1' in frame or 'B2' in frame:
  print('REMOVED FRAME',title)
  return ''
 return frame
tex=frames.sub(sub,tex)
tex=tex.replace('assets/tex/','assets/tex/').replace('A1--C2','A1, A2, C1, C2')
extra=r'''\begin{frame}{Diễn biến fitness và đa dạng trong bốn run}
\begin{columns}
\column{.5\textwidth}\art{current_best_J}{.52\paperheight}
\column{.5\textwidth}\art{current_unique_genotype_count}{.52\paperheight}
\end{columns}
\src{GENERATION\_METRICS\_CURRENT.csv · Mỗi panel một split · C2 historical reuse.}
\end{frame}
\begin{frame}{Kích thước cây của bốn run còn lại}
\visual{current_mean_nodes}{.54\paperheight}{A1/C1 dùng Train55, A2/C2 dùng Train75.}
\src{GENERATION\_METRICS\_CURRENT.csv · C2 historical reuse.}
\end{frame}
'''
tex=tex.replace(r'\section{10 · Kết luận và nghiên cứu tiếp}',extra+'\n'+r'\section{10 · Kết luận và nghiên cứu tiếp}')
(out/'REPORT_20261203.tex').write_text(tex,encoding='utf-8')
print('current rows',len(metrics),len(trans),len(figs),len(trees))
