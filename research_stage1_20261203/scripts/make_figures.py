"""Generate Beamer-ready vector and raster figures from the saved artifacts."""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyBboxPatch, Patch
from matplotlib.lines import Line2D

from read_artifacts import (
    STAGE, ROOT, NEW, E, E2, E3, E5, FEATURES, SYMBOLS, RUNS, load_data, tstamp
)

INK="#173149"; MUTED="#485C70"; GRID="#DFE7EE"; FIX="#EFF3F6"; BLUE="#165580"
GREEN="#166847"; GOLD="#906004"; ORANGE="#A84B0B"; RED="#A52333"; WHITE="#FFFFFF"
PALE_BLUE="#E5F2FD"; PALE_GREEN="#E7F6EE"; PALE_GOLD="#FFF0C5"; PALE_ORANGE="#FFF0E2"; PALE_RED="#FDEDEF"
mpl.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"text.color":INK,
    "axes.labelcolor":INK,"xtick.color":MUTED,"ytick.color":MUTED,"axes.edgecolor":GRID,
    "svg.fonttype":"none","pdf.fonttype":42,"axes.spines.top":False,"axes.spines.right":False,
    "savefig.facecolor":"white"})
FIGURES=[]
STATE=E5/"evidence/T1_FOCAL_STATE.json"
RANK=E5/"COMMON_STATE_CANDIDATE_SCORES.csv.gz"
TRACE=E5/"evidence/R001/captured_candidates.jsonl.gz"
OP=E3/"OPERATOR_EFFECTIVENESS.csv"
GEN=E2/"GENERATION_METRICS.csv"
LINEAGE=E3/"lineage_graphs/ANCESTOR_DAGS.json"
ATTEMPTS=E3/"OPERATOR_ATTEMPTS.jsonl.gz"

def relative(p):
    path=Path(p)
    return (path.relative_to(ROOT) if path.is_absolute() else path).as_posix()
def panel(title,sub):
    f=plt.figure(figsize=(11.2,6.3),layout=None,facecolor=WHITE)
    f.text(.055,.932,title,fontsize=23,fontweight="bold",color=INK)
    f.text(.055,.868,sub,fontsize=11,color=MUTED)
    f.add_artist(Line2D([.055,.945],[.84,.84],color=GRID,lw=1,transform=f.transFigure))
    return f
def diagram(f):
    a=f.add_axes((.055,.135,.89,.68)); a.set(xlim=(0,100),ylim=(0,60)); a.axis("off");return a
def save(f,category,name,caption,files,scope,short):
    stem=Path("figures")/category/name
    out=STAGE/stem
    out.parent.mkdir(parents=True,exist_ok=True)
    f.text(.055,.063,short,fontsize=8.5,color=MUTED)
    f.text(.945,.063,"GP–DPDP",ha="right",fontsize=8.5,color=BLUE,fontweight="bold")
    for kind in ("svg","pdf","png"):
        f.savefig(out.with_suffix("."+kind),dpi=190)
    plt.close(f)
    FIGURES.append(dict(id=name,category=category,title=caption,scope=scope,
        source_data=" | ".join(relative(x) for x in files),editable="scripts/make_figures.py",
        svg=stem.with_suffix(".svg").as_posix(),pdf=stem.with_suffix(".pdf").as_posix(),png=stem.with_suffix(".png").as_posix()))
def txt(a,x,y,text,size=11,**kw):
    a.text(x,y,text,fontsize=size,ha=kw.pop("ha","center"),va=kw.pop("va","center"),**kw)
def box(a,x,y,text,w=19,h=10,kind="fixed",size=10):
    bg,edge={"fixed":(FIX,MUTED),"gp":(PALE_BLUE,BLUE),"ok":(PALE_GREEN,GREEN),"change":(PALE_ORANGE,ORANGE),
             "bad":(PALE_RED,RED),"const":(PALE_GOLD,GOLD)}[kind]
    a.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle="round,pad=.12,rounding_size=1.0",
                               ec=edge,fc=bg,lw=1.25,zorder=2))
    txt(a,x,y,text,size,color=edge,zorder=3)
def arrow(a,points,color=MUTED,style="-",lw=1.35):
    if len(points)>2:
        a.plot(*zip(*points[:-1]),color=color,lw=lw,linestyle=style,zorder=1)
    a.annotate("",xy=points[-1],xytext=points[-2],arrowprops=dict(arrowstyle="-|>",lw=lw,
       color=color,linestyle=style,shrinkA=0,shrinkB=0,mutation_scale=11),zorder=1)

def frameworks():
    f=panel("Kiến trúc GP–DPDP","Temporal split, tiến hóa và đánh giá policy đã khóa")
    a=diagram(f)
    a.axhspan(24,59,color="#F7FAFC",zorder=0);a.axhspan(0,21,color="#F1FAF5",zorder=0)
    txt(a,2,55,"TRAINING",10,ha="left",color=BLUE,fontweight="bold")
    txt(a,2,17,"TESTING / DEPLOYMENT",10,ha="left",color=GREEN,fontweight="bold")
    for x,y,s,k in [(10,41,"DPDP dataset","fixed"),(33,41,"Temporal split","fixed"),(56,41,"Một AST mỗi cá thể\nG0 Full/Grow","gp"),(82,41,"Fitness trên Train","gp"),(65,25,"Toán tử tiến hóa","gp"),
                    (81,11,"Khóa Best Train\nG0–G9","gp"),(53,11,"Rollout với\ncây đã khóa","ok"),(25,11,"J trên Test25","ok")]:
        box(a,x,y,s,20 if x!=82 else 21,9,k)
    for p in [[(20,41),(23,41)],[(43,41),(46,41)],[(66,41),(71.5,41)],[(82,36.5),(82,25),(75,25)],[(55,25),(49,25),(49,36.5)],[(92.5,41),(97,41),(97,11),(91,11)],[(71,11),(63,11)],[(43,11),(35,11)],[(33,36.5),(33,19),(53,19),(53,15.5)]]:
        arrow(a,p)
    txt(a,42,20.8,"Test riêng",9,color=GREEN)
    save(f,"framework","overall","Overall Framework",[NEW/"gp_dpdp_100_pop100_train75_runner.py",E/"RUN_INVENTORY.csv"],"Instance 9 NEW matrix","Nguồn: trainer NEW, prepare_partitions và run_main · Instance 9")

    f=panel("Đánh giá một cá thể GP","Cùng một cây chấm mọi candidate trong một rollout với simulator được khởi tạo riêng")
    a=diagram(f)
    top=[(10,"Khởi tạo fleet,\ndock và lịch"),(36,"Release đơn;\nepoch 600 s"),(62,"EDD và chia\nnhóm hàng"),(87,"Sinh cặp chèn\nqua mọi xe")]
    for x,s in top: box(a,x,49,s,20,10)
    for l,r in zip(top,top[1:]): arrow(a,[(l[0]+10,49),(r[0]-10,49)])
    mids=[(87,"Kiểm tra\nfeasibility","fixed"),(63,"Forecast và\nvector terminal","fixed"),
          (39,"Priority score\nf(x) của AST","gp"),(15,"Argmin và\ncập nhật route","ok")]
    for x,s,k in mids: box(a,x,29,s,20,10,k)
    arrow(a,[(87,44),(87,34)])
    for l,r in zip(mids,mids[1:]): arrow(a,[(l[0]-10,29),(r[0]+10,29)])
    box(a,14,8,"Áp quyết định;\nchạy event",23,9);box(a,47,8,"Log hoàn tất và\naudit độc lập",25,9);box(a,80,8,"J / fitness\nhoặc invalid",24,9,"gp")
    for p in [[(15,24),(15,12.5)],[(25.5,8),(34.5,8)],[(59.5,8),(68,8)],[(2.5,8),(0,8),(0,39),(36,39),(36,44)],[(15,34),(15,38),(62,38),(62,44)]]: arrow(a,p,color=GREEN if len(p)>3 else MUTED)
    txt(a,10,40,"epoch sau",8.5,color=GREEN);txt(a,57,39.8,"còn nhóm",8.5,color=GREEN)
    txt(a,87,19,"Loại ứng viên không khả thi",8.5,color=RED)
    save(f,"framework","fitness_loop","Fitness Evaluation Framework",[NEW/"run_dpdp_insertion.py",NEW/"dpdp_insertion.py",NEW/"verify_dpdp_score.py"],"Implementation NEW","Nguồn: RunModel.routing_callback, InsertionPolicy.decide và verify")

    f=panel("Tiến hóa quần thể GP","Một elite giữ nguyên. Crossover và mutation có thể cùng xảy ra trên một offspring.")
    a=diagram(f)
    for x,y,s,k,w in [(9,49,"G0", "gp",13),(31,49,"Đánh giá\nfitness","gp",21),(58,49,"Đã đánh giá\nG9?","fixed",20),(86,49,"Khóa Best Train","ok",23),
                    (31,30,"Giữ 1 elite","gp",21),(58,30,"Tournament 3\nchọn parent 1","gp",21),(86,30,"Thử crossover .8\nchọn donor nếu gọi","gp",23),
                    (86,10,"Thử mutation .3\ntrên kết quả trước","gp",23),(58,10,"Thêm offspring\nvào G kế tiếp","gp",22),(29,10,"Checkpoint\nvà đổi thế hệ","fixed",20)]:
        box(a,x,y,s,w,9,k)
    for p in [[(15.5,49),(20.5,49)],[(41.5,49),(48,49)],[(68,49),(74.5,49)],[(58,44.5),(58,34.5)],[(53,44.5),(53,39),(31,39),(31,34.5)],
              [(68.5,30),(74.5,30)],[(86,25.5),(86,14.5)],[(74.5,10),(69,10)],[(41.5,30),(45,30),(45,19),(58,19),(58,14.5)],[(47,10),(39,10)],[(19,10),(6,10),(6,40),(31,40),(31,44.5)]]:
        arrow(a,p)
    txt(a,70,51.7,"có",8);txt(a,61,40,"chưa",8)
    txt(a,64,2,"Nếu cả hai phép thử đều false: reproduction sao chép parent 1.",10,color=MUTED)
    save(f,"framework","gp_evolution","GP Evolution Framework",[NEW/"gp_dpdp_100_pop100_runner.py",NEW/"dpdp_gp.py"],"Implementation NEW","Nguồn: breed_with_trace và các toán tử AST trong dpdp_gp.py")

    f=panel("Hai không gian tìm kiếm","Fitness truyền chất lượng tuyến thực hiện về không gian cây biểu thức")
    a=diagram(f);a.axhspan(33,59,color="#F0F6FC");a.axhspan(4,29,color="#F0F9F4")
    txt(a,2,55,"GP SEARCH SPACE",10,ha="left",fontweight="bold",color=BLUE)
    txt(a,2,25,"DPDP SOLUTION SPACE",10,ha="left",fontweight="bold",color=GREEN)
    for x,y,s,k,w in [(22,43,"Cá thể GP\nAST hợp lệ","gp",25),(60,43,"Priority rule\nf(x) → scalar","gp",27),
        (60,15,"Candidate ranking\nvà lựa chọn insertion","ok",27),(22,15,"Complete route\nqua nhiều epoch","ok",25),
        (88,15,"Tính J","fixed",15),(88,43,"Fitness\nfeedback","fixed",15)]:
        box(a,x,y,s,w,12,k)
    for p in [[(34.5,43),(46.5,43)],[(60,37),(60,21)],[(46.5,15),(34.5,15)],[(22,9),(22,2),(88,2),(88,9)],[(88,21),(88,37)],[(80.5,43),(73.5,43)]]:arrow(a,p)
    save(f,"framework","search_spaces","Quan hệ GP search space và DPDP solution space",[NEW/"dpdp_gp.py",NEW/"dpdp_insertion.py",NEW/"verify_dpdp_score.py"],"Implementation NEW","Nguồn: TreeRanker, InsertionPolicy và scorer độc lập")

def tree(a,node,region,highlight=(),labels=True):
    x0,x1,y0,y1=region
    places=[];edges=[];leaf=[0]
    def plan(n,path=(),depth=0):
        index=len(places)
        places.append(None)
        children=[]
        for i,b in enumerate(n.get("args",[])):
            child,x=plan(b,path+(i,),depth+1)
            edges.append((index,child))
            children.append(x)
        if children: x=sum(children)/len(children)
        else:
            x=leaf[0];leaf[0]+=1
        places[index]=(n,path,depth,x)
        return index,x
    plan(node)
    depth=max(p[2] for p in places)
    coords=[(x0+(x1-x0)*(j+.5)/leaf[0],y1-(y1-y0)*d/max(1,depth)) for _,_,d,j in places]
    for i,j in edges:
        a.plot(*zip(coords[i],coords[j]),color=GRID,lw=1.5,zorder=1)
    for (n,p,d,_),(x,y) in zip(places,coords):
        k="gp" if "op" in n else "const" if "const" in n else "ok"
        label=n["op"] if k=="gp" else str(n["const"]) if k=="const" else SYMBOLS[n["feature"]]
        if any(p[:len(h)]==h for h in highlight): k="change"
        kw=dict(w=4.25 if len(label)>2 else 3.1,h=4.65,size=10 if labels else 8.4)
        if x1-x0<50: kw.update(w=min(kw["w"],(x1-x0)/leaf[0]*.91),h=4.5,size=8.5)
        box(a,x,y,label,kind=k,**kw)
def tree_legend(a,y):
    for x,s,c in [(19,"Function",BLUE),(41,"Terminal",GREEN),(63,"Constant",GOLD),(85,"Vị trí thay đổi",ORANGE)]:
        txt(a,x,y,s,9,color=c)
    txt(a,49,-.3,"D = Δ distance · T = Δ tardiness · W = Δ waiting · S = slack · C = min residual",8.8,color=MUTED)
def trees(d):
    names=["a1_g0_m26","a1_g7_m74","a1_g8_m5","b2_g7_m75"]
    for name,x in zip(names,d["examples"]):
        f=panel(f'Cây GP {x["run"]} {x["member"]}',f'Depth {x["depth"]} · {x["nodes"]} nodes · SHA-256 {x["hash"][:16]}…')
        a=diagram(f);tree(a,x["ast"],(1,99,9,54));tree_legend(a,4.4)
        save(f,"trees",name,f'AST đầy đủ của {x["run"]} {x["member"]}',[x["source"],x["train_receipt"]],"AST thực tế, đã kiểm hash","Nguồn: model JSON + Train receipt · quy ước root depth = 0")
    pa,ch=d["examples"][1:3]
    f=panel("Một terminal thay đổi sau mutation","A1 G7/M74 → G8/M5 · Path 0.0.1 · T × C → T × T")
    a=diagram(f)
    txt(a,24,58,"Parent G7/M74",11,fontweight="bold");txt(a,76,58,"Offspring G8/M5",11,fontweight="bold")
    tree(a,pa["ast"],(0,48,10,50),[(0,0,1)]);tree(a,ch["ast"],(52,100,10,50),[(0,0,1)])
    a.plot([50,50],[7,55],color=GRID);tree_legend(a,4.4)
    save(f,"trees","a1_mutation_compare","So sánh hai AST và terminal mutation",[pa["source"],ch["source"],ATTEMPTS],"AST thực tế; chỉ một lá khác","Nguồn: A1 G7/M74, G8/M5 và E2.3 operator attempts")

def route(a,nodes,y,start=27,end=97,compact=False):
    w=min(6 if not compact else 4.4,(end-start)/max(1,len(nodes))*.80)
    xs=np.linspace(start,end,max(2,len(nodes)))[:len(nodes)]
    for i,(s,k) in enumerate(nodes):
        if i: arrow(a,[(xs[i-1]+w/2,y),(xs[i]-w/2,y)])
        box(a,xs[i],y,s,w,5.3 if compact else 7,k,8.1 if compact else 9.7)
def routing(d):
    st=d["state"];g=st["group"];rows=d["candidates"]
    code={s:f"F{i+1:02}" for i,s in enumerate(sorted({v["factory"] for b in st["plans"].values() for v in ([b["current"]] if b["current"] else [])+b["future"]}|{g["pickup"],g["delivery"]}))}
    def nodes(vehicle,seq=None,p=None,j=None,show_lock=True):
        old=st["plans"][vehicle]["future"]
        seq=seq if seq is not None else [b["factory"] for b in old]
        return [(code[b]+("\nP" if i==p else "\nD" if i==j else ""),
            "change" if i==p or i==j else "gp" if i==0 and show_lock and st["fleet"][vehicle]["destination"] else "fixed") for i,b in enumerate(seq)]
    f=panel("T1 · Trạng thái trước khi chèn","Instance 9 · Validation20 · 16:50 · Nhóm 1 của đơn 1648150066 · 3 pallet")
    a=diagram(f)
    for i,(v,fleet) in enumerate(st["fleet"].items()):
        y=53-i*10
        phase="đang đi" if fleet["destination"] and not fleet["current"] else "tại nhà máy"
        qty=sum(st["items"][item]["quantity"] for item in fleet["carrying"])
        txt(a,1,y,f"{v}  ·  {qty:g}/15  ·  {phase}",9.7,ha="left")
        route(a,nodes(v),y,27,95)
    txt(a,1,3,f'Pickup {code[g["pickup"]]} → Delivery {code[g["delivery"]]} · Due {tstamp(g["due"])} · Xanh dương: destination đã khóa.',10,ha="left",color=BLUE)
    save(f,"routing","t1_before","T1: trạng thái đội xe và tuyến tương lai",[STATE],"Dữ liệu thực tế tại t = 60600 s","Nguồn: E2.5 / T1_FOCAL_STATE.json")

    chosen=sorted(rows,key=lambda r:r["child_rank"])[0]
    parent=sorted(rows,key=lambda r:r["parent_rank"])[0]
    other=sorted(rows,key=lambda r:r["child_rank"])[1]
    f=panel("T1 · Ba phương án chèn","25 vị trí được đếm · 13 bị loại qua feasibility · 12 có terminal và priority score")
    a=diagram(f)
    for y,r,label in [(49,chosen,"Thắng theo con"),(34,other,"Hạng 2 theo con"),(19,parent,"Thắng theo cha")]:
        txt(a,0,y,f'{label}\n{r["id"]}',10,ha="left")
        route(a,nodes(r["v"],r["future_after"],r["p"],r["d"]),y,27,95)
    box(a,21,5,"13 rejected",19,6,"bad",10);txt(a,35,5,"Trace focal chỉ lưu tổng loại. Không gán nguyên nhân cho từng slot.",10,ha="left",color=MUTED)
    save(f,"routing","t1_candidates","T1: ba phương án chèn đã kiểm hash",[STATE,RANK,TRACE],"Cùng snapshot; số loại là aggregate","Nguồn: E2.5 / T1 và captured_candidates R001")

    f=panel("T1 · Terminal và priority score","Đầy đủ 12 ứng viên khả thi · Hạng 1 là score nhỏ nhất, sau tie-break")
    a=f.add_axes((.057,.116,.886,.704));a.axis("off")
    ordered=sorted(rows,key=lambda x:x["child_rank"])
    def nf(x): return f"{x:,.6f}" if abs(x)<1e6 else f"{x:,.2f}"
    vals=[[r["id"],*[f'{r[s]:.5g}' for s in FEATURES],nf(r["parent"]),str(r["parent_rank"]),nf(r["child"]),str(r["child_rank"])] for r in ordered]
    t=a.table(cellText=vals,colLabels=["Xe:p:d","D · km","T · s","W · xe·s","S · s","C · pallet","Score cha","Hạng","Score con","Hạng"],
        colWidths=[.13,.072,.09,.09,.09,.09,.155,.055,.17,.055],cellLoc="right",loc="center")
    t.auto_set_font_size(False);t.set_fontsize(9.6);t.scale(.97,1.40)
    for (i,j),cell in t.get_celld().items():
        cell.set_edgecolor(WHITE)
        cell.set_facecolor(PALE_BLUE if i==0 else PALE_GREEN if i==1 else PALE_ORANGE if i==12 else FIX if i%2==0 else WHITE)
        if i==0:cell.get_text().set_weight("bold")
    save(f,"routing","t1_scores","T1: five terminals và scores của cả hai cây",[RANK],"Đã tính lại score và xếp hạng từng candidate","Nguồn: E2.5 / COMMON_STATE_CANDIDATE_SCORES · làm tròn khi hiển thị")

    f=panel("Pair Insertion · Cập nhật tuyến thắng","Ví dụ thật T1 · A1 G8/M5 chọn V_1:p=1,d=2 · thứ tự cũ được bảo toàn")
    a=diagram(f)
    for y,l,seq in [(48,"A. Future ban đầu",nodes(chosen["v"])),(33,"B. Chèn pickup",nodes(chosen["v"],chosen["future_after"][:2]+chosen["future_after"][3:],chosen["p"])),(18,"C. Chèn delivery",nodes(chosen["v"],chosen["future_after"],chosen["p"],chosen["d"]))]:
        txt(a,1,y,l,11,ha="left");route(a,seq,y,31,88)
    txt(a,1,5,"Pickup: item 7 → 8 → 9. Delivery: 9 → 8 → 7 (LIFO). Xe khác giữ nguyên trong group này.",10,ha="left")
    save(f,"routing","t1_pair_insertion","Pair Insertion trên tuyến thật trước và sau",[STATE,RANK,NEW/"dpdp_insertion.py"],"Ví dụ thật V_1 và route hash trùng","Nguồn: E2.5 / T1 · destination đầu được giữ nguyên")

    test=d["test"]; visits=test["visits"]
    f=panel("A1 Test25 · Chuỗi visit đã thực hiện","Instance 9 · 34 item từ 25 đơn · tổng 363,6 km · trễ 0 s · J = 72,72")
    a=diagram(f)
    for i,(v,o) in enumerate(sorted(test["origins"].items())):
        y=53-i*10.35
        txt(a,1,y,f'{v}  ·  {test["km"][v]} km',10,ha="left")
        seq=[(test["lookup"][o]+"\nGốc","gp")]
        for row in visits:
            if row["vehicle"]!=v: continue
            p=len(row["pickups"]); drop=len(row["deliveries"])
            seq.append((row["factory_code"]+"\n"+(f"P{p}" if p else "")+((" / " if p else "")+f"D{drop}" if drop else ""),
                       "ok" if p else "change" if drop else "fixed"))
        route(a,seq,y,22,98,compact=True)
    txt(a,1,2,"P / D: số item nạp / dỡ tại visit. ID nhà máy đầy đủ và item ID nằm trong test25_visits.csv.",9.5,ha="left",color=MUTED)
    save(f,"routing","a1_test25_routes","Lời giải Test25 thực hiện của 5 xe",[test["trace"]],"Chuỗi OD thực từ log, kể cả visit liên tiếp cùng nhà máy","Nguồn: A1 w16 / simulation.log và scorer · tra ID nhà máy trong bảng dữ liệu")

    f=panel("A1 Test25 · Timeline thực hiện","Năm tuyến theo log sự kiện · trục giờ từ đầu ngày mô phỏng")
    a=f.add_axes((.085,.188,.85,.59))
    colors={"Travel":BLUE,"Chờ dock":ORANGE,"Phục vụ":GREEN}
    vs=sorted(test["origins"])
    for row in visits:
        y=vs.index(row["vehicle"])
        for l,r,c in [("departure","arrival","Travel"),("arrival","service_start","Chờ dock"),("service_start","finish","Phục vụ")]:
            start,finish=[float(row[k])/3600 for k in (l,r)]
            if finish>start:a.barh(y,finish-start,left=start,height=.55,color=colors[c],edgecolor=WHITE,lw=.5)
    a.set_yticks(range(5),vs);a.invert_yaxis()
    lo=int(min(r["departure"] for r in visits)/3600);hi=int(max(r["finish"] for r in visits)/3600)+1
    a.set_xticks(range(lo,hi+1),[f"{h%24:02}:00"+(" (+1)" if h>=24 else "") for h in range(lo,hi+1)])
    a.tick_params(axis="x",labelsize=8);a.grid(axis="x",color=GRID);a.set_axisbelow(True)
    wait=sum(r["wait"] for r in visits)
    a.legend(handles=[Patch(color=v,label=k) for k,v in colors.items()],loc="upper center",bbox_to_anchor=(.5,-.11),ncols=3,frameon=False)
    save(f,"routing","a1_test25_timeline","Timeline travel, chờ dock và service của A1 Test25",[test["trace"]],"Sự kiện thật; khoảng trắng là thời gian rỗi; tổng chờ "+str(wait)+" s","Nguồn: A1 w16 / simulation.log · tổng chờ dock "+str(wait)+" s")

def constraints(d):
    f=panel("Capacity · Kiểm ở từng thao tác","Ví dụ lý thuyết · sức chứa Q = 15 pallet · tải trước thao tác = 12 pallet")
    a=diagram(f)
    for y,right,k,desc in [(42,14,"ok","12 + 2 ≤ 15"),(19,16,"bad","12 + 4 > 15")]:
        for x,value,style in [(13,"12 pallet","fixed"),(49,f"{right} pallet",k),(82,desc,k)]:
            box(a,x,y,value,22,10,style,12)
        arrow(a,[(24,y),(38,y)]);arrow(a,[(60,y),(71,y)])
    txt(a,49,3,"Chặn vi phạm ngay tại bước nạp, kể cả khi tải cuối tuyến trở về 0.",11)
    save(f,"constraints","capacity","Capacity theo stack từng bước",[NEW/"dpdp_feasibility.py"],"Minh họa lý thuyết, không đo","Nguồn implementation: _validate, kiểm tổng quantity sau mỗi thao tác")

    f=panel("LIFO · Dỡ từ đỉnh stack","Ví dụ lý thuyết · hai item được nạp theo thứ tự a rồi b")
    a=diagram(f)
    box(a,16,32,"[a, b]\nđỉnh ở phải",24,14)
    box(a,52,44,"Dỡ b → [a]",27,12,"ok",13);box(a,52,20,"Dỡ a → lỗi",27,12,"bad",13)
    box(a,86,44,"Sau đó dỡ a",19,12,"ok",12)
    arrow(a,[(28,36),(38.5,44)]);arrow(a,[(28,28),(38.5,20)]);arrow(a,[(65.5,44),(76.5,44)])
    txt(a,51,5,"Trong một visit, thực hiện danh sách delivery trước danh sách pickup.",11)
    save(f,"constraints","lifo","LIFO khi nạp và dỡ",[NEW/"dpdp_feasibility.py"],"Minh họa lý thuyết","Nguồn implementation: _validate, stack LIFO với current và future visits")

    f=panel("Pickup trước delivery","Ví dụ lý thuyết · cùng xe phải nạp và dỡ một item tại đúng nhà máy")
    a=diagram(f)
    for y,label,labels,k in [(43,"Hợp lệ",["V_1: pickup i","V_1: delivery i"],"ok"),
                             (22,"Không hợp lệ",["V_1: delivery i","V_1: pickup i"],"bad"),
                             (6,"Không hợp lệ",["V_1: pickup i","V_2: delivery i"],"bad")]:
        txt(a,3,y,label,11,ha="left",color=GREEN if k=="ok" else RED)
        for x,v in zip([38,77],labels):box(a,x,y,v,28,9,k,11)
        arrow(a,[(52,y),(63,y)])
    save(f,"constraints","precedence","Precedence và same-vehicle",[NEW/"dpdp_feasibility.py",NEW/"verify_dpdp_score.py"],"Minh họa lý thuyết","Nguồn implementation: _validate; verify kiểm cùng xe, đúng OD và đủ item")

    f=panel("Dock contention · Phục vụ với số cổng hữu hạn","Ví dụ lý thuyết · một dock · V_2 tới trong khi V_1 đang phục vụ")
    a=diagram(f)
    for x,l in [(23,"Đến V_1"),(46,"Đến V_2"),(68,"V_1 rời dock"),(93,"V_2 rời dock")]:
        a.plot([x,x],[8,52],ls=":",color=GRID);txt(a,x,54,l,9)
    txt(a,2,38,"V_1",12,ha="left");txt(a,2,22,"V_2",12,ha="left");txt(a,2,7,"Dock",12,ha="left")
    for x0,x1,y,s,k in [(23,68,38,"Docking + dỡ/nạp","gp"),(46,68,22,"Chờ","change"),(68,93,22,"Phục vụ","ok"),(23,68,7,"V_1 chiếm cổng","gp"),(68,93,7,"V_2 chiếm cổng","ok")]:
        box(a,(x0+x1)/2,y,s,x1-x0-.7,8,k,10)
    save(f,"constraints","dock","Dock contention và FCFS forecast",[NEW/"dpdp_schedule.py"],"Minh họa lý thuyết, không định lượng Test25","Nguồn implementation: predict_fixed_routes, heap thời điểm đến và dock rảnh")

    f=panel("Locked destination · Chèn sau visit đầu","T1 thật · V_1 đang đi · destination đầu và ETA 62.604 s đã được công bố")
    a=diagram(f)
    for y,label,n in [(44,"Route trước",[("Khóa","gp"),("Cũ","fixed")]),(27,"p = 0",[("P","bad"),("Khóa","gp"),("Cũ","fixed")]),(10,"p = 1, d = 2",[("Khóa","gp"),("P","change"),("D","change"),("Cũ","fixed")])]:
        txt(a,2,y,label,11,ha="left");route(a,n,y,28,92)
    txt(a,7,22,"ngoài miền",8.5,ha="center",color=RED)
    save(f,"constraints","locked_destination","V_1 giữ destination đã công bố",[STATE,NEW/"dpdp_insertion.py"],"p=0 minh họa ngoài miền enumeration, không phải candidate reject quan sát","Nguồn: T1 / V_1 và candidates, start = 1 nếu destination khác None")

def operators(d):
    p1,p2,ch,att=d["cross"]
    rp=tuple(att["recipient_path"]);dp=tuple(att["donor_path"])
    f=panel("Subtree crossover · A1 G1/M1",f'Recipient {p1["member"]}:{ ".".join(map(str,rp))} · Donor {p2["member"]}:{ ".".join(map(str,dp))} · attempt 1 hợp lệ')
    a=diagram(f)
    for x0,x1,model,path,role in [(0,29,p1,rp,"Recipient"),(34,63,p2,dp,"Donor"),(69,100,ch,rp,"Offspring")]:
        txt(a,(x0+x1)/2,57,role,11,fontweight="bold")
        tree(a,model["ast"],(x0,x1,10,49),[path])
    a.plot([31,31],[8,55],color=GRID);a.plot([66,66],[8,55],color=GRID)
    tree_legend(a,4.3)
    save(f,"operators","crossover","Crossover thực tế A1 G1/M1",[ATTEMPTS,p1["source"],p2["source"],ch["source"]],"AST và replacement được kiểm hash","Nguồn: E2.3 / accepted attempt A1 G1/M1; offspring giữ kiến trúc hai nhánh")

    f=panel("Subtree mutation · A1 G8/M5","Grow tạo leaf T cho recipient path 0.0.1 trong cây cha G7/M74")
    a=diagram(f)
    a.set_ylim(-2,60)
    for x,n,title in [(20,"C","Subtree cũ"),(50,"T","Grow trả leaf"),(80,"T","Subtree mới")]:
        txt(a,x,43,title,11,fontweight="bold")
        box(a,x,29,n,15,13,"change" if x!=50 else "ok",17)
    arrow(a,[(27.5,29),(42.5,29)],ORANGE);arrow(a,[(57.5,29),(72.5,29)],ORANGE)
    txt(a,50,9,"Cây con có cùng depth và nodes ở ca này. Giới hạn run A1: depth ≤ 5, nodes ≤ 63.",10.3)
    save(f,"operators","mutation","Mutation thật tại path 0.0.1",[ATTEMPTS,d["examples"][1]["source"],d["examples"][2]["source"]],"Thay đúng một leaf; AST đầy đủ trong cây so sánh","Nguồn: E2.3 / A1 G7/M74 → G8/M5")

def feature_axes(f):
    return [f.add_axes([.075+i*.299,.50-j*.345,.247,.266]) for j in range(2) for i in range(3)]
def feature_plots(d):
    x=d["vlist"]; s=d["stats"]
    units=dict(zip(FEATURES,("km","giây","xe·giây","giây","pallet")))
    f=panel("Phân bố terminal trên candidate khả thi","R001/V001 · Instance 9 Validation20 · 292 vector · 21 group")
    aa=feature_axes(f)
    for a,(k,v) in zip(aa,x.items()):
        a.hist(v,bins=18 if k!="W" else [-.5,.5],color=BLUE,alpha=.88,edgecolor=WHITE,lw=.6)
        a.set_title(fr"{k} [{units[k]}]",loc="left",fontsize=10,fontweight="bold")
        a.tick_params(labelsize=8);a.grid(axis="y",color=GRID);a.set_axisbelow(True)
        if k=="W":a.set_xticks([0]);a.annotate("292 tại 0",(0,210),ha="center",color=WHITE,fontsize=10)
        else:a.ticklabel_format(style="sci",axis="x",scilimits=(-2,3))
    aa[-1].axis("off")
    aa[-1].text(.03,.68,"561 examined\n292 khả thi có feature\n269 rejected",fontsize=12,linespacing=1.5,va="top")
    save(f,"features","terminal_histograms","Histogram năm terminal trên R001",[TRACE],"Đếm candidate, phụ thuộc trong một rollout","Nguồn: E2.5 / R001 · mỗi histogram giữ đơn vị gốc")

    f=panel("Boxplot terminal theo đơn vị gốc","Median, IQR, whisker 1,5 IQR và outlier · 292 phần tử khả thi mỗi terminal")
    aa=feature_axes(f)
    for a,(k,v) in zip(aa,x.items()):
        a.boxplot(v,orientation="horizontal",widths=.44,patch_artist=True,
            boxprops={"facecolor":PALE_BLUE,"edgecolor":BLUE},medianprops={"color":ORANGE,"lw":2},
            flierprops={"marker":".","markersize":3,"markeredgecolor":MUTED})
        a.set_title(fr"{k} [{units[k]}]",loc="left",fontsize=10,fontweight="bold")
        a.set_yticks([]);a.tick_params(labelsize=8);a.grid(axis="x",color=GRID);a.set_axisbelow(True)
        if k=="W":a.set_xticks([0])
        else:a.ticklabel_format(style="sci",axis="x",scilimits=(-2,3))
    aa[-1].axis("off")
    aa[-1].text(.03,.70,"W = 0 trên panel này.\nCác trục riêng theo đơn vị.\nS có cả giá trị âm và dương.",fontsize=11,linespacing=1.5,va="top")
    save(f,"features","terminal_boxplots","Boxplot năm terminal trên R001",[TRACE],"Không dùng để suy waiting hằng 0 tổng quát","Nguồn: E2.5 / R001 · 561 examined, 292 candidate có feature")

    f=panel("Độ lớn các terminal đầu vào","So sánh log₁₀(1 + |x|) của số raw theo đơn vị ghi bên trái")
    a=f.add_axes((.15,.18,.76,.60))
    groups=[np.log10(1+np.abs(v)) for v in x.values()]
    bp=a.boxplot(groups,orientation="horizontal",tick_labels=[f"{k} [{units[k]}]" for k in FEATURES],patch_artist=True,
                  medianprops={"color":ORANGE,"lw":2},flierprops={"marker":".","markersize":4,"markeredgecolor":MUTED})
    for bpbox in bp["boxes"]:bpbox.set(facecolor=PALE_BLUE,edgecolor=BLUE)
    a.invert_yaxis();a.set_xlabel("log₁₀(1 + |giá trị raw|)");a.grid(axis="x",color=GRID);a.set_axisbelow(True)
    save(f,"features","terminal_magnitude","Độ lớn trên thang log theo số raw",[TRACE],"Chẩn đoán thang đo, log không dùng cho evaluator","Nguồn: E2.5 / R001 · log₁₀(1 + |x|) giữ trường hợp 0")

    f=panel("Tương quan giữa terminal","Spearman ρ với average ranks cho ties · W hằng nên ρ không xác định")
    a=f.add_axes((.23,.17,.49,.62))
    def rank(v):
        _,i,n=np.unique(v,return_inverse=True,return_counts=True)
        return (np.cumsum(n)-(n-1)/2)[i]
    cols=[rank([row[key] for row in d["raw_features"]]) for key in FEATURES]
    with np.errstate(invalid="ignore",divide="ignore"):
        arr=np.corrcoef(cols)
    colors=mpl.colormaps["RdBu"].copy()
    colors.set_bad(FIX)
    bounds=np.arange(6)-.5
    im=a.pcolormesh(bounds,bounds,arr,vmin=-1,vmax=1,cmap=colors,rasterized=False)
    a.set_aspect("equal")
    a.invert_yaxis()
    a.set_xticks(range(5),list(FEATURES));a.set_yticks(range(5),list(FEATURES))
    for i in range(5):
        for j in range(5):
            z=arr[i,j];txt(a,j,i,"—" if np.isnan(z) else f"{z:+.2f}",11,color=WHITE if abs(z)>.62 else INK)
    cb=f.colorbar(im,ax=a,shrink=.86,pad=.06)
    cb.solids.set_rasterized(False)
    cb.set_label("Spearman ρ")
    save(f,"features","terminal_correlation","Heatmap Spearman của 5 terminal",[TRACE],"Candidate khả thi của 1 rollout; không làm kiểm định độc lập","Nguồn: E2.5 / R001 · màu xám là ô không xác định")

    f=panel("Đổi giây sang giờ làm đổi top-1 tại T1","Chấm offline 12 vector đã lưu với cây A1 G8/M5 · cùng feasibility và tie key")
    a=diagram(f)
    r=sorted(d["candidates"],key=lambda s:s["child_rank"])
    for row in r:
        y1=53-(row["child_rank"]-1)*3.8;y2=53-(row["hours_rank"]-1)*3.8
        color=ORANGE if row["hours_rank"]==1 else BLUE if row["child_rank"]==1 else GRID
        a.plot([27,73],[y1,y2],color=color,lw=2.2 if color!=GRID else 1)
        txt(a,25,y1,row["id"],9,ha="right",color=color if color!=GRID else MUTED)
        txt(a,75,y2,row["id"],9,ha="left",color=color if color!=GRID else MUTED)
    txt(a,23,59,"T/W/S bằng giây",10,fontweight="bold")
    txt(a,76,59,"T/W/S bằng giờ",10,fontweight="bold")
    txt(a,50,4,"Winner V_1:1:2 → V_4:1:2 · giữ km, pallet, ERC, ε và clip.",10)
    save(f,"features","t1_scale_rank","Đổi thời gian giây sang giờ tại T1",[RANK,d["examples"][2]["source"]],"Offline rescore, không rollout","Nguồn: E2.5 / T1 · Ast evaluation với T, W, S chia 3600")

PAL=dict(zip(RUNS,["#165580","#166847","#B34B10","#695597","#BA8615","#447E82"]))
STY=dict(zip(RUNS,["-","-","-","-","--",":"]))
def evo_axes(f):
    return [f.add_axes((.085+i*.45,.208,.377,.555)) for i in range(2)]
def evo_lines(d,f,fields,ylim=None):
    axes=evo_axes(f)
    for a,n in zip(axes,[55,75]):
        subplot=[r for r in RUNS if any(s["run"]==r and int(s["train_orders"])==n for s in d["evolution"])]
        for run in subplot:
            rows=[r for r in d["evolution"] if r["run"]==run]
            x=[int(r["generation"]) for r in rows]
            for j,(field,name) in enumerate(fields):
                a.plot(x,[float(r[field]) for r in rows],c=PAL[run],ls=STY[run] if j==0 else "--",
                    marker=["o","x","s"][RUNS.index(run)%3] if j==0 else None,ms=4,
                    lw=1.65 if j==0 else 1.2,label=run if j==0 else f"{run} · {name}")
        a.set_title(f"Train{n}",loc="left",fontweight="bold",fontsize=13)
        a.set_xticks(range(10));a.set_xlabel("Generation")
        a.tick_params(labelsize=9)
        a.grid(color=GRID);a.set_axisbelow(True)
        if ylim:a.set_ylim(*ylim)
        if "J" in fields[0][0]:a.ticklabel_format(style="sci",axis="y",scilimits=(0,0))
        a.legend(frameon=False,loc="best",fontsize=8.8,ncols=2 if len(fields)>1 else 1)
    return axes
def evolution(d):
    op=d["ops"]
    def opval(run,k):return next(r for r in op if r["run"]==run and r["operator"]==k)
    f=panel("Tần suất thực tế của các toán tử","Tổng 5.346 slot không elite · xác suất danh nghĩa: 56% / 6% / 24% / 14%")
    a=f.add_axes((.12,.205,.80,.58))
    base=0; valid=891*6
    combined=opval("Total","combined")["call_or_event_count"]
    values=[opval("Total","crossover")["call_or_event_count"]-combined,opval("Total","mutation")["call_or_event_count"]-combined,combined,opval("Total","reproduction")["call_or_event_count"]]
    assert values==[2947,312,1354,733]
    for n,c,l in zip(values,(BLUE,GREEN,ORANGE,MUTED),("Chỉ crossover","Chỉ mutation","Cả hai","Sao chép")):
        a.barh(0,n/valid,left=base,color=c,edgecolor=WHITE,height=.5,label=l)
        a.text(base+n/(2*valid),0,f"{n/valid:.1%}",ha="center",va="center",color=WHITE,fontsize=10,fontweight="bold")
        base+=n/valid
    a.set_xlim(0,1);a.set_ylim(-.35,.48);a.set_yticks([]);a.xaxis.set_major_formatter(mpl.ticker.PercentFormatter(1));a.set_xlabel("Tỷ trọng slot không elite")
    a.legend(loc="upper center",bbox_to_anchor=(.5,1.02),ncols=4,frameon=False,fontsize=10)
    save(f,"evolution","operator_calls","Tỷ lệ sử dụng operator theo 5.346 slot",[OP],"54 elite được loại khỏi mẫu số; có 54 elite trong 5.400 slot","Nguồn: E2.3 / OPERATOR_EFFECTIVENESS.csv")

    f=panel("Crossover đổi genotype bao nhiêu lần?","So hash ngay sau crossover với recipient. Mutation phía sau có thể đổi tiếp.")
    a=f.add_axes((.105,.197,.80,.61))
    n=np.arange(6); denominator=[opval(v,"crossover")["call_or_event_count"] for v in RUNS]
    changed=[opval(v,"crossover")["accepted_change_count"] for v in RUNS]
    rate=np.array(changed)/denominator
    for i,(m,p,x) in enumerate(zip(changed,denominator,rate)):
        a.barh(i,x,color=BLUE,height=.65)
        a.barh(i,1-x,left=x,color=FIX,height=.65)
        a.text(.97,i,f"{m}/{p}   {x:.1%}",ha="right",va="center",color=INK,
               fontsize=10,bbox={"fc":WHITE,"alpha":.97,"ec":"none","pad":2})
    a.set(yticks=n,yticklabels=RUNS,xlim=(0,1.02));a.invert_yaxis()
    a.xaxis.set_major_formatter(mpl.ticker.PercentFormatter(1));a.set_xlabel("Tỷ lệ call đổi hash")
    save(f,"evolution","crossover_changed","Tỷ lệ crossover đổi genotype theo cấu hình",[OP],"Tổng 4.060/4.301; không đo thay đổi phenotype","Nguồn: E2.3 / OPERATOR_EFFECTIVENESS.csv")

    for name,title,sub,fields,ylim in [
        ("best_j","Best Train J theo generation","Hai panel có thang J riêng theo Train split",(("best_J","Best"),),None),
        ("mean_median_j","Mean và median Train J theo generation","Đường có marker là mean. Đường không marker là median.",(("mean_J","Mean"),("median_J","Median")),None),
        ("unique","Unique genotype theo generation","Mỗi generation có 100 member positions · đếm SHA-256 khác nhau",(("unique_genotype_count","Unique"),),(88,102)),
        ("depth","Mean và max depth theo generation","Đường có marker là mean. Nét phụ không marker là max. Root depth = 0.",(("mean_depth","Mean"),("max_depth","Max")),(0,9)),
        ("nodes","Mean và max nodes theo generation","Đường có marker là mean. Nét phụ không marker là max.",(("mean_nodes","Mean"),("max_nodes","Max")),(0,73))]:
        f=panel(title,sub);evo_lines(d,f,fields,ylim)
        save(f,"evolution",name,title,[GEN],"G0–G9; 6 cấu hình trên một GP seed; C2 historical reuse","Nguồn: E2.2 / GENERATION_METRICS.csv · G0–G9 · GP seed 42")

    f=panel("Rejected crossover attempts","Phân loại theo nguyên nhân từ replay · đếm lượt thử nội bộ, không đếm lời gọi thất bại")
    a=f.add_axes((.11,.20,.81,.58))
    x=np.arange(6)
    depth=[opval(k,"crossover")["depth_rejection_count"] for k in RUNS]
    node=[opval(k,"crossover")["nodes_rejection_count"] for k in RUNS]
    a.bar(x,depth,color=RED,label="Vượt depth")
    a.bar(x,node,bottom=depth,color=ORANGE,label="Vượt node cap")
    for i,v in enumerate(np.array(depth)+node):a.text(i,v+2,str(v),ha="center",fontsize=10)
    a.set_xticks(x,RUNS);a.set_ylim(0,max(np.array(depth)+node)*1.18);a.set_ylabel("Số lượt")
    a.grid(axis="y",color=GRID);a.set_axisbelow(True);a.legend(frameon=False)
    save(f,"evolution","crossover_rejected","Crossover attempts bị loại theo cấu hình",[OP],"328 reject, 0 fallback; 327 depth, 1 node theo replay","Nguồn: E2.3 / OPERATOR_EFFECTIVENESS.csv")

    f=panel("DAG phả hệ cá thể A1 G8/M5","48 vị trí tổ tiên, gồm cây đích · 53 cạnh recipient/donor đã xác minh")
    a=diagram(f); line=d["lineage"]
    groups=defaultdict(list)
    for n in line["nodes"]:
        x=int(n["id"].split("/")[0][1:])
        groups[x].append(n["id"])
    positions={}
    for i,nodes in sorted(groups.items()):
        x=5+i*11.2
        ys=np.linspace(49,10,max(1,len(nodes))) if len(nodes)>1 else [29]
        positions.update({node:(x,y) for node,y in zip(nodes,ys)})
        txt(a,x,55,f"G{i}",9,fontweight="bold")
    chain={line["selected"]}; after=line["selected"]
    while True:
        parent=next((edge["source"] for edge in line["edges"] if edge["target"]==after and edge["role"]==1),None)
        if parent is None:break
        chain.add(parent);after=parent
    for edge in sorted(line["edges"],key=lambda z:(z["role"]==1 and z["source"] in chain and z["target"] in chain)):
        xp,yp=positions[edge["source"]];xc,yc=positions[edge["target"]]
        focus=edge["role"]==1 and edge["source"] in chain and edge["target"] in chain
        arrow(a,[(xp+3.5,yp),(xc-3.5,yc)],color=BLUE if focus else "#A9B8C5",
              style="-" if edge["role"]==1 else "--",lw=1.15 if focus else .55)
    for label,(x,y) in positions.items():
        box(a,x,y,label.split("/")[1],7,3.8,"change" if label==line["selected"] else "gp" if label in chain else "fixed",8)
    txt(a,50,3,"Xanh dương: chuỗi recipient chính · nét đứt: donor · cam: cây đích.",9.3)
    save(f,"evolution","a1_lineage","DAG đầy đủ của cây tốt nhất A1",[LINEAGE],"Full stored ancestor DAG; vị trí cùng hash vẫn tách theo ID","Nguồn: E2.3 / ANCESTOR_DAGS.json")

def make_all():
    d=load_data(export=False)
    frameworks()
    trees(d)
    routing(d)
    constraints(d)
    operators(d)
    feature_plots(d)
    evolution(d)
    assert len(FIGURES)==36 and len({x["id"] for x in FIGURES})==36
    with (STAGE/"FIGURE_MANIFEST.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(FIGURES[0]))
        writer.writeheader()
        writer.writerows(FIGURES)
    print(f"Exported {len(FIGURES)} figures, each in SVG/PDF/PNG.")
if __name__=="__main__":
    make_all()
