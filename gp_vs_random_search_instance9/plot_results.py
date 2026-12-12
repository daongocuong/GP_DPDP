"""Plot measured search events only; no simulator or synthetic fitness."""
import csv
from decimal import Decimal
from pathlib import Path
B=Path(__file__).resolve().parent
def main():
    rows=list(csv.DictReader((B/'EVALUATION_EVENTS.csv').open(encoding='utf-8')))
    if not rows:raise SystemExit('No measured events. No fitness/runtime curves can be drawn.')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    for axis,filename in [('request','best_by_requests.png'),('elapsed_wall_seconds','best_by_runtime.png')]:
        fig,ax=plt.subplots(figsize=(8,5))
        for method in sorted({r['method'] for r in rows}):
            subset=sorted([r for r in rows if r['method']==method],key=lambda r:int(r['request']))
            if axis=='elapsed_wall_seconds' and any(not r[axis] for r in subset):continue
            best=None;xs=[];ys=[]
            for r in subset:
                if r['status']=='VALID' and r['train_J']:
                    value=Decimal(r['train_J']);best=value if best is None else min(best,value)
                if best is not None:xs.append(float(r[axis]));ys.append(float(best))
            if xs:ax.step(xs,ys,where='post',label=method)
        ax.set_xlabel(axis);ax.set_ylabel('Best-so-far Train J');ax.legend();fig.tight_layout();fig.savefig(B/filename,dpi=150);plt.close(fig)
if __name__=='__main__':main()
