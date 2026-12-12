if __name__ == "__main__":
    raise SystemExit("Retired six-run generator; use ablation_instance9_matrix_parallel/reduced_results.py")
"""Build Stage 1 reports from the methodology text and checked artifact tables."""
import csv
import hashlib
import json
from pathlib import Path
from statistics import correlation
from read_artifacts import STAGE, ROOT, E, E2, E3, E4, E5, FEATURES, RUNS, load_data, readcsv, canonical, expression, artifact_path

def write(path,text):
    file=STAGE/path
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text(text.strip().replace("§","\x60")+"\n",encoding="utf-8",newline="\n")
def csv_export(path,rows):
    with (STAGE/path).open("w",encoding="utf-8-sig",newline="") as handle:
        w=csv.DictWriter(handle,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
def table(cols,rows):
    def text(x): return str(x if x!="" else "—").replace("|","\\|").replace("\n"," ")
    return "| "+" | ".join(cols)+" |\n"+"| "+" | ".join("---" for _ in cols)+" |\n" + "".join("| "+" | ".join(map(text,row))+" |\n" for row in rows)
def display(n): return f"{float(n):,.6g}" if n!="" else "—"
def rel(path): return artifact_path(path).relative_to(ROOT).as_posix()
def form_tree(x):
    f=x["counts"]
    freq=", ".join(f"{k}={f.get(k,0)}" for k in ("D","T","W","S","C","const","+","-","*","/"))
    return f"""### {x['run']} {x['member']}

- SHA-256 §{x['hash']}§, depth {x['depth']}, nodes {x['nodes']}. Tần suất {freq}.
- Train J **{x['train_J']}**, Validation20 J **{x['validation_J'] or '—'}** ({x['validation_receipt'] or 'thiếu receipt hợp lệ'}), Test25 J **{x['test_J'] or '—'}**.
- Biểu thức giữ đúng thứ tự AST, với clip từng nút và pdiv có guard: §{x['expr']}§.
- Nguồn §{x['source']}§ và §{x['train_receipt']}§.

§§§json
{canonical(x['ast'])}
§§§
"""
def ranks(values):
    pairs=sorted((value,i) for i,value in enumerate(values))
    result=[0.0]*len(pairs)
    j=0
    while j<len(pairs):
        k=j+1
        while k<len(pairs) and pairs[k][0]==pairs[j][0]:k+=1
        for _,orig in pairs[j:k]:result[orig]=(j+k+1)/2
        j=k
    return result
def rho(x,y):
    return f"{correlation(ranks(x),ranks(y)):.4f}" if len(set(x))>1 and len(set(y))>1 else "—"
def media(group, figures, prefix):
    return "\n".join(f'- [{r["title"]}]({prefix}{r["svg"]}) ([PDF]({prefix}{r["pdf"]}), [PNG]({prefix}{r["png"]})). {r["scope"]}.' for r in (figures[k] for k in group))
GROUPS=(
    ("overall","fitness_loop","gp_evolution","search_spaces"),
    ("a1_g0_m26","a1_g7_m74","a1_g8_m5","b2_g7_m75","a1_mutation_compare"),
    ("t1_before","t1_candidates","t1_scores","t1_pair_insertion","a1_test25_routes","a1_test25_timeline"),
    ("t1_candidates","t1_pair_insertion","locked_destination"),
    ("capacity","lifo","precedence","dock","locked_destination","a1_test25_timeline"),
    ("t1_pair_insertion","crossover","mutation","a1_mutation_compare"),
    ("terminal_histograms","terminal_boxplots","terminal_magnitude","terminal_correlation","t1_scale_rank"),
    ("operator_calls","crossover_changed","best_j","mean_median_j","unique","depth","nodes","crossover_rejected","a1_lineage"),
)
TASKS=[
 ("Lược đồ tổng quát","Bốn framework có source và SVG/PDF/PNG","Campaign NEW của Instance 9."),
 ("Biểu diễn cá thể GP","Bốn AST, hash, biểu thức, count, J theo receipt và hình mutation","Không điền điểm thiếu receipt phù hợp."),
 ("Biểu diễn lời giải DPDP","Trace T1, 12 ranking, 5 tuyến và timeline Test25","T1 chỉ có tổng 13 rejected. Test25 ghi nhận chờ dock 0 s."),
 ("Routing và sequencing","Mô hình trạng thái/candidate/tie, pseudocode và hình vị trí chèn","EDD và thứ tự visit cũ được giữ."),
 ("Đánh giá một lời giải","Công thức J, tính lại Test25, mô hình constraints và 5 hình riêng","Earliest-start tổng quát ngoài scope builder DPDP."),
 ("Toán tử di chuyển","Pair insertion thật, crossover/mutation có AST và lineage đã đối chiếu","Toán tử thuộc lĩnh vực tương ứng."),
 ("Function/Terminal Set","Ngữ nghĩa, 292 vector, histogram/boxplot/log/heatmap và đổi đơn vị","W hằng trên R001; không có feature rejected."),
 ("Mức độ lai ghép","9 hình evolution, 60 generation rows và 54 replay transitions","Một seed và một mức xác suất crossover."),
]
CONCLUSIONS=r"""## Kết luận khoa học

1. Một cây GP tác động đồng thời lựa chọn xe và thứ tự tương đối của hai visit mới. Grouping, EDD, miền chèn và tính khả thi thuộc heuristic cố định.
2. Trên T1, thay \(C\) bằng \(T\) trong \(T\times C\) làm đảo hạng 29 cặp, winner V_2:3:4 → V_1:1:2. Controlled continuation I001 ép action con rồi tiếp tục cây cha cho J 136.200,10 so với 225.859,54. I002 ép action cha rồi tiếp tục cây con cho J 32.680,38 so với 14.190,62, trên Validation20. Hiệu ứng cục bộ theo từng suffix. §dvrpsim/evolution_analysis_20261201/E2_5/COUNTERFACTUAL_RESULTS.csv§.
3. A1 Test25 giao đủ 34 item với J=72,72. B2 J=14.151,76 và trễ 5.068 s. T1 thuộc Validation20 riêng. Test25 là case study đã quan sát trong nhiều nghiên cứu.
4. 94,40% crossover calls đổi hash ngay sau operator. Số đó không suy ra đổi hành vi hoặc tốt hơn về fitness. Plateau trong 10 generation không xác lập convergence, tăng nodes không tự xác lập bloat chức năng.
5. Đổi thang đo có thể đảo hạng. Ví dụ T1 chỉ chấm offline trên snapshot đã lưu, chưa đo rollout hoặc hiệu quả retraining đổi scale.

## Phạm vi chưa đủ bằng chứng

T1 thiếu nguyên nhân theo từng candidate rejected và không có feature vectors cho chúng. Hình khóa destination cho biết vị trí trước khóa nằm ngoài miền sinh. R001 có W bằng 0 nên không xác định Spearman liên quan W. A1 Test25 lưu đủ 50 visit, không có thời gian chờ dock dương, vì vậy hình dock riêng dùng ví dụ lý thuyết. Validation20 trùng một phần Train75 và không dùng làm held-out cho B2. Hai cây A1 G0/M26 và G7/M74 thiếu Test25 receipt phù hợp. Chưa có đối chứng crossover-rate, multi-seed hoặc retraining đổi thang. Bằng chứng OLD/NEW chỉ bao phủ các case đã đo.

## Giai đoạn 2

1. Chốt evaluator, ngân sách và holdout chưa từng quan sát; định nghĩa development Validation riêng cho Train75.
2. Mở panel trace sang case dock contention dương và nhiều instance. Thu reason theo rejected candidate nếu cần phân tích cơ chế loại.
3. Đăng ký trước đối chứng scale: giây/phút/giờ, km/m, \(C/Q_v\) và chuẩn hóa fit trên Train. Báo rank/tie/guard/clip trên cùng state, rồi thiết kế matched retraining nếu được phép.
4. Đối chứng crossover 0/0,4/0,8 và GP–Random Search, ghép theo seed, G0 và budget. Theo dõi phenotype, chi phí/caching và validity ngoài hash changes.
"""
def build(sections,README):
    d=load_data(export=False)
    figures={r["id"]:r for r in readcsv(STAGE/"FIGURE_MANIFEST.csv")}
    assert len(figures)==36
    def insert(i,text): sections[list(sections)[i-1]]+="\n\n"+text
    insert(2,"\n".join(form_tree(x) for x in d["examples"]))
    state=d["state"];group=state["group"];c=d["candidates"];test=d["test"]
    fs=sorted({v["factory"] for b in state["plans"].values() for v in ([b["current"]] if b["current"] else [])+b["future"]}|{group["pickup"],group["delivery"]})
    a={f:f"F{i+1:02}" for i,f in enumerate(fs)}
    state_tbl=table(["Xe","Pallet đang mang","Current/destination","Future sequence"],[
        (v,sum(state["items"][i]["quantity"] for i in f["carrying"]),
         a[f["current"]["factory"]] if f["current"] else f"đang đi → {a[f['destination']['factory']]} ETA {f['destination']['arrival']}",
         " → ".join(a[x["factory"]] for x in state["plans"][v]["future"])) for v,f in state["fleet"].items()])
    rank_tbl=table(["Candidate",*FEATURES,"Score cha","Rank cha","Score con","Rank con"],[
        [r["id"],*[f"{r[s]:.9g}" for s in FEATURES],f"{r['parent']:.9g}",r["parent_rank"],f"{r['child']:.9g}",r["child_rank"]]
        for r in sorted(c,key=lambda r:r["child_rank"])])
    prepost=table(["Winner","Future trước","p","d","Future sau"],[
        [r["id"]," → ".join(a[x] for x in r["future_before"]),r["p"],r["d"],
         " → ".join(a[x]+(" [P]" if i==r["p"] else " [D]" if i==r["d"] else "") for i,x in enumerate(r["future_after"]))]
         for r in c if r["parent_rank"]==1 or r["child_rank"]==1])
    routes=[]
    for v,origin in sorted(test["origins"].items()):
        seq=[test["lookup"][origin]]+[r["factory_code"]+f' (P{len(r["pickups"])}/D{len(r["deliveries"])})' for r in test["visits"] if r["vehicle"]==v]
        routes.append((v,test["km"][v]," → ".join(seq)))
    route_tbl=table(["Xe","km","Chuỗi gồm nhà máy ban đầu"],routes)
    visit_tbl=table(["Xe","Visit","OD","Departure","Arrival","Service start","Service end","Item nạp","Item dỡ"],[
        [x["vehicle"],x["visit"],x["origin_code"]+"→"+x["factory_code"],
         *[x[y] for y in ("departure","arrival","service_start","finish")],
         ", ".join(x["pickups"]),", ".join(x["deliveries"])] for x in test["visits"]])
    alias_tbl=table(["Mã T1","Factory ID"],[(v,k) for k,v in a.items()])
    test_alias=table(["Mã Test25","Factory ID"],[(v,k) for k,v in test["lookup"].items()])
    insert(3,f"""### Snapshot, candidates và route update ở T1

State SHA-256 §{d["state_hash"]}§. Pickup {a[group["pickup"]]}, delivery {a[group["delivery"]]}. Chỉ số từ 0, delivery index trong route sau pickup. Đã xác minh trial plan hash của cả 12 ứng viên.

{state_tbl}
{alias_tbl}
{rank_tbl}
{prepost}
Pickup theo item 7, 8, 9 và delivery theo 9, 8, 7. Các score và tọa độ terminal làm tròn khi trình bày. Nguồn §{E5}/evidence/T1_FOCAL_STATE.json§, §{E5}/evidence/R001/captured_candidates.jsonl.gz§ và §{E5}/COMMON_STATE_CANDIDATE_SCORES.csv.gz§.

### Lời giải thực hiện của A1 Test25

{route_tbl}
Đủ {len(test["visits"])} visit. Tổng {sum(test["km"].values())} km, {test["tardy"]} giây trễ, J={test["J"]}; tổng chờ dock {sum(r["wait"] for r in test["visits"])} s. P/D là item nạp/dỡ. Hai hệ mã T1 và Test25 độc lập.

{test_alias}
Chuỗi event chi tiết theo giây từ đầu ngày mô phỏng:

{visit_tbl}
Nguồn §{rel(test['trace'])}§ và §{rel(test['trace'].with_name('result.json'))}§. Đối chiếu từng leg bằng ma trận OD, item pickup/delivery cùng xe, đúng factory và ngày release/deadline trong input.""")
    p1,p2,child,att=d["cross"]
    path=lambda x:".".join(map(str,x))
    insert(6,f"""### Hai event có lineage thật

- A1 {p1['member']} recipient path §{path(att['recipient_path'])}§ nhận donor subtree tại {p2['member']} path §{path(att['donor_path'])}§, cho {child['member']} ở attempt {att['attempt_index']} hợp lệ. Recipient §{p1['expr']}§, donor §{p2['expr']}§, offspring §{child['expr']}§. SHA-256 của con §{child['hash']}§.
- A1 G7/M74→G8/M5 mutation-only tại §0.0.1§ thay C bằng T. Không đổi nhánh phải của root, depth 5 và 23 nodes ở cả hai cây.

Nguồn §{E3}/OPERATOR_ATTEMPTS.jsonl.gz§, §{E3}/RECONSTRUCTED_LINEAGE.csv§ và các AST gốc.""")
    r=d["stats"]
    st_tbl=table(["Terminal","N","Min","Max","Mean","Median","SD","P1","P5","P95","P99","% zero","% NaN","% Inf"],[
        [k["symbol"],k["N"],*[display(k[x]) for x in ("minimum","maximum","mean","median","population_sd","p01","p05","p95","p99")], *[f"{100*k[x]:.2f}%" for x in ("zero_fraction","nan_fraction","inf_fraction")]] for k in r])
    cols={k:[row[k] for row in d["raw_features"]] for k in FEATURES}
    rho_tbl=table(["Spearman",*FEATURES],[[k,*[rho(cols[k],cols[q]) for q in FEATURES]] for k in FEATURES])
    change=table(["Candidate","Score giây","Score giờ","Hạng giây","Hạng giờ"],[
        (r["id"],r["child"],r["hours"],r["child_rank"],r["hours_rank"]) for r in c if r["child_rank"]==1 or r["hours_rank"]==1 or r["parent_rank"]==1])
    insert(7,f"""### Phân bố trên dữ liệu thật

Ở T1, §V_1:1:2§ có (3 km, 0 s, 0 xe·s, 7.599 s, 11,25 pallet) và §V_2:3:4§ có (0,8 km, 6.657 s, 0 xe·s, −1.821 s, 0 pallet). R001 có 21 group, 561 examined, 292 feasible vectors, 269 rejected. Thống kê trên feasible, SD mẫu số N, phân vị nội suy tại (N−1)p. Zero so chính xác, NaN và Inf được đếm riêng. Spearman dùng cùng hàng candidate và tied average ranks. W hằng 0 nên tương quan không xác định.

{st_tbl}
{rho_tbl}
Đổi T/W/S sang giờ, giữ tập candidate T1:

{change}
Nguồn §{E5}/evidence/R001/captured_candidates.jsonl.gz§ và §{E5}/COMMON_STATE_CANDIDATE_SCORES.csv.gz§.""")
    evol=[]
    for run in RUNS:
        gs=[x for x in d["evolution"] if x["run"]==run];a0,b=gs[0],gs[-1]
        evol.append([run,a0["train_orders"],f"{display(a0['best_J'])} → {display(b['best_J'])}",f"{display(a0['mean_J'])} → {display(b['mean_J'])}",f"{display(a0['median_J'])} → {display(b['median_J'])}",min(int(x["unique_genotype_count"]) for x in gs),b["unique_genotype_count"],a0["mean_nodes"],b["mean_nodes"],max(int(x["max_nodes"]) for x in gs)])
    op_tbl=table(["Run","Operator","Calls","Accepted","Changed","Unchanged","Attempts","Reject","Reject depth","Reject nodes","Fallback"],[
        [r["run"],r["operator"],*[r[k] for k in ("call_or_event_count","accepted_count","accepted_change_count","unchanged_genotype_count","attempts","rejected_attempts","depth_rejection_count","nodes_rejection_count","fallback_count")]]
        for r in d["ops"] if r["operator"] in ("crossover","mutation")])
    insert(8,op_tbl+"\n"+table(["Run","Train đơn","Best G0→G9","Mean G0→G9","Median G0→G9","Unique min","Unique G9","Mean nodes G0","Mean nodes G9","Max nodes"],evol))
    task_rows=[dict(task=i,description=t,status="COMPLETED",evidence=e,scope=l) for i,(t,e,l) in enumerate(TASKS,1)]
    csv_export("TASK_COMPLETION.csv",task_rows)
    tasks=table(["#","Nhiệm vụ","Trạng thái","Bằng chứng","Giới hạn"],[r.values() for r in task_rows])
    figs=table(["Hình","Ý nghĩa","Nguồn","PDF"],[[r["id"],r["title"]+". "+r["scope"],r["source_data"],f'[{r["id"]}]({r["pdf"]})'] for r in figures.values()])
    ordered=[]
    for (k,b),grp in zip(sections.items(),GROUPS):
        write(f"methodology/{k}.md",b+"\n\n## Hình minh họa\n\n"+media(grp,figures,"../"))
        ordered.append(b+"\n\n**Hình tương ứng**\n\n"+media(grp,figures,""))
    main="\n\n".join(ordered)
    header="""Phạm vi là phương pháp GP–DPDP Instance 9 và evaluator NEW ghim trong campaign. NEW = §ablation_instance9_e1/e0_isolated/NEW/§. E2_n là thư mục tương ứng dưới §dvrpsim/evolution_analysis_20261201/§. Giai đoạn này đọc source và artifact, tái tính số liệu trên dữ liệu lưu sẵn và dựng hình. Không thực hiện training, simulator rollout, commit hoặc push.

"""
    write("STAGE1_REPORT.md","# GP–DPDP · Phương pháp và biểu diễn thuật toán · Giai đoạn 1\n\n"+header+main+"\n\n"+CONCLUSIONS+"\n\n## Nghiệm thu\n\n"+tasks)
    write("AI_HANDOVER_STAGE1.md","# GP–DPDP · Bàn giao độc lập Giai đoạn 1\n\n"+header+
        "Mô hình, AST, trace và các kết quả cần cho một bài báo hoặc slide xuất hiện trực tiếp dưới đây. Các đường dẫn định danh provenance.\n\n"+
        CONCLUSIONS+"\n\n"+main+"\n\n## Danh mục hình\n\n"+figs+"\n## Nghiệm thu\n\n"+tasks)
    write("README.md",README)
    latex_registry(figures,d)
    write_evidence(d)
    print("Built eight sections, two reports and reusable figure registry.")

def latex_registry(figures,d):
    def esc(s): return s.replace("_",r"\_").replace("&",r"\&").replace("%",r"\%").replace("#",r"\#")
    registry=r"""% Register 36 figure IDs. Requires graphicx.
\providecommand{\GPDPDPFigureRoot}{.}
\newcommand{\GPDPDPFigureRegister}[3]{%
  \expandafter\def\csname GPDPDPpath@#1\endcsname{#2}%
  \expandafter\def\csname GPDPDPcaption@#1\endcsname{#3}}
\newcommand{\GPDPDPfigure}[2][.72\textheight]{%
  \includegraphics[width=\linewidth,height=#1,keepaspectratio]{\GPDPDPFigureRoot/\csname GPDPDPpath@#2\endcsname}}
\newcommand{\GPDPDPfigurecaption}[1]{\csname GPDPDPcaption@#1\endcsname}
"""
    for r in figures.values():
        registry+="\\GPDPDPFigureRegister{"+r["id"]+"}{"+r["pdf"]+"}{"+esc(r["title"])+"}\n"
    write("latex/figure_references.tex",registry)
    examples=r"""% Each AST is split into subtrees without commuting or merging operators.
% Use with \GPDPDPFunctionSet. Functions add, sub, mul and pdiv retain per-node clipping.
"""
    names=("GZero","Parent","Selected","BTwo")
    ops={"+":"add","-":"sub","*":"mul","/":"pdiv"}
    for model,name in zip(d["examples"],names):
        ast=model["ast"]; left,right=ast["args"]
        parts=[f'f_\\tau(x)&=\\operatorname{{{ops[ast["op"]]}}}(u_1,u_2)']
        env={"0":"u_1","1":"u_2","00":"u_{11}","01":"u_{12}","10":"u_{21}","11":"u_{22}"}
        for key,u in (("0",left),("1",right)):
            if "op" not in u:
                parts.append(f'{env[key]}&={expression(u,True)}')
                continue
            parts.append(f'{env[key]}&=\\operatorname{{{ops[u["op"]]}}}({env[key+"0"]},{env[key+"1"]})')
            parts.extend(f'{env[key+str(i)]}&={expression(child,True)}' for i,child in enumerate(u["args"]))
        examples+="\\newcommand{\\GPDPDPTree"+name+"}{%\n\\[\\begin{aligned}\n "+" \\\\\n ".join(parts)+"\n\\end{aligned}\\]}\n"
    write("latex/examples.tex",examples)

def write_evidence(d):
    original=readcsv("research_audit_20261203/SOURCE_EVIDENCE.csv")
    fields=list(original[0])
    for row in original:
        folder=ROOT/row[fields[3]]
        assert folder.is_file()
        assert hashlib.sha256(folder.read_bytes()).hexdigest()==row[fields[7]]
    test=d["test"]
    entries=[
        (E5/"evidence/T1_FOCAL_STATE.json","state; state_sha256","T1 state, vehicle, due, load, routes"),
        (E5/"COMMON_STATE_CANDIDATE_SCORES.csv.gz","T1/V001/group 1","Score và 12 trial plan hashes"),
        (E5/"evidence/R001/captured_candidates.jsonl.gz","21 groups","Raw feature vectors và reject counts"),
        (E3/"OPERATOR_ATTEMPTS.jsonl.gz","A1 G1/M1, A1 G8/M5","Path và accepted attempts"),
        (E3/"lineage_graphs/ANCESTOR_DAGS.json","A1","48 vị trí và 53 cạnh"),
        (E2/"GENERATION_METRICS.csv","60 rows","Best/mean/median, diversity và size"),
        (E2/"ALL_MEMBERS.csv","6000 rows","AST counts, fitness, provenance"),
        (E4/"VALIDATION_RESULTS.csv","validation_J","Receipt NEW Validation20"),
        (test["trace"],"simulation.log","50 visits Test25 và timeline"),
        (test["trace"].with_name("result.json"),"score","J, distance và tardiness Test25"),
        (test["trace"].with_name("manifest.json"),"input_paths.routes","Nguồn OD từng leg"),
    ]
    for x in d["examples"]:
        entries.extend([(x["source"],x["run"]+" "+x["member"],"AST gốc"),(x["train_receipt"],"J,valid","Train receipt")])
        if x["validation_source"]: entries.append((x["validation_source"],x["validation_receipt"],"Validation receipt"))
    for i,(path,slot,claim) in enumerate(entries,1):
        path=rel(path)
        row=[f"ST1-{i:02}","Stage 1",claim,path,slot,"","",hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),"Artifact hiện có, chỉ đọc"]
        original.append(dict(zip(fields,row)))
    csv_export("SOURCE_EVIDENCE.csv",original)

SECTIONS = json.loads("{\"01_overall_framework\":\"# 1. Khung phương pháp\\n\\nNghiên cứu xét dynamic pickup and delivery problem (DPDP) với đơn xuất hiện theo thời gian, đội xe đồng nhất, ràng buộc LIFO và số cổng dock hữu hạn. Mục tiêu là tìm một luật ưu tiên có thể áp dụng lặp lại ở mỗi decision epoch. Genetic Programming (GP) tìm cây biểu thức của luật đó. Bộ sinh candidate và simulator chuyển hệ quả của luật thành tuyến đường thực hiện và giá trị mục tiêu.\\n\\n**Training.** Pipeline Instance 9 khóa dữ liệu, fleet, mạng OD và evaluator NEW. Train55 gồm 55 đơn/91 item, development Validation20 gồm 20 đơn/50 item và Test25 gồm 25 đơn/34 item. Chia theo release span với ranh giới \\\\([578,52005.20)\\\\), \\\\([52005.20,69147.60)\\\\), \\\\([69147.60,86290]\\\\) giây cho ba phần lịch sử. Train75 gộp hai phần đầu, không có Validation20 held-out. A1/B1/C1 dùng Train55, A2/B2/C2 dùng Train75, cả ma trận chọn theo Train. Mỗi rollout khởi tạo trạng thái đội xe riêng. G0 có 100 AST theo ramped Full/Grow, target depth 2, 3, 4, cùng ordered G0 dùng cho các cấu hình. Đánh giá G0 đến G9 rồi khóa best valid unique tree trên toàn quá trình theo khóa (Train J, nodes, canonical AST).\\n\\n**Testing/deployment.** Một AST đã khóa giữ nguyên trong rollout. Trong nghiên cứu, Test25 lấy một J sau khi mọi item được giao và audit PASS. Khi triển khai cơ chế quyết định, chỉ cần layer policy và simulator/executor của decision loop. Việc học và chọn cây diễn ra trước khi truy cập Test. Test25 lưu hiện tại là dữ liệu chẩn đoán đã được quan sát.\\n\\nỞ mức epoch, hệ thống quan sát trạng thái, xử lý lần lượt các nhóm eligible, chỉ chấm candidate khả thi, công bố kế hoạch, sau đó để simulator thực hiện travel/dock/service. Ở mức generation, fitness từ từng rollout đưa vào selection, elitism, crossover và mutation. Crossover và mutation là hai phép thử lần lượt trên cùng slot; con của crossover trở thành đầu vào của mutation nếu phép thử sau thành công. Ba vòng điều khiển có phạm vi khác nhau gồm nhóm trong epoch, các epoch trong rollout, và các generation của trainer.\\n\\nNguồn runtime §NEW/gp_dpdp_100_pop100_train75_runner.py:215–289,697–785,863–1068§, §NEW/gp_dpdp_100_feasibility.py:122–154,205–235,495–563,601–728§ và §ablation_instance9_matrix_parallel/SOURCE_RUNTIME_IDENTITY.json§.\",\"02_gp_representation\":\"# 2. Biểu diễn cá thể GP\\n\\nMột cá thể chứa **một** cây biểu thức có thứ tự. Root là một node tại độ sâu 0. Function node có arity 2 và hai con theo thứ tự trái/phải. Terminal feature hoặc constant có arity 0. Subtree tại path \\\\(p=(b_1,\\\\dots,b_k)\\\\) gồm node nhận được khi đi từ root theo \\\\(b_i\\\\in\\\\{0,1\\\\}\\\\) và mọi hậu duệ. Depth đo số cạnh tới lá xa nhất, \\\\(n(T)=1+\\\\sum n(T_i)\\\\). Một leaf có \\\\(d=0,n=1\\\\).\\n\\nGrammar của không gian cây:\\n\\\\[\\n T ::= X_j \\\\;|\\\\; c \\\\;|\\\\; (T_1+T_2)\\\\;|\\\\;(T_1-T_2)\\\\;|\\\\;(T_1*T_2)\\\\;|\\\\;\\\\operatorname{pdiv}(T_1,T_2),\\n \\\\quad X_j\\\\in\\\\{D,T,W,S,C\\\\}.\\n\\\\]\\nTrong grammar trên \\\\(T\\\\) ở vế trái chỉ AST, còn ký hiệu terminal \\\\(T\\\\) trong vector chỉ delta tardiness. Một AST hợp lệ khi schema node, arity, feature name, finite const và cap đều hợp lệ. Root depth và node count được kiểm lại khi lưu/nạp. Các cap run là A1/A2 \\\\(5/63\\\\), B1/B2 \\\\(8/63\\\\), C1/C2 \\\\(8/\\\\mathrm{None}\\\\). Thư viện NEW mặc định \\\\(4/31\\\\), hard depth 8, max_nodes nếu bật thuộc 1–63. Không thêm cap nodes ở \\\\(d=8\\\\) vẫn cho tối đa 511 nodes với cây nhị phân đầy đủ.\\n\\nLá ERC chọn trong 20% lần cần sinh leaf, bằng §round(uniform(-2,2),3)§. 80% chọn đều một trong năm feature. Constant deserialize hợp lệ có kiểu int/float, loại bool, hữu hạn, trị tuyệt đối không quá \\\\(10^{12}\\\\). Full sinh đủ tới target. Grow có xác suất dừng 0,35 tại node còn budget. Initializer Pop100 thử đến khi depth thực khớp target, tối đa 100 lần rồi fallback Full, ghi method counts và duplicate metadata. Hash SHA-256 tính trên JSON AST canonical, không đánh đồng hai biểu thức tương đương đại số.\\n\\nĐặt \\\\(K(a)=\\\\operatorname{clip}_{[-10^{12},10^{12}]}(a)\\\\) chỉ trên số hữu hạn, reject nonfinite. \\\\(F_{\\\\ell}(x)=K(\\\\mathrm{float}(x_j))\\\\) hoặc \\\\(K(c)\\\\). Với \\\\(a=F_{T_L}(x), b=F_{T_R}(x)\\\\), đánh giá node theo bảng Function Set ở mục 7. Priority score \\\\(f_T(x)=F_{\\\\mathrm{root}}(x)\\\\), một scalar; càng nhỏ càng ưu tiên. Biểu thức các cây mẫu dưới đây giữ toàn bộ thứ tự AST. Mỗi toán tử trong biểu thức thực hiện clip tại nút của chính nó. §pdiv(a,b)§ giữ guard, không khai triển hay hợp nhất các phép cộng/nhân.\\n\\nNguồn §NEW/dpdp_gp.py:13–17,29–135,138–191§, §NEW/gp_dpdp_100_feasibility.py:122–154§, §NEW/gp_dpdp_100_pop100_train75_runner.py:466–505§.\",\"03_solution_representation\":\"# 3. Từ cá thể GP đến lời giải DPDP\\n\\n| Khái niệm | Đối tượng và miền áp dụng |\\n|---|---|\\n| GP individual | AST có metadata và SHA-256, dùng chung qua các epoch của một rollout |\\n| Priority rule | Hàm vô hướng \\\\(f_T:\\\\mathbb R^5\\\\to\\\\mathbb R\\\\) trên vector feature của một candidate khả thi, với guard số học |\\n| Dispatching decision | Tại một group trong epoch, chọn một bộ \\\\((v,p,d)\\\\) khả thi hoặc giữ pending nếu tập rỗng. Raw decision áp dụng cuối epoch sau khi xét các nhóm |\\n| Complete DPDP solution | Chuỗi visit đã thực hiện của cả fleet, thời điểm travel/queue/service và phân công item trên cả rollout |\\n\\nSnapshot T1 của E2.5 có năm xe capacity 15 pallet và nhóm 1 thuộc đơn §1648150066§. Release 60.495 s (16:48:15), due 74.895 s (20:48:15), decision 60.600 s (16:50). Group có item §-7§, §-8§, §-9§, mỗi item một pallet. Forecast trước chèn là 63,8 km, 0 s tardiness, 0 xe·s dock wait. Candidate census là 25 lý thuyết, 13 rejected, 12 feasible. Trace group cho biết số rejected, không cấp vector score của các ứng viên bị loại hoặc ánh xạ nguyên nhân cho từng khóa rejected. Cây G8/M5 chọn §V_1:1:2§ có \\\\((D,T,W,S,C)=(3,0,0,7599,11.25)\\\\) và score −5.076,989. Parent G7/M74 chọn §V_2:3:4§ trên cùng state. So sánh này đo một lựa chọn khi giữ nguyên candidate set.\\n\\nTest25 của A1 là **rollout khác** với T1. Tuyến Test25 dưới đây là chuỗi thực hiện từ §simulation.log§, gồm chuyển động phát sinh và visit có thể ở cùng factory. Khoảng chờ dock là từ arrival đến service start; service là từ service start đến finish. Ký hiệu P/D trong hình tuyến cho số item nạp/dỡ. Tệp data giữ item ID, OD và thời điểm chính xác.\",\"04_routing_sequencing\":\"# 4. Routing và sequencing\\n\\nGọi \\\\(\\\\mathcal V\\\\) là đội xe theo ID chuỗi, \\\\(\\\\mathcal O_t=\\\\{o:r_o\\\\le t\\\\}\\\\) là các đơn đã release và \\\\(\\\\mathcal G_t\\\\) là danh sách nhóm canonical từ tập này. Một nhóm \\\\(g=(I_g,P_g,D_g,e_g,r_g)\\\\) mang item IDs, pickup/delivery factory, due và release. Trạng thái \\\\(s_t=(t,\\\\mathcal O_t,\\\\mathcal V,Q,A,H)\\\\) gồm future routes \\\\(Q=(Q_v)_v\\\\), admitted items \\\\(A\\\\), và current visit, tải, khóa destination/ETA, dock và mạng OD ký hiệu gộp \\\\(H\\\\). Current visit tồn tại ngoài \\\\(Q_v\\\\).\\n\\nCác nhóm được sắp theo earliest due date (EDD), hòa theo release rồi original ID. Trong mỗi đơn gốc, item sort theo quantity giảm dần, hòa theo item ID, rồi next-fit theo capacity fleet đồng nhất. Mỗi group đã admitted toàn bộ được bỏ qua; giao của group với \\\\(A\\\\) khác rỗng nhưng chưa đủ là lỗi. Pickup dùng danh sách item gốc của nhóm, delivery đảo ngược danh sách. Mỗi hành động thử hai visit riêng, kể cả khi trùng factory.\\n\\nVới \\\\(m_v=|Q_v|\\\\), \\\\(s_v=1\\\\) khi có announced destination, ngược lại 0. Miền \\\\(p\\\\in\\\\{s_v,\\\\ldots,m_v\\\\}\\\\) và \\\\(d\\\\in\\\\{p+1,\\\\ldots,m_v+1\\\\}\\\\), chỉ số từ 0, \\\\(d\\\\) đo sau khi chèn pickup. Số vị trí lý thuyết của xe:\\n\\\\[\\n n_v(g)=\\\\sum_{p=s_v}^{m_v}(m_v+1-p)\\n       =\\\\frac{(m_v-s_v+1)(m_v-s_v+2)}{2}.\\n\\\\]\\nTập khả thi \\\\(\\\\mathcal F_g(s_t)=\\\\{(v,p,d): (v,p,d)\\\\in\\\\bigcup_{v\\\\in\\\\mathcal V}\\\\{v\\\\}\\\\times\\\\mathcal I_v,\\\\;\\\\operatorname{Valid}(\\\\operatorname{Insert}(Q,g,v,p,d),A\\\\cup I_g,H)\\\\}\\\\), với \\\\(\\\\mathcal I_v\\\\) chỉ gồm cặp chỉ số nói trên (phụ thuộc \\\\(p\\\\)). Chọn\\n\\\\[\\n a^*=\\\\operatorname*{arg\\\\,min}_{(v,p,d)\\\\in\\\\mathcal F_g(s_t)}\\n       \\\\big(f_T(x(v,p,d)),\\\\ \\\\mathrm{ID}(v),\\\\ p,\\\\ d\\\\big).\\n\\\\]\\nSo lexicographic đúng score float, chuỗi ID và số nguyên. Không có epsilon tie. Mỗi winner cập nhật \\\\(Q,A\\\\) và baseline forecast cho nhóm sau. Tập rỗng defer, không tạo action tự nguyện bỏ đơn.\\n\\nRouting ở đây gồm gán nhóm vào phương tiện; sequencing gồm vị trí tương đối của pickup/delivery mới trong route. Một score \\\\(f_T\\\\) định hướng đồng thời cả hai. EDD, next-fit, OD, enumeration, LIFO và publication là cố định. Cây không sắp lại thứ tự các visit cũ hoặc chọn factory cho item. Độ phức tạp đếm chỉ số là \\\\(O(\\\\sum_v m_v^2+|\\\\mathcal V|)\\\\) cho mỗi nhóm. Chi phí thực gồm sao chép route, feasibility whole-fleet, forecast heap và đọc cả cây \\\\(O(n(T))\\\\) trên từng feasible candidate. Số cặp không phải độ phức tạp của toàn rollout.\\n\\n~~~text\\nroute_epoch(model, tree):\\n  state ← observe(model orders actually released, fleet, current, future, dock)\\n  plans, admitted ← state.plans, items_in_plans_or_onboard_or_delivered\\n  require valid(plans, admitted)\\n  before ← forecast_metrics(plans, admitted)\\n  for g in EDD_release_ID(next_fit_groups(state.orders)):\\n    if g ⊆ admitted: continue\\n    require g ∩ admitted = ∅\\n    best ← none\\n    for v in sorted vehicle IDs:\\n      for p in mutable_pickup_positions(v):\\n        for d after p in route with pickup:\\n          trial ← insert_pair(plans, v, p, d, pickup(g), reversed_delivery(g))\\n          if trial fails at fixed prefix before delivery on v:\\n            count this failure and account for later d with same failing prefix\\n            break\\n          if trial infeasible: continue\\n          after ← forecast_metrics(trial, admitted ∪ g)\\n          x ← terminals(before, after, trial, g, v)\\n          best ← minimum by (tree(x), v, p, d)\\n    if best exists:\\n      plans, before, admitted ← best.plan, best.metrics, admitted ∪ g\\n    else: keep g pending for the next epoch\\n  require valid(plans, admitted)\\n  return final future visits and newly accepted item statuses\\n~~~\\n\\nNguồn §NEW/dpdp_insertion.py:37–67,85–204,245–420§, §NEW/dpdp_feasibility.py:98–277§ và §NEW/run_dpdp_insertion.py:80–94,153–205§.\",\"05_fitness_evaluation\":\"# 5. Đánh giá lời giải và tính khả thi\\n\\nCandidate forecast tạo \\\\(\\\\widehat D,\\\\widehat L,\\\\widehat W\\\\) trên plan trước và plan thử cùng snapshot, dùng FCFS dock predictor. Score \\\\(f_T(x)\\\\) chỉ so candidate trong một group. Realized J sử dụng toàn bộ leg và arrival thật sau khi simulator hoàn tất. Fitness của các run A1–C2 là raw Train J của rollout hợp lệ, xếp tăng dần. Tree size và canonical AST phá hòa khi xếp population, không cộng vào J.\\n\\nVới \\\\(L_v\\\\) là các leg đã thực hiện của xe \\\\(v\\\\), \\\\(k(a,b)\\\\) là khoảng cách od theo km, \\\\(D_{\\\\rm real}=\\\\sum_v\\\\sum_{(a,b)\\\\in L_v}k(a,b)\\\\), leg cùng nhà máy bằng 0. Mẫu số \\\\(N\\\\) là toàn đội trong vehicle CSV, kể cả xe không di chuyển. Với \\\\(o\\\\) là đơn gốc và \\\\(I_o\\\\) là toàn bộ item của đơn:\\n\\\\[\\n C_o=\\\\max_{i\\\\in I_o}t_i^{\\\\mathrm{arrival,delivery}},\\\\qquad\\n L_o=\\\\max(0,C_o-e_o),\\\\qquad\\n J=\\\\frac{D_{\\\\rm real}}{N}+\\\\frac{10000}{3600}\\\\sum_o L_o.\\n\\\\]\\nĐơn vị thành phần khoảng cách là km bình quân; phần trễ nhân 10.000 cho mỗi giờ trễ cộng trên đơn gốc. Arrival lấy thời điểm đến nhà máy giao, trước queue/service. Thời điểm đã giao vẫn phải xuất hiện hợp lệ trong log và tất cả item phải hoàn tất.\\n\\n| Thành phần | Mô hình và loại |\\n|---|---|\\n| Capacity | \\\\(0\\\\le \\\\sum_{i\\\\in\\\\mathrm{stack}_{v,k}} q_i\\\\le Q_v\\\\) kiểm tại initial và sau từng thao tác. Capacity homogenous và dương. Hard |\\n| Pickup–delivery và same vehicle | Mỗi item được pickup trước delivery, đúng factory và đúng xe, không lặp, route kết thúc hết hàng. Hard |\\n| LIFO | Với delivery của \\\\(i\\\\), top stack tại thời điểm thao tác phải là \\\\(i\\\\); dỡ trước nạp trong cùng visit. Hard |\\n| Dock | Số xe đang giữ cổng tại factory \\\\(f\\\\) không vượt \\\\(b_f\\\\). Forecast xếp arrival và cổng rảnh bằng heap. Thời gian chờ \\\\(\\\\max(0,start-arrival)\\\\). Hard resource |\\n| Service | \\\\(service=1800+240\\\\sum_{i\\\\in drop}q_i+240\\\\sum_{i\\\\in pick}q_i\\\\) s mỗi visit. Cổng giữ trong toàn bộ service. Hard timing |\\n| Travel | \\\\(\\\\mathrm{arrival}_{k+1}=\\\\mathrm{departure}_{k}+\\\\tau(f_k,f_{k+1})\\\\) với OD time ở giây. Cùng factory bằng 0. Hard timing |\\n| Release | Policy chỉ thấy item sau release; builder dựng provider event, quyết định theo slot 600 giây. Hard |\\n| Commitment | Current visit không sửa; destination/ETA giữ khi đã công bố và phần việc physical committed phải còn trên plan. Hard |\\n| Delivery deadline | \\\\(e_o\\\\) dùng tính tardiness, cho phép giao trễ và cộng vào J. Soft |\\n\\nKhông đưa earliest-start/service windows tổng quát của lớp Visit/Vehicle vào constraints mặc định của benchmark này. Builder case DPDP không gán các bound đó cho nhóm. Independent scoring đọc lại log và input để kiểm OD, pickup/delivery, completion và J. Independent feasibility audit đọc plan/commitments và trace. Cả completeness, audit, counts và score match phải PASS. Numeric/feasibility lỗi, timeout hoặc thiếu item dẫn tới J null và loại khỏi parent/selection pool; không chèn một J penalty giả. Cache dùng hash AST trong namespace split/protocol/evaluator có kiểm provenance. Duplicate slots vẫn tồn tại trong population, cache không phải replicate. Parallel monitoring retry là nhánh lỗi thủ tục riêng.\\n\\n**Ví dụ.** A1 Test25: \\\\(J=363.6/5+10000(0/3600)=72.72\\\\). B2 Test25: \\\\(J=369.9/5+10000(5068/3600)\\\\approx14\\\\,151.757778\\\\). Thành phần distance lần lượt 72,72 và 73,98; phần trễ B2 là khoảng 14.077,78. Kết luận này áp dụng cho hai kết quả đã chấm với split tương ứng.\\n\\nNguồn §NEW/verify_dpdp_score.py:83–201§, §NEW/dpdp_feasibility.py:119–277§, §NEW/dpdp_schedule.py:12–87§, §NEW/dpdp_contract.py:44–158§, §NEW/run_dpdp_insertion.py:398–454§, §NEW/gp_dpdp_100_feasibility.py:495–563,601–728§.\",\"06_move_operators\":\"# 6. Toán tử trên tuyến và trên cây\\n\\n**Pair insertion.** Input là \\\\((Q,g,v,p,d)\\\\) với nhóm pending, đúng mutable suffix và \\\\(p<d\\\\) theo route sau pickup. Output là bản sao plan thay riêng \\\\(Q_v\\\\) bằng\\n\\\\[\\n Q_v[0:p]\\\\circ[P_g]\\\\circ Q_v[p:d-1]\\\\circ[D_g]\\\\circ Q_v[d-1:m_v].\\n\\\\]\\nGiữ thứ tự tương đối của mọi visit sẵn có; khóa prefix và ETA, có visit pickup và delivery riêng. Validity đi trước forecast và ranking. Trong NEW, nếu với cùng \\\\(p\\\\), validation báo một vi phạm capacity/LIFO ở cùng xe tại future index \\\\(i<d\\\\), mọi phép dời \\\\(d\\\\) về sau vẫn có prefix vi phạm đó. Lỗi tại chính \\\\(d\\\\) không đủ để prune. Công thức số cặp và chi phí xét toàn đội đã nêu ở mục 4. Không gian mà policy tiếp cận được hẹp hơn toàn bộ DPDP route space vì giữ thứ tự, grouping và assignment cũ; nhóm được xét greedily. Pair insertion được thực hiện khi rollout, độc lập với phép thay subtree khi training. Swap, relocate, exchange và 2-opt không nằm trong policy GP hiện tại.\\n\\n**Evolutionary operators.** Population được sắp \\\\((J,n,\\\\mathrm{canon})\\\\), chỉ valid. Tournament lấy 3 vị trí có hoàn lại, chọn min khóa. Elite sao chép 1 cá thể tốt nhất. Với offspring, rút \\\\(u_c\\\\), nếu \\\\(u_c<0.8\\\\) chọn donor bằng tournament riêng rồi lấy path rải đều trên node của mỗi AST, gồm root, để thay subtree recipient bằng donor. Với \\\\(u_m<0.3\\\\) rút sau crossover, chọn path trên cây đầu vào của mutation, thay bằng Grow subtree với target không quá \\\\(\\\\min(2,d_\\\\max-\\\\mathrm{len}(p))\\\\). Mỗi operator thử tối đa 10 lần, validate depth/node và schema sau thay; fallback về cây đầu vào của operator khi hết attempt. Copy parent1 khi cả hai phép thử false là reproduction. Accepted attempt có thể giữ nguyên hash; giữ duplicate population positions, cache theo context và hash. Dừng sau G9, không áp early stopping dựa trên J.\\n\\nNguồn §NEW/dpdp_insertion.py:254–311,325–420§, §NEW/dpdp_gp.py:186–272§ và §NEW/gp_dpdp_100_pop100_runner.py:609–667§.\",\"07_function_terminal_analysis\":\"# 7. Function Set, Terminal Set và đơn vị\\n\\n| Function | Arity | Kết quả từ hai con \\\\(a,b\\\\) hữu hạn | Ý nghĩa số học và thang đo |\\n|---|---:|---|---|\\n| Addition | 2 | \\\\(K(a+b)\\\\) | Độ lớn hai thành phần trực tiếp đổi trade-off khi scale riêng |\\n| Subtraction | 2 | \\\\(K(a-b)\\\\) | Nhạy dấu, độ lớn và cancellation; đổi đơn vị riêng có thể đảo hạng |\\n| Multiplication | 2 | \\\\(K(ab)\\\\) | Hệ số scale nhân nhau, đổi cả đơn vị dẫn xuất hoặc dấu, dễ chạm clip |\\n| Protected division | 2 | \\\\(a\\\\) nếu \\\\(|b|\\\\le10^{-9}\\\\), ngược lại \\\\(K(a/b)\\\\) | Mẫu nhỏ chọn nhánh guard, khi đổi scale có thể chuyển nhánh; không triệt tiêu tùy ý |\\n\\nKhông gán ý nghĩa vật lý đồng nhất cho mọi expression. Cộng km với giây hoặc pallet chỉ hợp lệ ở tầng scalar computation, không phải phép cộng các đại lượng đồng thứ nguyên. Constant/ERC không tự đổi theo đơn vị. Clip tại feature và từng phép toán giới hạn biên độ, có thể tạo tie và làm mất tương đương đại số. Hai protected operands có cùng numerical biểu thức trên một miền không bảo đảm cùng trên miền có guard khác.\\n\\n| Ký hiệu và terminal | Công thức tại snapshot | Đơn vị, đối tượng và miền | Vai trò, liên hệ với J và hạn chế |\\n|---|---|---|---|\\n| \\\\(D\\\\), §delta_distance_km§ | \\\\(\\\\widehat D_{\\\\rm after}-\\\\widehat D_{\\\\rm before}\\\\), tổng OD leg còn lại trên mọi xe | km, toàn fleet. Có thể 0 hoặc âm/dương, phụ thuộc mạng và tại gần 0 có sai số float | Gợi ý chi phí biên routing. Dự báo không chia số xe, không bằng realized average distance. Không biết tác động qua future orders |\\n| \\\\(T\\\\), §delta_tardiness_seconds§ | \\\\(\\\\sum_o[\\\\widehat C_o-e_o]^+_{\\\\rm after}-\\\\sum_o[\\\\widehat C_o-e_o]^+_{\\\\rm before}\\\\), mỗi vế trên admitted set tương ứng | giây, mọi đơn gốc và xe. Có thể 0, âm hoặc dương theo dự báo lịch | Cùng loại đại lượng trễ của J nhưng khác scope và là delta không trọng số 10.000/3.600 |\\n| \\\\(W\\\\), §delta_waiting_seconds§ | \\\\(\\\\sum_{v,k}(\\\\widehat{start}-\\\\widehat{arrival})_{\\\\rm after}-\\\\sum_{v,k}(\\\\widehat{start}-\\\\widehat{arrival})_{\\\\rm before}\\\\) | xe·giây, dock queues toàn fleet; âm, 0 hoặc dương | Tác động gián tiếp đến arrival sau, J không có hạng W riêng. W bằng 0 trong R001 không cho phép bỏ feature |\\n| \\\\(S\\\\), §new_order_slack_seconds§ | \\\\(e_{o(g)}-\\\\max_{i\\\\in I_{o(g)}\\\\cap(A\\\\cup I_g)}\\\\widehat{arrival}_i^{delivery}\\\\) | giây, đơn gốc của group, gồm các item đã admitted trước và group thử. Âm khi dự báo muộn, 0 đúng hạn | Đo độ dư trước deadline của phần đơn đã được nhận, không giả định tất cả nhóm tương lai. Có quan hệ với T nhưng T gộp mọi đơn và là delta |\\n| \\\\(C\\\\), §min_residual_capacity§ | \\\\(\\\\min_{k\\\\in \\\\mathrm{initial,current,future}}\\\\{Q_v-\\\\sum_{i\\\\in \\\\mathrm{stack}_{v,k}}q_i\\\\}\\\\), qua từng thao tác | pallet chuẩn, riêng xe thử. \\\\(0\\\\) đến \\\\(Q_v\\\\) trên feasible, ngoại trừ sai số float. Không normalize | Đo nút thắt capacity còn lại cho cả route, không chỉ load cuối hay tại pickup. Không có hạng C riêng trong J |\\n\\nTất cả terminal được forecast sau feasibility, giá trị raw được cast float, reject nonfinite và clip. Forecast \\\\(\\\\widehat C_o\\\\) lấy max arrival của các item đã admitted và đã đưa vào kế hoạch thử; hoàn thành riêng đã biết lấy từ snapshot. Các vế thời gian dùng đơn vị giây, distance dùng km, load pallet. Fleet count, ID xe, vị trí chèn không được truyền như feature.\\n\\n**Thang đo.** Nếu \\\\(f_T(x')=h(f_T(x))\\\\) với cùng hàm tăng nghiêm ngặt \\\\(h\\\\) cho mọi candidate trong một state, ranking và ties được giữ cùng tie key. Một scale dương chung có thể bảo toàn cây thuần đồng nhất bậc \\\\(k\\\\) khi không đổi branch guard, clipping hoặc rounding. Ví dụ cây đã đánh giá A1 G0/M0 \\\\(((T+D)+(D+T))\\\\) trên group đầu R001 có \\\\(T=0\\\\). Đổi riêng km→m nhân score bởi 1000 trong miền này; 15,1 và 51,8 km cho 30,2 và 103,6, sau đổi là 30.200 và 103.600. Trên T1, đổi riêng terminal T/W/S giây→giờ, giữ D,C và ERC/eps/clip, đổi top-1 của A1 G8/M5 từ V_1:1:2 sang V_4:1:2 (bảng chi tiết bên dưới). Tập feasible của cùng snapshot giữ nguyên. Nếu toàn hệ thống đổi đơn vị, phải đổi nhất quán OD, release, due, slot, horizon mô phỏng và service rate, giữ wall timeout theo giây thật. Có thể khôi phục canonical features trước cây và J. Với \\\\(d'=a_d d\\\\) và \\\\(t'=a_t t\\\\), dùng \\\\(J=D'/(a_dN)+10\\\\,000 L'/(3\\\\,600a_t)\\\\). Phép thử trên dữ liệu có sẵn chưa đo kết quả retraining.\\n\\nNguồn §NEW/dpdp_gp.py:13–17,138–191§, §NEW/dpdp_insertion.py:174–226,245–250§, §NEW/dpdp_schedule.py:12–87§.\",\"08_crossover_analysis\":\"# 8. Cơ chế và mức độ lai ghép thực tế\\n\\nA1–C2 dùng Pop100, 10 generation đánh giá G0–G9, 9 transition, tournament 3, elitism 1, \\\\(p_c=0.8\\\\), \\\\(p_m=0.3\\\\), GP seed 42 và simulator seed 0. Trên mỗi slot không elite, hai phép thử Bernoulli danh nghĩa tạo \\\\(0.8(1-0.3)=0.56\\\\) chỉ crossover, \\\\((1-0.8)0.3=0.06\\\\) chỉ mutation, \\\\(0.8(0.3)=0.24\\\\) cả hai và \\\\(0.2(0.7)=0.14\\\\) reproduction. Draw mutation thực tế được lấy sau thao tác crossover và các retry, nên thay cap làm RNG trajectory có thể phân kỳ dù probability giữ nguyên.\\n\\nE2.3 đã đối chiếu 54 transitions, 5.400 offspring positions, hash AST và RNG after; 54 elite, 5.346 non-elite gồm 2.947 crossover-only, 312 mutation-only, 1.354 cả hai và 733 reproduction. Crossover gọi 4.301 lần (80,45% non-elite), 4.060 đổi hash ngay sau crossover (94,40% calls), 241 giữ hash, 328 attempt bị từ chối trên 4.629 lượt thử và 0 fallback. Mutation gọi 1.666 lần, 1.612 đổi hash, 54 giữ hash, 0 fallback. Một lời gọi success có một accepted attempt, kể cả trường hợp cây giống đầu vào. Các rejected attempts là lần thử nội bộ, không phải run invalid. Tách effect riêng qua trung gian đối với genotype; intermediate rollout J thường không có.\\n\\nTrain55 và Train75 có số đơn và item khác, nên đường raw J hiển thị theo panel riêng. Best J giảm trong mỗi cấu hình từ G0 đến best-so-far, có đoạn plateau. Plateau trong 10 generation không chứng minh đã hội tụ. Unique SHA đếm trên 100 vị trí, duplicate = 100 trừ số unique. Cached requests xuyên generation có ý nghĩa khác. Độ phức tạp tăng mạnh ở B1/C1, trong khi A2 gần mean nodes ban đầu ở G9; đây là dấu hiệu bloat có điều kiện, chưa tách đóng góp chức năng của intron hoặc phenotype redundancy. C2 kế thừa r05 lịch sử. B2/C2 quỹ đạo khớp trên run này. Node cap B1/C1 gây phân kỳ tại G9/M94, winner vẫn cùng G6/M61.\\n\\nCrossover 0,8 là tần suất đặt cao trên các slot non-elite. Cấu hình hiện tại và single GP seed không xác định 0,8 tối ưu hoặc có lợi hơn các mức khác. Changed genotype không kéo theo changed behavior hay improved J. Test25 đã quan sát, cần giữ riêng khỏi quyết định cấu hình về sau.\\n\\nNguồn §dvrpsim/evolution_analysis_20261201/RUN_INVENTORY.csv§, §E2_2/GENERATION_METRICS.csv§, §E2_3/OPERATOR_EFFECTIVENESS.csv§, §E2_3/REPLAY_TRANSITIONS.csv§ và §E2_3/lineage_graphs/ANCESTOR_DAGS.json§.\"}")
README = "# GP–DPDP · Thư viện phương pháp và hình Giai đoạn 1\n\n- [Báo cáo khoa học](STAGE1_REPORT.md) và [bàn giao độc lập](AI_HANDOVER_STAGE1.md).\n- [Danh mục 36 hình](FIGURE_MANIFEST.csv) gồm ID ổn định, caption, scope, nguồn và đường dẫn SVG/PDF/PNG.\n- [Bảng nghiệm thu](TASK_COMPLETION.csv) và [chỉ mục bằng chứng](SOURCE_EVIDENCE.csv).\n- Dữ liệu tái sử dụng trong §data/§ gồm bốn cá thể, thống kê, xếp hạng candidate T1, và Test25 visits từ log.\n- Nguồn chỉnh sửa trong §scripts/§. Mỗi hình được tạo bằng Matplotlib; sửa nội dung hoặc bố cục bằng script hay biên tập SVG. PDF giữ vector và font. Hình theo tỷ lệ 16:9.\n\n## Tái sử dụng trong Beamer\n\nDùng XeLaTeX hoặc LuaLaTeX với font hỗ trợ tiếng Việt như DejaVu Sans.\nTừ thư mục chứa §latex/§ và §figures/§, nạp module ở preamble.\n\n§§§latex\n\\usepackage{fontspec,amsmath,amssymb,graphicx,algpseudocode}\n\\setsansfont{DejaVu Sans}[ItalicFont={DejaVu Sans},ItalicFeatures={FakeSlant=0.2}]\n\\algrenewcommand\\textproc{\\textsf}\n\\input{latex/notation.tex}\n\\input{latex/methodology.tex}\n\\input{latex/algorithms.tex}\n\\input{latex/examples.tex}\n\\input{latex/figure_references.tex}\n§§§\n\nNếu file tuần nằm nơi khác, chỉnh đường dẫn §\\input§ và khai báo §\\newcommand{\\GPDPDPFigureRoot}{<path-to-research_stage1_20261203>}§ trước khi nạp §figure_references.tex§. Dùng path tương đối hoặc tuyệt đối phù hợp quy trình biên dịch. Độ rộng giới hạn theo §\\linewidth§ và mặc định chiều cao §.72\\textheight§.\n\n§§§latex\n% Nội dung có thể dùng trong bất kỳ frame nào\n\\GPDPDPRoutingRule\n\\GPDPDPfigure[.66\\textheight]{t1_pair_insertion}\n\\GPDPDPfigurecaption{t1_pair_insertion}\n§§§\n\nCaption trên hình đã ghi nguồn. Khi hình dùng cả frame, tăng chiều cao tùy theme. Mỗi khối thuật toán dài nên có frame riêng hoặc dùng §\\small§. §methodology.tex§ có khối framework, biểu diễn, functions, terminals, routing, insertion count, scoring, evolution và scale. §examples.tex§ có bốn AST dưới dạng công thức tách subtree. §algorithms.tex§ có các khối epoch, insertion và evolution. Các tệp là module nội dung, không đặt class hay cấu hình theme.\n\n## Tái tạo từ artifact\n\nGiữ cấu trúc package dưới repo gốc để các script tìm thấy artifact so với thư mục cha. Python 3.11+ và Matplotlib 3.10+ dùng cho dựng hình. Các script chỉ đọc workspace ngoài thư mục Stage 1.\n\n§§§sh\npython -B scripts/read_artifacts.py\npython -B scripts/make_figures.py\npython -B scripts/build_reports.py\npython -B scripts/verify_package.py\n§§§\n\nMỗi bản PDF, SVG và PNG dùng chung cấu hình Matplotlib. Nguồn đo T1 và Test25 tách riêng. Các hình capacity, LIFO, precedence và dock contention là ví dụ lý thuyết được ghi nhãn. Hình khóa destination dùng V_1 của T1, với p=0 chỉ để minh họa vị trí ngoài miền sinh. Các tệp lưu sẵn có thể dùng để viết report hoặc dựng slide mà không cần chạy các script.\n"
if __name__ == '__main__':
    build(SECTIONS,README)
