if __name__ == "__main__":
    raise SystemExit("Retired six-run generator; use ablation_instance9_matrix_parallel/reduced_results.py")
"""Read saved GP–DPDP artifacts and construct Stage 1 tables. No project imports."""
import csv
import gzip
import hashlib
import json
import math
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path, PureWindowsPath
from statistics import mean, median, pstdev

STAGE = Path(__file__).resolve().parents[1]
ROOT = STAGE.parent
E = Path("dvrpsim/evolution_analysis_20261201")
E2 = E / "E2_2"
E3 = E / "E2_3"
E4 = E / "E2_4"
E5 = E / "E2_5"
CAMPAIGN = Path("ablation_instance9_matrix_parallel")
NEW = Path("ablation_instance9_e1/e0_isolated/NEW")
FEATURES = dict(zip(("D","T","W","S","C"), (
    "delta_distance_km","delta_tardiness_seconds","delta_waiting_seconds",
    "new_order_slack_seconds","min_residual_capacity")))
SYMBOLS = {v:k for k,v in FEATURES.items()}
RUNS = ("A1", "A2", "C1", "C2")
def artifact_path(path):
    text=str(path)
    windows=PureWindowsPath(text)
    if windows.drive and Path(text).drive=="":
        if windows.drive.upper()!="D:" or windows.parts[1].casefold()!="la":
            raise ValueError(f"Path outside workspace: {text}")
        return ROOT.joinpath(*windows.parts[2:])
    return ROOT / path

def readj(path):
    return json.loads(artifact_path(path).read_text(encoding="utf-8-sig"))
def readcsv(path):
    path = ROOT / path
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))
def writecsv(name, rows):
    path = STAGE / "data" / (name+".csv")
    path.parent.mkdir(exist_ok=True)
    with path.open("w",encoding="utf-8-sig",newline="") as file:
        w=csv.DictWriter(file,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def canonical(node):
    return json.dumps(node,sort_keys=True,separators=(",",":"),allow_nan=False)
def digest(node):
    return hashlib.sha256(canonical(node).encode()).hexdigest()
def branch(node,path):
    for i in path:
        node = node["args"][i]
    return node
def replaced(node,path,subtree):
    if not path:
        return subtree
    args=list(node["args"])
    args[path[0]]=replaced(args[path[0]],path[1:],subtree)
    return {"op":node["op"],"args":args}
def shape(node):
    children=[shape(c) for c in node.get("args",())]
    count=Counter({SYMBOLS[node["feature"]] if "feature" in node else "const" if "const" in node else node["op"]:1})
    for _,_,freq in children:
        count.update(freq)
    return 1+sum(n for n,_,_ in children), max((d+1 for _,d,_ in children),default=0), count
def expression(node,tex=False):
    if "feature" in node:
        return SYMBOLS[node["feature"]]
    if "const" in node:
        return str(node["const"])
    a,b=[expression(c,tex) for c in node["args"]]
    op=node["op"]
    if tex:
        return r"\operatorname{"+{"+":"add","-":"sub","*":"mul","/":"pdiv"}[op]+r"}("+a+","+b+")"
    return "pdiv("+a+", "+b+")" if op=="/" else "("+a+" "+op+" "+b+")"
def score(node,x):
    def clip(a):
        if not math.isfinite(a):
            raise ValueError("Nonfinite GP intermediate")
        return max(-1e12,min(1e12,a))
    if "feature" in node:
        return clip(float(x[SYMBOLS[node["feature"]]]))
    if "const" in node:
        return clip(float(node["const"]))
    a,b=[score(c,x) for c in node["args"]]
    match node["op"]:
        case "+": return clip(a+b)
        case "-": return clip(a-b)
        case "*": return clip(a*b)
        case "/": return a if abs(b)<=1e-9 else clip(a/b)
    raise ValueError(node)
def percentile(values,p):
    k=(len(values)-1)*p
    i=int(k)
    return values[i]+(values[min(i+1,len(values)-1)]-values[i])*(k-i)
def tstamp(s):
    s=int(s)
    return f"{s//3600:02}:{s//60%60:02}:{s%60:02}"

def read_test(a1, model):
    run=artifact_path(a1["path"])
    t=run/"rollouts/test"/model["hash"]
    result=readj(t/"runner/result.json")
    final=readj(run/"official_training/training_result.json")["gp_test"]
    assert result["valid"] and final["independent_score_matches_runner"] and final["feasibility_status"]=="PASS"
    scorer=result["score"]
    assert Decimal(str(scorer["total_score"]))==Decimal("72.72")
    od={}
    manifest=readj(t/"runner/manifest.json")
    with artifact_path(manifest["input_paths"]["routes"]).open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            od[row["start_factory_id"],row["end_factory_id"]]=(Decimal(row["distance"]),Decimal(row["time"]))
    visits=[]; ordered_ops=[]; active={}; legs={}; current={}; starts={}
    for line in (t/"runner/simulation.log").read_text(encoding="utf-8-sig").splitlines():
        m=re.fullmatch(r"INFO\s*:\s*([\d.]+)\s*\|\s*[\d:]+\s*\|\s*(V_\d+)\s*\|\s*(.*)",line)
        if not m: continue
        tm,v,msg=m.groups()
        now=Decimal(tm)
        if m2:=re.fullmatch(r"departed from (\S+) to (\S+)",msg):
            o,d=m2.groups()
            assert v not in active and v not in legs
            assert v not in current or current[v]==o
            starts.setdefault(v,o)
            legs[v]=(now,o,d)
        elif m2:=re.fullmatch(r"arrived at (\S+)",msg):
            depart,o,d=legs.pop(v)
            assert d==m2[1]
            km,secs=(Decimal(0),Decimal(0)) if o==d else od[o,d]
            assert now-depart==secs
            active[v]=dict(vehicle=v,origin=o,factory=d,departure=depart,arrival=now,km=km,pickups=[],deliveries=[])
            current[v]=d
        elif msg=="service is started" and v in active:
            active[v]["service_start"]=now
        elif m2:=re.fullmatch(r"order (\S+) is (picked up|delivered)",msg):
            assert v in active
            item,kind=m2.groups()
            bucket="pickups" if kind=="picked up" else "deliveries"
            active[v][bucket].append(item)
            ordered_ops.append((v,kind,item,now,active[v]["arrival"]))
        elif msg=="service is finished" and v in active:
            rec=active.pop(v)
            rec["finish"]=now
            assert rec["arrival"]<=rec["service_start"]<=now
            rec["wait"]=rec["service_start"]-rec["arrival"]
            visits.append(rec)
    assert not legs and not active and len(starts)==5
    seen={}; delivered={}
    for v,kind,i,event_time,a in ordered_ops:
        if kind=="picked up": assert i not in seen;seen[i]=(v,event_time)
        else:
            assert i not in delivered and seen[i][0]==v and seen[i][1]<=a
            delivered[i]=a
    assert len(seen)==len(delivered)==34 and set(seen)==set(delivered)
    def seconds(time):
        hh,mm,ss=map(int,time.split(":"))
        return hh*3600+mm*60+ss
    tardiness={}
    expected={}
    for row in readcsv(run/"data/test/orders.csv"):
        order=row["order_id"]
        release=seconds(row["creation_time"])
        due=seconds(row["committed_completion_time"])
        due += 86400 if due<release else 0
        quantity=sum(int(row[k]) for k in ("q_standard","q_small","q_box"))
        items=[f"{order}-{i}" for i in range(1,quantity+1)]
        expected.update({i:row for i in items})
        tardiness[order]=max(Decimal(0),max(delivered[i] for i in items)-due)
        assert all(seen[i][1]>=release for i in items)
    assert set(expected)==set(delivered)
    for rec in visits:
        assert all(expected[i]["pickup_id"]==rec["factory"] for i in rec["pickups"])
        assert all(expected[i]["delivery_id"]==rec["factory"] for i in rec["deliveries"])
    assert sum(tardiness.values())==0
    totals={v:sum(rec["km"] for rec in visits if rec["vehicle"]==v) for v in starts}
    assert sum(totals.values())==Decimal("363.6")
    assert all(Decimal(str(scorer["distance_by_vehicle_km"][v]))==km for v,km in totals.items())
    assert Decimal(str(scorer["total_tardiness_seconds"]))==0
    assert len(scorer["tardiness_by_original_order_seconds"])==25
    lookup={}
    for factory in sorted(set(starts.values())|{r["factory"] for r in visits}):
        lookup[factory]=f"F{len(lookup)+1:02}"
    visits.sort(key=lambda r:(r["vehicle"],r["departure"],r["arrival"]))
    for v in starts:
        k=0
        for rec in visits:
            if rec["vehicle"]==v:
                k+=1
                rec["visit"]=k
                rec["factory_code"]=lookup[rec["factory"]]
                rec["origin_code"]=lookup[rec["origin"]]
    return dict(visits=visits,origins=starts,lookup=lookup,km=totals,trace=t/"runner/simulation.log",
        items=len(delivered),orders=25,J=Decimal("72.72"),tardy=Decimal(0))

def load_data(export=False):
    inventory=readcsv(E/"RUN_INVENTORY.csv")
    for r in inventory:
        cfg=readj(Path(r["path"])/"experiment_config.json")
        gp=cfg["gp"]
        assert (gp["population_size"], gp["evaluated_generations"], gp["crossover_probability"],
            gp["mutation_probability"], gp["tournament_size"], gp["elitism"], gp["seed"], cfg["evaluation"]["simulator_seed"])==(100,10,.8,.3,3,1,42,0)
    members={(r["run"],r["member_id"]):r for r in readcsv(E2/"ALL_MEMBERS.csv")}
    assert len(members)==6000
    vals={}
    for r in readcsv(E4/"VALIDATION_RESULTS.csv"):
        assert r["feasibility_status"]=="PASS" and r["score_matches"]=="True"
        vals.setdefault(r["tree_hash"],r)
    def model(run,mid):
        member=members[run,mid]
        path=artifact_path(member["tree_source"])
        data=readj(path)
        ast=data["tree"]
        hash_=digest(ast)
        n,d,freq=shape(ast)
        assert hash_==data["tree_sha256"]==member["tree_hash"]
        assert (n,d)==(data["nodes"],data["depth"])==(int(member["nodes"]),int(member["depth"]))
        assert all(freq[s]==int(member["terminal_"+name]) for s,name in FEATURES.items())
        assert freq["const"]==int(member["terminal_const"])
        assert all(freq[s]==int(member["primitive_"+k]) for s,k in zip("+-*/",("add","sub","mul","div")))
        source=readj(member["score_source"])
        assert source["valid"] and Decimal(member["train_J"])==Decimal(source["J"])
        v=vals.get(hash_)
        test=next((r for r in inventory if r["run"]==run and r["selected_tree_sha256"]==hash_),None)
        if test:
            final=readj(Path(test["path"])/"official_training/training_result.json")["gp_test"]
            assert final["valid"] and final["feasibility_status"]=="PASS" and final["J"]==test["test_J"]
        return dict(run=run,member=mid,hash=hash_,depth=d,nodes=n,ast=ast,expr=expression(ast),
            counts=dict(freq),train_J=member["train_J"],validation_J=v["validation_J"] if v else "",
            validation_receipt=v["request_id"] if v else "",validation_source=v["independent_score"] if v else "",
            test_J=test["test_J"] if test else "", source=path.relative_to(ROOT).as_posix(),train_receipt=artifact_path(member["score_source"]).relative_to(ROOT).as_posix())
    examples=[model(*args) for args in (("A1","G0/M26"),("A1","G7/M74"),("A1","G8/M5"),("B2","G7/M75"))]
    pa,ch=examples[1:3]
    assert branch(pa["ast"],[0,0,1])=={"feature":FEATURES["C"]} and branch(ch["ast"],[0,0,1])=={"feature":FEATURES["T"]}
    assert replaced(pa["ast"],[0,0,1],branch(ch["ast"],[0,0,1]))==ch["ast"]

    focal=readj(E5/"evidence/T1_FOCAL_STATE.json")
    state=focal["state"]; state_hash=focal["state_sha256"]
    assert digest(state)==state_hash
    candidates=[]
    for r in readcsv(E5/"COMMON_STATE_CANDIDATE_SCORES.csv.gz"):
        if not (r["case"]=="T1" and r["state_source"]=="V001" and r["state_sha256"]==state_hash): continue
        x={s:float(r[k]) for s,k in FEATURES.items()}
        for name,tree in [("parent",pa),("child",ch)]:
            assert math.isclose(score(tree["ast"],x),float(r[name+"_score"]),rel_tol=1e-12,abs_tol=1e-9)
        hours={s:(n/3600 if s in "TWS" else n) for s,n in x.items()}
        candidates.append(dict(id=r["candidate_id"],v=r["vehicle"],p=int(r["pickup_index"]),d=int(r["delivery_index"]),
            **x,parent=float(r["parent_score"]),child=float(r["child_score"]),hours=score(ch["ast"],hours),
            parent_rank=int(r["parent_rank"]),child_rank=int(r["child_rank"]),plan_hash=r["trial_plan_sha256"]))
    tie=lambda r:(r["v"],r["p"],r["d"])
    for key in ["parent","child","hours"]:
        for i,row in enumerate(sorted(candidates,key=lambda r:(r[key],*tie(r))),1):
            if key=="hours": row["hours_rank"]=i
            else: assert row[key+"_rank"]==i
    assert len(candidates)==12 and sum(
        (a["parent_rank"]-b["parent_rank"])*(a["child_rank"]-b["child_rank"])<0
        for i,a in enumerate(candidates) for b in candidates[i+1:])==29
    g=state["group"]
    for row in candidates:
        v,p,d=tie(row); old=state["plans"][v]["future"]
        rec=lambda factory,picks,drops:dict(arrival=None,factory=factory,pickups=picks,deliveries=drops)
        intermediate=old[:p]+[rec(g["pickup"],g["items"],[])]+old[p:]
        future=intermediate[:d]+[rec(g["delivery"],[],g["items"][::-1])]+intermediate[d:]
        trial={**state["plans"],v:{**state["plans"][v],"future":future}}
        assert digest(trial)==row["plan_hash"]
        row["future_before"]=[a["factory"] for a in old]
        row["future_after"]=[a["factory"] for a in future]
    with gzip.open(ROOT/E5/"evidence/R001/captured_candidates.jsonl.gz","rt",encoding="utf-8-sig") as f:
        trace=[json.loads(r) for r in f]
    raw=next(r for r in trace if r["state_sha256"]==state_hash)
    assert raw["count"]==dict(examined=25,feasible=12,rejected=13)
    vlist={s:sorted(float(c["features"][k]) for g in trace for c in g["candidates"]) for s,k in FEATURES.items()}
    raw_features=[{s:float(c["features"][k]) for s,k in FEATURES.items()} for g in trace for c in g["candidates"]]
    stats=[]; counts=Counter()
    for group in trace: counts.update(group["count"])
    assert (len(trace),counts["examined"],counts["feasible"],counts["rejected"])==(21,561,292,269)
    for s,x in vlist.items():
        assert len(x)==292 and all(map(math.isfinite,x))
        stats.append(dict(symbol=s,terminal=FEATURES[s],N=len(x),groups=len(trace),examined=counts["examined"],rejected=counts["rejected"],minimum=x[0],maximum=x[-1],
            mean=mean(x),median=median(x),population_sd=pstdev(x),p01=percentile(x,.01),p05=percentile(x,.05),
            p95=percentile(x,.95),p99=percentile(x,.99),zero_fraction=x.count(0)/len(x),
            negative_fraction=sum(n<0 for n in x)/len(x),nan_fraction=0,inf_fraction=0))
    gen_fields="run train_orders generation member_count best_J mean_J median_J unique_genotype_count duplicate_member_count mean_depth max_depth mean_nodes max_nodes cache_hits".split()
    evolution=[{k:r[k] for k in gen_fields} for r in readcsv(E2/"GENERATION_METRICS.csv")]
    assert len(evolution)==60
    for row in evolution:
        run=row["run"]; g=int(row["generation"])
        population=[x for (r,m),x in members.items() if r==run and m.startswith(f"G{g}/")]
        assert len(population)==100
        valsJ=[Decimal(r["train_J"]) for r in population]
        assert min(valsJ)==Decimal(row["best_J"])
        assert abs(sum(valsJ)/100-Decimal(row["mean_J"]))<Decimal("1e-16")
        assert abs(median(valsJ)-Decimal(row["median_J"]))<Decimal("1e-16")
        assert len({r["tree_hash"] for r in population})==int(row["unique_genotype_count"])
        for k in ["depth","nodes"]:
            sizes=[int(r[k]) for r in population]
            assert max(sizes)==int(row["max_"+k]) and math.isclose(mean(sizes),float(row["mean_"+k]))
    op_fields="call_or_event_count accepted_count accepted_change_count unchanged_genotype_count attempts rejected_attempts depth_rejection_count nodes_rejection_count fallback_count".split()
    detailed=readcsv(E3/"OPERATOR_EFFECTIVENESS.csv")
    ops=[]
    for run in RUNS+("Total",):
        for op in ("crossover","mutation","combined","elite","reproduction"):
            group=[r for r in detailed if r["operator"]==op and (r["run"]==run or run=="Total")]
            vals={k:sum(int(r[k] or 0) for r in group) for k in op_fields}
            ops.append(dict(run=run,operator=op,**vals))
    totals={r["operator"]:r for r in ops if r["run"]=="Total"}
    c=totals["crossover"];m=totals["mutation"]
    assert (c["call_or_event_count"],c["attempts"],c["rejected_attempts"],c["accepted_change_count"],c["fallback_count"])==(4301,4629,328,4060,0)
    assert (m["call_or_event_count"],m["accepted_change_count"])==(1666,1612)
    transitions=readcsv(E3/"REPLAY_TRANSITIONS.csv")
    assert len(transitions)==54 and all(t["child_hash_matches"]=="100" and t["rng_after_full_match"]=="True" for t in transitions)
    lineage=readj(E3/"lineage_graphs/ANCESTOR_DAGS.json")["A1"]
    assert len(lineage["nodes"])==48 and len(lineage["edges"])==53
    with gzip.open(ROOT/E3/"OPERATOR_ATTEMPTS.jsonl.gz","rt",encoding="utf-8-sig") as f:
        audit_events=(json.loads(line) for line in f)
        evt=next(x for x in audit_events if x.get("type")=="breeding_event" and x["run"]=="A1" and x["generation_to"]==1 and x["member"]==1)
    p1,p2,cx=[model("A1",mid) for mid in (f"G0/M{evt['parent1']}",f"G0/M{evt['parent2']}","G1/M1")]
    a=next(x for x in evt["operators"]["crossover"]["attempts"] if x["accepted"])
    donor=branch(p2["ast"],a["donor_path"])
    assert replaced(p1["ast"],a["recipient_path"],donor)==cx["ast"]
    assert a["inserted_hash"]==digest(donor) and cx["hash"]==a["candidate_hash"]
    test=read_test(inventory[0],ch)
    model_source=CAMPAIGN/"SOURCE_RUNTIME_IDENTITY.json"
    source_map=readj(model_source)["source_sha256"]
    assert len(source_map)==21 and all(hashlib.sha256((ROOT/NEW/k).read_bytes()).hexdigest()==hash_ for k,hash_ in source_map.items())
    if export:
        rows=[]
        for x in examples:
            rows.append({**{k:v for k,v in x.items() if k!="counts" and k!="ast"},
                **{f"count_{k}":x["counts"].get(k,0) for k in ("D","T","W","S","C","const","+","-","*","/")},"canonical_ast":canonical(x["ast"])})
        writecsv("individual_examples",rows)
        writecsv("candidate_ranking",[{**r,"future_before":" → ".join(r["future_before"]),"future_after":" → ".join(r["future_after"])} for r in candidates])
        writecsv("terminal_statistics",stats)
        writecsv("evolution_statistics",evolution)
        writecsv("operator_statistics",ops)
        writecsv("test25_visits",[{**r,"pickups":" ".join(r["pickups"]),"deliveries":" ".join(r["deliveries"])} for r in test["visits"]])
    return dict(examples=examples,state=state,state_hash=state_hash,candidates=candidates,stats=stats,vlist=vlist,raw_features=raw_features,
        evolution=evolution,ops=ops,inventory=inventory,lineage=lineage,cross=(p1,p2,cx,a),test=test)

if __name__=="__main__":
    d=load_data(export=True)
    print("Validated four ASTs, 12 candidate rankings, 60 generations, 54 transitions and 5 Test25 routes.")
