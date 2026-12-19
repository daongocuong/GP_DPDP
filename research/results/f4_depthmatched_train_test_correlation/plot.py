"""Create publication-ready SVG plots from the saved F4 correlation tables."""
import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def rows(name):
    with (ROOT / name).open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def esc(text):
    return str(text).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def svg_start(width,height,title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{width/2}" y="32" text-anchor="middle" font-family="Arial,sans-serif" font-size="20" font-weight="bold">{esc(title)}</text>']

def text(x,y,value,size=12,anchor="middle",color="#222",weight="normal"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Arial,sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}">{esc(value)}</text>'

def axis(parts,x,y,w,h,xlabel,ylabel):
    parts.extend([
        f'<line x1="{x}" y1="{y+h}" x2="{x+w}" y2="{y+h}" stroke="#333"/>',
        f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+h}" stroke="#333"/>',
        text(x+w/2,y+h+43,xlabel,13),
        f'<text x="{x-50}" y="{y+h/2}" transform="rotate(-90 {x-50} {y+h/2})" text-anchor="middle" font-family="Arial,sans-serif" font-size="13" fill="#222">{esc(ylabel)}</text>'])

def scatter(parts, data, xfield, yfield, x, y, w, h, log=False, color="#2563eb"):
    xv=[float(r[xfield]) for r in data]
    yv=[float(r[yfield]) for r in data]
    tx=(lambda v: math.log1p(max(v,0))) if log else (lambda v:v)
    xx=[tx(v) for v in xv]; yy=[tx(v) for v in yv]
    xmin,xmax=min(xx),max(xx); ymin,ymax=min(yy),max(yy)
    padx=(xmax-xmin)*.04 or 1; pady=(ymax-ymin)*.04 or 1
    xmin-=padx; xmax+=padx; ymin-=pady; ymax+=pady
    for k in range(5):
        f=k/4
        gx=x+w*f; gy=y+h*(1-f)
        parts.append(f'<line x1="{gx}" y1="{y}" x2="{gx}" y2="{y+h}" stroke="#e5e7eb"/>')
        parts.append(f'<line x1="{x}" y1="{gy}" x2="{x+w}" y2="{gy}" stroke="#e5e7eb"/>')
        parts.append(text(gx,y+h+17,f"{math.expm1(xmin+(xmax-xmin)*f):.0f}" if log else f"{xmin+(xmax-xmin)*f:.2g}",10))
        parts.append(text(x-8,gy+4,f"{math.expm1(ymin+(ymax-ymin)*(1-f)):.0f}" if log else f"{ymin+(ymax-ymin)*(1-f):.2g}",10,"end"))
    for r,a,b in zip(data,xx,yy):
        cx=x+w*(a-xmin)/(xmax-xmin); cy=y+h-h*(b-ymin)/(ymax-ymin)
        c="#2563eb" if float(r["mutation"])==.05 else "#ea580c"
        parts.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="3.2" fill="{c}" fill-opacity=".65"/>')

# Paired Train J and Test J.
data=rows("run_metrics.csv")
p=svg_start(1050,660,"F4 Depth-matched Train75 versus Test25 J")
axis(p,110,75,850,480,"Train75 J (log1p scale)","Test25 J (log1p scale)")
scatter(p,data,"train_J","test_J",110,75,850,480,True)
p.append('<circle cx="350" cy="602" r="5" fill="#2563eb"/>'+text(366,606,"Mutation 5%",12,"start"))
p.append('<circle cx="500" cy="602" r="5" fill="#ea580c"/>'+text(516,606,"Mutation 10%",12,"start"))
p.append(text(950,53,"n = 160",12,"end","#444"))
p.append("</svg>")
(ROOT/"train_test_scatter.svg").write_text(chr(10).join(p),encoding="utf-8")

# Pearson and Spearman correlations by instance and mutation, based on five paired seeds.
cells=rows("instance_mutation_summary.csv")
p=svg_start(1150,760,"Train/Test J rank association within each instance and mutation")
left,top,cellw,cellh=105,100,48,32
p.append(text(43,top+cellh*8,"5% Mutation",14))
p.append(text(43,top+cellh*8+28,"10% Mutation",14))
p.append(text(400,top-30,"Spearman rho, n=5 seeds per cell",15))
for row in cells:
    i=int(row["instance"]); m=float(row["mutation"]); rho=float(row["spearman"])
    col=i-1; r=0 if m==.05 else 1
    hue=210 if rho<0 else 12
    intensity=abs(rho)
    # blend neutral light gray with blue for positive, red for negative
    if rho>=0:
        rgb=(round(239-160*intensity),round(243-105*intensity),round(248-25*intensity))
    else:
        rgb=(round(252-10*intensity),round(238-100*intensity),round(235-110*intensity))
    fill="#%02x%02x%02x"%rgb
    xx=left+col*cellw; yy=top+r*cellh
    p.append(f'<rect x="{xx}" y="{yy}" width="{cellw-2}" height="{cellh-2}" rx="3" fill="{fill}" stroke="#fff"/>')
    p.append(text(xx+(cellw-2)/2,yy+20,f"{rho:.1f}",11))
    if r==0:p.append(text(xx+(cellw-2)/2,top-10,f"I{i:02}",10))
p.append(text(105,top+2*cellh+35,"Values are exploratory because each cell contains five seeds. Positive rho means lower Train J tends to pair with lower Test J.",13,"start","#444"))
# Legend
for idx,val in enumerate((-1,-.5,0,.5,1)):
    xx=390+idx*75
    rgb=(round(239-160*val),round(243-105*val),round(248-25*val)) if val>=0 else (round(252-10*abs(val)),round(238-100*abs(val)),round(235-110*abs(val)))
    legend_fill="#%02x%02x%02x"%rgb
    p.append(f'<rect x="{xx}" y="255" width="55" height="20" fill="{legend_fill}"/>')
    p.append(text(xx+27,294,f"{val:.1f}",10))
p.append("</svg>")
(ROOT/"cell_spearman_heatmap.svg").write_text(chr(10).join(p),encoding="utf-8")

# Objective components.
p=svg_start(1180,690,"Objective component associations, all 160 saved champions")
axis(p,95,90,440,440,"Train distance contribution (log1p)","Test distance contribution (log1p)")
scatter(p,data,"train_distance_score","test_distance_score",95,90,440,440,True)
axis(p,660,90,440,440,"Train delay contribution (log1p)","Test delay contribution (log1p)")
scatter(p,data,"train_delay_score","test_delay_score",660,90,440,440,True)
p.append(text(590,635,"Distance correlation: Pearson 0.698, Spearman 0.724. Delay: Pearson -0.009, Spearman 0.366.",13))
p.append("</svg>")
(ROOT/"objective_components.svg").write_text(chr(10).join(p),encoding="utf-8")



