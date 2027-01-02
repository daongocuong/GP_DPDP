from __future__ import annotations
import argparse, csv, hashlib, json, os, random, statistics, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

for n in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[n]="1"
os.environ["PYTHONDONTWRITEBYTECODE"]="1"
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import round_a_runner as a
from finalize_guard import check as check_finalize_ledger
SRC=Path(os.environ.get("GP_DPDP_SOURCE_ROOT", str(HERE)))
WORKSPACE=Path(os.environ.get("GP_DPDP_WORKSPACE_ROOT", str(HERE.parents[1])))
DATA=Path(os.environ.get("GP_DPDP_DATA_ROOT", str(WORKSPACE/"datasets"/"huawei-xingtian"/"benchmark")))

def now(): return datetime.now(timezone.utc).isoformat()
def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""): h.update(b)
    return h.hexdigest()
def read(path): return a.read_json(path)
def cfg():
    x=read(HERE/"run_config.json"); s=int(x["gp_seed"])
    if s != 44 or x.get("feature_set")!="F4" or x.get("run_id")!=HERE.name or f"seed{s}" not in HERE.name: raise RuntimeError("Invalid F4 per-seed run config")
    return x,s
def configure(seed):
    settings = cfg()[0]
    a.MUTATION_RATE = float(settings['mutation'])
    a.OUT=HERE; a.FEATURE_SETS=("F4",); a.GP_SEEDS=(seed,)
    a.GENERATIONS=10; a.MAX_TRAIN_POSITIONS=a.POPULATION*a.GENERATIONS; a.MAX_WORKERS_ACTUAL=settings["workers"]; a.MAX_PREFLIGHT_ROLLOUTS=6  # limit applies only to synthetic failure-collector fixture; no real preflight is dispatched
    a.PRIOR_FAILED_PREFLIGHT_DISPATCH_UPPER_BOUND=0
    base=a.registered_protocol
    def protocol(*args,**kwargs):
        p=base(*args,**kwargs); p["experiment"]=cfg()[0]["run_id"]
        p["scope"]={"round":"single F4 training run","feature_sets":["F4"],"gp_seeds":[seed],
            "instance":a.INSTANCE,"split":f"first {a.TRAIN_ORDER_COUNT} of {a.TOTAL_SOURCE_ORDERS} original orders in stable chronological release order (75%); no validation",
            "orders":a.TRAIN_ORDER_COUNT,"items":a.EXPECTED_TRAIN_ITEMS,"fleet_count":a.FLEET_COUNT,"population_positions":a.MAX_TRAIN_POSITIONS,
            "maximum_new_preflight_rollouts":0,"preflight":"simulator-free only",
            "test25":"not scored; source CSV read only to construct the locked Train75 split","other_instances":"not evaluated"}
        p["gp"]["run_fitness"]=f"minimize Train75% J = total_distance_km / {a.DISTANCE_DIVISOR} + total_tardiness_seconds * 10000 / 3600"
        p["data"].update({"instance":a.INSTANCE,"train_original_order_count":a.TRAIN_ORDER_COUNT,"train_item_count":a.EXPECTED_TRAIN_ITEMS,
            "fleet_count":a.FLEET_COUNT,"distance_divisor":a.DISTANCE_DIVISOR,"split_rule":f"stable sort by parsed creation_time seconds then original CSV row index; first {a.TRAIN_ORDER_COUNT} of {a.TOTAL_SOURCE_ORDERS} original orders",
            "train_payload_sha256":a.EXPECTED_TRAIN_PAYLOAD_SHA256})
        p["round_schedule"]={"executed":f"F4, instance{a.INSTANCE}, GP seed {seed}, Pop{a.POPULATION}, G0-G{a.GENERATIONS-1}, mutation {a.MUTATION_RATE:.2f}",
            "feature_set":"F4","gp_seed":seed,"historical_instance9_fitness_reused":False}
        p.pop("preflight_budget_amendment",None)
        p["rollouts"]={"preflight_maximum_dispatches":0,"preflight_mode":"simulator-free only",
            "training_positions":a.MAX_TRAIN_POSITIONS,"training_rollout_cache":"new run-local SQLite; no historical cache",
            "max_retries_per_training_task":a.MAX_RETRIES,"traces_retained":False}
        p["accounting"]["process_pool"]=f"one Windows spawn pool for this run; {settings['workers']} workers"
        p.pop("selection_for_B",None)
        p["selection_for_run"]={"basis":"Train75% only","rank":"(J, delay seconds, total nodes, S hash, R hash)",
            "validation_used":False,"test_used":False,"train_j":f"km / {a.DISTANCE_DIVISOR} + delay_seconds * 10000 / 3600"}
        p["run_control"]={"sha256":sha(HERE/"run.py"),"seed_config_sha256":sha(HERE/"run_config.json"),
            "preparation_simulator_calls":0,
            "depthmatched_operator_sha256":sha(HERE/"f4_depthmatched_operator.py"),
            "per_rollout_timeout_seconds":settings.get("rollout_timeout_seconds"),
            "rollout_timeout_policy":settings.get(
                "rollout_timeout_policy",
                "hard wall timeout; legacy default",
            ),
            "checkpoint_frequency":settings["checkpoint_frequency"],
            "cooldown_seconds_after_generation":int(settings["cooldown_seconds_after_generation"]),
            "native_build_manifest_sha256":sha(HERE/"native_build_manifest.json")}
        return p
    a.registered_protocol=protocol
    return a
def compatibility(out):
    source_root = Path(os.environ.get("GP_DPDP_SOURCE_ROOT", HERE)).resolve()
    workspace = Path(os.environ.get("GP_DPDP_WORKSPACE_ROOT", source_root.parents[1])).resolve()
    ref=workspace/"gp_runs"/"GP2T_FEATURE_MUT_DEPTH_I9_T75_r06"
    rows=[]
    if not (ref/"manifest.json").is_file() or not (ref/"protocol.json").is_file():
        rows.append({"reference_run":ref.name,"status":"REFERENCE_ARTIFACTS_MISSING",
          "data_and_fitness_context_match":False,"fitness_or_cache_reused":False})
    else:
        rm=read(ref/"manifest.json"); rp=read(ref/"protocol.json")
        tp=read(out/"protocol.json"); rgp=rp["gp"]; tgp=tp["gp"]
        rF=rgp["feature_sets"]["F4"]; tF=tgp["feature_sets"]["F4"]
        checks={
          "source_commit":rm.get("source_commit")==a.SOURCE_COMMIT==tp["source"]["commit"],
          "population":rgp.get("population")==tgp.get("population")==100,
          "generations":rgp.get("generations")=="G0-G9" and tgp.get("generations")=="G0-G9",
          "crossover":rgp.get("crossover_probability")==tgp.get("crossover_probability")==0.8,
          "mutation":rgp.get("mutation_probability")==0.3 and tgp.get("mutation_probability")==a.MUTATION_RATE,
          "elitism":rgp.get("elitism")==tgp.get("elitism")==2,
          "tournament":rgp.get("tournament")==tgp.get("tournament")==3,
          "max_depth":rgp.get("max_depth_root_zero")==tgp.get("max_depth_root_zero")==8,
          "max_nodes_each_tree":rgp.get("max_nodes_each_tree")==tgp.get("max_nodes_each_tree")==511,
          "max_nodes_pair":rgp.get("max_nodes_pair")==tgp.get("max_nodes_pair")==1022,
          "initialization":tgp.get("initialization")==a.depthmatched.INITIALIZATION_DESCRIPTION,
          "mutation_operator":tgp.get("mutation")==a.depthmatched.MUTATION_DESCRIPTION,
          "leaf_probability":rgp.get("leaf_probability")==tgp.get("leaf_probability"),
          "function_set":rgp.get("function_set")==tgp.get("function_set"),
          "F4_S_schema":rF.get("S")==tF.get("S"),
          "F4_R_schema":rF.get("R")==tF.get("R"),
          "F4_scaling":rF.get("scaling")==tF.get("scaling")=="fixed_units_v1",
          "F4_sampling":rF.get("sampling")==tF.get("sampling"),
          "protected_division_numeric_policy":rgp.get("protected_division_numeric_policy")==tgp.get("protected_division_numeric_policy")}
        if not all(checks.values()): raise RuntimeError(f"F4 algorithm compatibility check failed: {checks}")
        rows.append({"reference_run":ref.name,"status":"PIPELINE_COMPATIBLE",
          "reference_instance":9,"target_instance":a.INSTANCE,"reference_train_orders":75,"target_train_orders":a.TRAIN_ORDER_COUNT,
          "reference_items":141,"target_items":a.EXPECTED_TRAIN_ITEMS,"reference_fleet":5,"target_fleet":a.FLEET_COUNT,
          "feature_set":"F4","scaling":"fixed_units_v1","algorithm_parameter_checks":json.dumps(checks,sort_keys=True),
          "data_and_fitness_context_match":False,"reference_distance_divisor":5,"target_distance_divisor":a.DISTANCE_DIVISOR,
          "fitness_or_cache_reused":False,
          "reason":"Evaluator and run fingerprint differ; no historical fitness or rollout cache is reused."})
    a.write_csv(out/"historical_compatibility.csv",rows,list(rows[0]))

def prepare(source,data):
    c,s=cfg(); m=configure(s); x=m.prepare_protocol_and_manifest(source,data,HERE)
    part,src_hash,overlay,runner,core,support,protocol,config,contexts,datahash,loc=x
    if part["partition_orders_sha256"]!=a.EXPECTED_TRAIN_PAYLOAD_SHA256:
        raise RuntimeError("Train75% payload hash mismatch")
    if (part["orders_count"],part["items"],part["fleet_count"])!=(a.TRAIN_ORDER_COUNT,a.EXPECTED_TRAIN_ITEMS,a.FLEET_COUNT): raise RuntimeError(f"Instance {a.INSTANCE} train/fleet counts mismatch")
    if contexts["F4"]["definition"]["scaling"]!="fixed_units_v1": raise RuntimeError("F4 scaling mismatch")
    compatibility(HERE)
    control={"status":"PREPARED","run_id":HERE.name,"gp_seed":s,"feature_set":"F4",
      "round_a_algorithm_runner_sha256":runner,"run_control_sha256":sha(HERE/"run.py"),
      "run_config_sha256":sha(HERE/"run_config.json"),"protocol_sha256":protocol,
      "config_hash":config,"source_commit":m.SOURCE_COMMIT,"source_hashes":src_hash,
      "overlay_sha256":overlay,"feature_core_sha256":core,"support_sha256":support,
      "data_hashes":datahash,"train_payload_sha256":part["partition_orders_sha256"],
      "initial_locations_sha256":loc,"preparation_rollouts":0,"training_started":False}
    a.write_json(HERE/"run_control_manifest.json",control)
    manifest=read(HERE/"manifest.json"); manifest.update({"status":"READY_TO_RUN","training_started":False,
      "run_control_sha256":control["run_control_sha256"],"preflight_rollouts":0})
    a.write_json(HERE/"manifest.json",manifest)
    return m,part,contexts,protocol,config,control
def pool_probe(i,delay):
    import time,os,random
    backend=a._ADAPTER_STATE.get("native_backend") or {}
    time.sleep(delay)
    return int(i),os.getpid(),random.Random(9000+int(i)).random(),bool(backend),backend.get("f4batch_sha256"),backend.get("fast_forecast_sha256")
def preflight(source,data,workers):
    m,part,contexts,protocol,config,control=prepare(source,data); s=cfg()[1]; st=m._ADAPTER_STATE
    st.update({"feature_set":"F4","serial_role":"R","active_role":"S","role_queue":[],"job":None})
    checks=m.test_gp2t_features.run_tests(m._E04,m._E04.gp,st)
    checks.append(a.depthmatched.self_test(m))
    checks += [m.test_gp2t_features.run_batch_failure_collection_test(sys.modules["round_a_runner"]),
      {"check":"F4-only train path skips legacy simulator preflight","status":"PASS"}]
    if len(checks)<10 or any(x.get("status")!="PASS" for x in checks): raise RuntimeError("GP unit tests failed")
    st.update({"feature_set":"F4","serial_role":"R","active_role":"S","role_queue":[],"job":None})
    p1,_,init=m.make_initial_population("F4",s,m._E04.gp,m._E04.LIMITS,st)
    p2,_,_=m.make_initial_population("F4",s,m._E04.gp,m._E04.LIMITS,st)
    H=lambda p:[list(m.pair_identity(q,"F4",m._E04.gp,m._E04.LIMITS)[0]["hashes"]) for q in p]
    h1,h2=H(p1),H(p2)
    if len(p1)!=100 or h1!=h2: raise RuntimeError("G0 determinism/population check failed")
    for pair in p1:
        m.core.validate_tree(pair[0],"S","F4",m._E04.gp,m._E04.LIMITS); m.core.validate_tree(pair[1],"R","F4",m._E04.gp,m._E04.LIMITS)
    m.write_csv(HERE/"initialization.csv",[{"gp_seed":s,**r} for r in init],
      ["gp_seed","feature_set","role","position","target_depth","method","actual_depth","nodes","hash"])
    parity=[{"gp_seed":s,"position":i,"hash_S":x[0],"hash_R":x[1],"repeat_hash_S":y[0],
      "repeat_hash_R":y[1],"deterministic":x==y} for i,(x,y) in enumerate(zip(h1,h2))]
    m.write_csv(HERE/"g0_determinism.csv",parity,list(parity[0]))
    import multiprocessing as mp
    with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context("spawn"),
          initializer=m.worker_init,initargs=(str(source),str(data),str(HERE))) as pool:
        values=[f.result() for f in as_completed([pool.submit(pool_probe,i,2.0) for i in range(workers)])]
    values.sort()
    if ([x[0] for x in values]!=list(range(workers))
        or [x[2] for x in values]!=[random.Random(9000+i).random() for i in range(workers)]
        or len({x[1] for x in values})!=workers or not all(x[3] for x in values)):
        raise RuntimeError("Spawn pool/native worker initialization check failed")
    native_hashes={"f4batch":sorted({x[4] for x in values}),"fast_forecast":sorted({x[5] for x in values})}
    db=m.open_db(HERE/"ledger.sqlite")
    if db.execute("SELECT COUNT(*) FROM rollout_calls").fetchone()[0]!=0: raise RuntimeError("Preparation unexpectedly dispatched rollout")
    integrity=db.execute("PRAGMA integrity_check").fetchone()[0]; db.close()
    checks += [{"check":f"Instance {a.INSTANCE} Train75% hash, orders, items, fleet and {a.FLEET_COUNT} vehicles","status":"PASS"},
      {"check":"F4 ordered G0 S/R determinism","status":"PASS"},
      {"check":"F4 role schema and depth/node cap","status":"PASS"},
      {"check":"Windows spawn pool and deterministic completion order","status":"PASS",
       "workers_requested":workers,"distinct_processes":len({x[1] for x in values})},
      {"check":"production worker initializer loaded verified native F4 backend","status":"PASS",
       "native_worker_count":len({x[1] for x in values}),"binary_hashes":native_hashes},
      {"check":"SQLite has no rollout calls","status":"PASS","integrity":integrity},
      {"check":"No simulator rollout dispatched during preparation","status":"PASS"}]
    result={"status":"PASS","checked_utc":now(),"checks":checks,"rollouts_started":False,
      "simulator_called":False,"physical_rollout_attempts":0,"train_payload_sha256":part["partition_orders_sha256"],
      "workers_requested":workers,"distinct_worker_processes":len({x[1] for x in values}),"native_backend_worker_count":len({x[1] for x in values}),"native_binary_hashes":native_hashes}
    a.write_json(HERE/"preflight_checks.json",result)
    control=a.read_json(HERE/"run_control_manifest.json")
    control.update({"status":"READY_TO_RUN","preflight_status":"PASS","preflight_checked_utc":result["checked_utc"],
                    "preflight_rollouts":0,"distinct_worker_processes_observed":result["distinct_worker_processes"]})
    a.write_json(HERE/"run_control_manifest.json",control)
    manifest=a.read_json(HERE/"manifest.json"); manifest.update({"status":"READY_TO_RUN","preflight_status":"PASS",
      "preflight_rollouts":0,"training_started":False}); a.write_json(HERE/"manifest.json",manifest)
    return result

def verify_preflight():
    p=a.read_json(HERE/"preflight_checks.json")
    if p.get("status")!="PASS" or p.get("simulator_called") is not False or p.get("physical_rollout_attempts")!=0:
        raise RuntimeError("Simulator-free preflight has not passed")
def top5_from_ledger(db,rid,feature_set,gp,limits,contexts):
    candidates={}
    rows=db.execute(
      "SELECT p.pair_hash,p.hash_s,p.hash_r,p.first_generation,MIN(x.eval_key) "
      "FROM pairs p JOIN positions x ON x.run_id=p.run_id AND x.pair_hash=p.pair_hash "
      "WHERE p.run_id=? GROUP BY p.pair_hash ORDER BY p.first_generation",(rid,)).fetchall()
    for pair_hash,hs,hr,first_generation,eval_key in rows:
        pair=(a.load_active_tree(db,rid,"S",hs,feature_set,gp,limits),
              a.load_active_tree(db,rid,"R",hr,feature_set,gp,limits))
        result=a.fetch_eval(db,eval_key)
        if result is None: raise RuntimeError(f"Top-5 candidate has no audited fitness: {pair_hash}")
        rec=a.individual(pair,feature_set,gp,limits,result,int(first_generation))
        if rec["pair_hash"]!=pair_hash: raise RuntimeError("Top-5 pair hash mismatch")
        candidates[pair_hash]=rec
    ranked=sorted(candidates.values(),key=a.rank_key)[:5]
    if len(ranked)<5: raise RuntimeError(f"Only {len(ranked)} unique ordered AST pairs across G0-G9")
    entries=[]; csv_rows=[]
    for rank,rec in enumerate(ranked,1):
        S=a.format_tree_record(rec["genes"][0],"S",feature_set,gp,limits)
        R=a.format_tree_record(rec["genes"][1],"R",feature_set,gp,limits)
        result=rec["result"]
        entry={"rank":rank,"first_generation":rec["first_generation"],"train_J":str(rec["J"]),
          "distance_km":result["total_distance_km"],"delay_seconds":result["total_delay_seconds"],
          "late_orders":result["late_original_orders"],"orders":result["orders"],"items":result["items"],
          "total_nodes":rec["info"]["total_nodes"],"nodes_s":rec["info"]["nodes"][0],
          "nodes_r":rec["info"]["nodes"][1],"depth_s":rec["info"]["depths"][0],
          "depth_r":rec["info"]["depths"][1],"hash_s":rec["hashes"][0],"hash_r":rec["hashes"][1],
          "pair_hash":rec["pair_hash"],"audit":result["audit_status"],"sequencing":S,"routing":R}
        entries.append(entry)
        csv_rows.append({k:entry[k] for k in ("rank","first_generation","train_J","distance_km","delay_seconds",
          "late_orders","orders","items","total_nodes","nodes_s","nodes_r","depth_s","depth_r",
          "hash_s","hash_r","pair_hash","audit")})
    return entries,csv_rows,len(candidates)

def finalize(db,part,contexts,started,wall,ram,workers):
    s=cfg()[1]; gp=a._E04.gp; limits=a._E04.LIMITS; rid=f"F4_seed{s}"
    failure_state=check_finalize_ledger(db,rid,contexts['F4']['sha256'],generations=a.GENERATIONS,population=a.POPULATION)
    row=db.execute("SELECT status,next_generation FROM runs WHERE run_id=?",(rid,)).fetchone()
    if not row or row[0]!="COMPLETE" or int(row[1])!=a.GENERATIONS: raise RuntimeError("G0-G9 is incomplete")
    stats,complexity,usage,variability,operators,_=a.derive_generation_artifacts(db,gp,limits)
    stats.sort(key=lambda x:int(x["generation"]))
    if len(stats)!=a.GENERATIONS or any(int(x["generation"])!=i for i,x in enumerate(stats)): raise RuntimeError("Missing generation stats")
    pos=db.execute("SELECT p.generation,p.position,p.eval_key,e.hash_s,e.hash_r FROM positions p JOIN evaluations e ON e.eval_key=p.eval_key WHERE p.run_id=? ORDER BY p.generation,p.position",(rid,)).fetchall()
    if len(pos)!=a.MAX_TRAIN_POSITIONS: raise RuntimeError("Position ledger incomplete")
    errs=[]; locations=set()
    for g,i,key,hs,hr in pos:
        if not 0<=i<100: raise RuntimeError("Invalid position index")
        r=a.fetch_eval(db,key)
        a.validate_rollout_result(r,key,part,(hs,hr))
        j=a.decimal(r["total_distance_km"])/Decimal(a.DISTANCE_DIVISOR)+a.decimal(r["total_delay_seconds"])*Decimal(10000)/Decimal(3600)
        errs.append(abs(j-a.decimal(r["J_recalculated"]))); locations.add(r["initial_locations_sha256"])
    if max(errs)>Decimal("1e-10") or len(locations)!=1: raise RuntimeError("Independent J or locations audit failed")
    integrity=db.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity!="ok": raise RuntimeError("SQLite integrity check failed")
    champ,unique=a.champion_from_ledger(db,rid,"F4",s,gp,limits,contexts)
    w={"run_id":rid,"gp_seed":s,"feature_set":"F4","first_generation":champ["first_generation"],
      "train_J":str(champ["J"]),"total_delay_seconds":champ["result"]["total_delay_seconds"],
      "late_orders":champ["result"]["late_original_orders"],"km":champ["result"]["total_distance_km"],
      "orders":a.TRAIN_ORDER_COUNT,"items":a.EXPECTED_TRAIN_ITEMS,"nodes_s":champ["info"]["nodes"][0],"nodes_r":champ["info"]["nodes"][1],
      "depth_s":champ["info"]["depths"][0],"depth_r":champ["info"]["depths"][1],
      "hash_s":champ["hashes"][0],"hash_r":champ["hashes"][1],"pair_hash":champ["pair_hash"],
      "unique_pair_asts":unique,"audit":"PASS"}
    S=a.format_tree_record(champ["genes"][0],"S","F4",gp,limits); R=a.format_tree_record(champ["genes"][1],"R","F4",gp,limits)
    lock={"selection_basis":"Train75% only","rank":"(J, delay seconds, total nodes, S hash, R hash)",
      "winner":w,"sequencing":S,"routing":R,"locked_utc":now(),"validation_used":False,"test_used":False}
    lp=HERE/"selection_lock.json"; raw=(json.dumps(lock,ensure_ascii=False,indent=2)+"\n").encode()
    if lp.exists() and lp.read_bytes()!=raw and a.read_json(lp).get("winner",{}).get("pair_hash")!=w["pair_hash"]:
        raise RuntimeError("Immutable Train winner lock mismatch")
    if not lp.exists(): lp.write_bytes(raw)
    for name,rows in [("generation_stats.csv",stats),("tree_complexity.csv",complexity),
      ("feature_usage.csv",usage),("candidate_feature_stats.csv",variability),("genetic_operator_stats.csv",operators)]:
        a.write_csv(HERE/name,rows,list(rows[0]))
    a.write_csv(HERE/"champions.csv",[w],list(w))
    a.write_json(HERE/"winner_asts.json",{"selection_basis":"Train75% only","winner":{**w,"sequencing":S,"routing":R}})
    top5,top5_rows,unique_history=top5_from_ledger(db,rid,"F4",gp,limits,contexts)
    a.write_csv(HERE/"top5_pairs.csv",top5_rows,list(top5_rows[0]))
    top5_lock={"selection_basis":"all valid unique ordered AST pairs appearing in G0-G9",
      "ranking":"(J, total delay seconds, total nodes, S hash, R hash)","unique_pair_count":unique_history,
      "entries":top5,"locked_utc":now(),"validation_used":False,"test25_used":False}
    a.write_json(HERE/"top5_selection_lock.json",top5_lock)
    a.write_json(HERE/"top5_pairs.json",{"feature_set":"F4","gp_seed":s,"entries":top5})
    prev=None; last=0; out=[]; final=min(Decimal(x["best_so_far_J"]) for x in stats)
    first=next(int(x["generation"]) for x in stats if Decimal(x["best_so_far_J"])==final)
    prior_hash=None; changed=[]
    for x in stats:
        cur=Decimal(x["best_so_far_J"]); improved=prev is not None and cur<prev
        if improved: last=int(x["generation"])
        hh=(x.get("winner_hash_s"),x.get("winner_hash_r"))
        if prior_hash is not None and hh!=prior_hash: changed.append(int(x["generation"]))
        out.append({"generation":x["generation"],"best_J":x["best_J"],"best_so_far_J":x["best_so_far_J"],
          "strict_best_so_far_improvement":int(improved),"first_generation_of_final_J":first,
          "last_strict_improvement_generation":last,"champion_pair_changed":int(prior_hash is not None and hh!=prior_hash)})
        prev=cur; prior_hash=hh
    a.write_csv(HERE/"convergence_analysis.csv",out,list(out[0]))
    calls=db.execute("SELECT COUNT(*),SUM(status='PASS'),SUM(status='FAIL') FROM rollout_calls").fetchone()
    unresolved=db.execute("""SELECT COUNT(DISTINCT c.eval_key) FROM rollout_calls c
      LEFT JOIN evaluations e ON e.eval_key=c.eval_key AND e.context_hash=?
      WHERE c.run_id=? AND c.status='FAIL' AND e.eval_key IS NULL""",
      (contexts['F4']['sha256'],rid)).fetchone()[0]
    if unresolved: raise RuntimeError(f"{unresolved} failed rollout evaluation(s) remain unresolved")
    audit={"status":"PASS","sqlite_integrity":integrity,"positions":a.MAX_TRAIN_POSITIONS,"expected_positions":a.MAX_TRAIN_POSITIONS,
      "generations":a.GENERATIONS,"orders":a.TRAIN_ORDER_COUNT,"items":a.EXPECTED_TRAIN_ITEMS,"fleet_count":a.FLEET_COUNT,"distance_divisor":a.DISTANCE_DIVISOR,"all_rollouts_audit_pass":True,
      "max_independent_j_error":str(max(errs)),"initial_location_hashes":len(locations),
      "physical_attempts":int(calls[0] or 0),"physical_successes":int(calls[1] or 0),
      "physical_failures_historical":int(calls[2] or 0),"unresolved_failed_evaluations":unresolved,"unique_ordered_pair_asts":unique,
      "historical_cache_used":False,"validation_used":False,"test25_accessed":False}
    a.write_json(HERE/"audit_summary.json",audit)
    accounting=a._load_csv(HERE/"accounting.csv"); accounting=[x for x in accounting if x.get("stage")!="TOTAL"]
    accounting.append({"run_id":rid,"feature_set":"F4","gp_seed":s,"stage":"TOTAL","requests":a.MAX_TRAIN_POSITIONS,
      "fresh_rollouts":int(calls[1] or 0),"cache_hits":a.MAX_TRAIN_POSITIONS-int(calls[1] or 0),
      "physical_attempts":int(calls[0] or 0),"retry_count":int(calls[2] or 0),
      "wall_seconds":round(time.perf_counter()-wall,2),"audit_pass":a.MAX_TRAIN_POSITIONS,"failed_results":int(calls[2] or 0)})
    if accounting: a.write_csv(HERE/"accounting.csv",accounting,list(accounting[0]))
    perf={"started_utc":started,"completed_utc":now(),"wall_seconds":round(time.perf_counter()-wall,2),
      "generation_wall_seconds_sum":round(sum(float(x.get("wall_seconds",0) or 0) for x in accounting if x.get("stage")=="Train"),2),
      "peak_ram":ram.stats(),"workers_requested":workers,"logical_processors":os.cpu_count(),"training_positions":a.MAX_TRAIN_POSITIONS}
    a.write_json(HERE/"performance_summary.json",perf)
    report=[f"# F4 hai cÃ¢y â€” Train75% instance {a.INSTANCE}","",f"GP seed {s}; Pop100; G0-G9; F4 fixed_units_v1.",
      f"Depth-matched crossover 0.80, mixed mutation {a.MUTATION_RATE:.2f}, elitism 2, tournament 3, max depth 8, 511 nodes/tree.",
      f"{a.TRAIN_ORDER_COUNT} original orders / {a.EXPECTED_TRAIN_ITEMS} items; {a.FLEET_COUNT} vehicles; J distance divisor {a.DISTANCE_DIVISOR}. Validation and Test25 not scored or used for selection.","",
      f"Audit PASS. Train champion J={w['train_J']}; distance={w['km']} km; delay={w['total_delay_seconds']} s.",
      f"Winner S: hash={S['sha256']}, nodes={S['node_count']}, depth={S['depth']}, AST={S['canonical_ast']}",
      f"Winner R: hash={R['sha256']}, nodes={R['node_count']}, depth={R['depth']}, AST={R['canonical_ast']}"]
    (HERE/"analysis_report.md").write_text("\n".join(report)+"\n",encoding="utf-8")
    manifest=a.read_json(HERE/"manifest.json"); manifest.update({"status":"PASS","training_started":True,
      "completed_utc":now(),"population_positions":a.MAX_TRAIN_POSITIONS,"train_champion_J":w["train_J"],
      "unique_ordered_pair_ast_count":unique,"physical_rollout_attempts":int(calls[0] or 0),"audit":"PASS"})
    for name in ("generation_stats.csv","tree_complexity.csv","feature_usage.csv","candidate_feature_stats.csv",
      "genetic_operator_stats.csv","champions.csv","winner_asts.json","convergence_analysis.csv","audit_summary.json",
      "analysis_report.md","performance_summary.json","top5_pairs.csv","top5_selection_lock.json","top5_pairs.json"):
        manifest.setdefault("artifact_sha256",{})[name]=sha(HERE/name)
    a.write_json(HERE/"manifest.json",manifest)
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)"); db.execute("VACUUM")
    return audit,perf

def train(mode,source,data,workers):
    c,s=cfg(); m=configure(s); x=m.prepare_protocol_and_manifest(source,data,HERE)
    part,sh,ov,rh,ch,eh,ph,config,contexts,dh,lh=x
    if part["partition_orders_sha256"]!=a.EXPECTED_TRAIN_PAYLOAD_SHA256: raise RuntimeError("Train75% hash mismatch")
    compatibility(HERE); verify_preflight()
    if (HERE/"complete.json").exists() and read(HERE/"complete.json").get("audit")=="PASS": raise RuntimeError("Run already complete")
    db=m.open_db(HERE/"ledger.sqlite"); meta=dict(db.execute("SELECT key,value FROM metadata"))
    if meta.get("config_hash") not in (None,config): raise RuntimeError("SQLite context mismatch")
    db.execute("INSERT OR REPLACE INTO metadata VALUES('config_hash',?)",(config,))
    db.execute("INSERT OR REPLACE INTO metadata VALUES('protocol_sha256',?)",(ph,)); db.commit()
    rid=f"F4_seed{s}"; rr=db.execute("SELECT status,next_generation FROM runs WHERE run_id=?",(rid,)).fetchone()
    if mode=="train" and rr: raise RuntimeError("Checkpoint exists; use resume")
    if mode=="resume" and not rr: raise RuntimeError("No checkpoint to resume")
    started=now(); wall=time.perf_counter(); control=read(HERE/"run_control_manifest.json")
    control.update({"status":"TRAINING","training_started_utc":started,"workers":workers,"mode":mode}); a.write_json(HERE/"run_control_manifest.json",control)
    manifest=read(HERE/"manifest.json"); manifest.update({"status":"TRAINING","training_started":True,"training_started_utc":started}); a.write_json(HERE/"manifest.json",manifest)
    checks=m.test_gp2t_features.run_tests(m._E04,m._E04.gp,m._ADAPTER_STATE)
    checks += [m.test_gp2t_features.run_batch_failure_collection_test(sys.modules["round_a_runner"]),
      {"check":"F4-only train path skips legacy simulator preflight","status":"PASS"}]
    progress=m._load_csv(HERE/"progress.csv"); accounting=m._load_csv(HERE/"accounting.csv")
    performance=m._load_csv(HERE/"performance.csv"); init=m._load_csv(HERE/"initialization.csv")
    state={"runner_started":wall,"cache_hits":0}; sampler=m.ProgressSampler(); ram=m._E04.WinMonitor(); ram.start(); pool=None
    try:
        import multiprocessing as mp
        pool=ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context("spawn"),
          initializer=m.worker_init,initargs=(str(source),str(data),str(HERE)))
        poolcheck=m.check_pool_order(pool,workers)
        m.write_json(HERE/"runtime_preflight.json",{"status":"PASS","pool_order":poolcheck,"simulator_rollouts_dispatched":0})
        best=m.run_one_configuration("F4",s,db,pool,contexts,part,state,sampler,ram,workers,wall,
          progress,HERE/"progress.csv",accounting,performance,{},init,config,wall)
        print(f"F4 seed {s}: complete G0-G9 Train J={best['best']['J']}",flush=True)
    finally:
        if pool: pool.shutdown(wait=True,cancel_futures=False)
        ram.stop()
    audit,perf=finalize(db,part,contexts,started,wall,ram,workers)
    m.write_json(HERE/"complete.json",{"status":"PASS","completed_utc":now(),"positions":a.MAX_TRAIN_POSITIONS,
      "configurations":1,"audit":"PASS","manifest_sha256":sha(HERE/"manifest.json"),
      "selection_lock_sha256":sha(HERE/"selection_lock.json"),"top5_selection_lock_sha256":sha(HERE/"top5_selection_lock.json")})
    control=read(HERE/"run_control_manifest.json"); control.update({"status":"COMPLETE","completed_utc":now(),"audit":"PASS"}); a.write_json(HERE/"run_control_manifest.json",control)
    sums=[f"{sha(p)}  {p.relative_to(HERE).as_posix()}" for p in sorted(HERE.rglob("*"))
      if p.is_file() and p.name not in {"SHA256SUMS","ledger.sqlite","ledger.sqlite-wal","ledger.sqlite-shm","complete.json"}
      and not p.name.startswith("checkpoint_")]
    (HERE/"SHA256SUMS").write_text("\n".join(sums)+"\n",encoding="utf-8")
    db.close(); print(f"AUDIT PASS; bytes={sum(p.stat().st_size for p in HERE.rglob('*') if p.is_file())}",flush=True)
def status():
    f=HERE/"ledger.sqlite"
    if not f.exists(): print("READY; no ledger"); return
    import sqlite3
    c=sqlite3.connect(f)
    result={"runs":c.execute("SELECT run_id,status,next_generation FROM runs").fetchall(),
      "rollout_calls":c.execute("SELECT stage,status,COUNT(*) FROM rollout_calls GROUP BY stage,status").fetchall()}
    c.close()
    progress=HERE/"progress.csv"
    if progress.is_file():
        rows=a._load_csv(progress); result["latest_progress_rows"]=rows[-3:]
    print(json.dumps(result,indent=2))
def main():
    p=argparse.ArgumentParser(); p.add_argument("--mode",required=True,choices=("preflight-only","train","resume","status"))
    workers = cfg()[0]["workers"]
    p.add_argument("--workers",type=int,default=workers); p.add_argument("--source-root",default=str(SRC)); p.add_argument("--data-root",default=str(DATA))
    x=p.parse_args()
    if x.workers != workers: raise ValueError(f"workers must be exactly {workers}")
    if x.mode=="preflight-only":
        r=preflight(Path(x.source_root),Path(x.data_root),x.workers)
        print(f"READY TO RUN: preflight {r['status']}, simulator calls=0, seed={cfg()[1]}",flush=True)
    elif x.mode in ("train","resume"):
        if x.mode=="resume":
            import sqlite3
            db=sqlite3.connect(HERE/"ledger.sqlite")
            found=db.execute("SELECT 1 FROM runs WHERE run_id=?",(f"F4_seed{cfg()[1]}",)).fetchone(); db.close()
            if not found: raise RuntimeError("No checkpoint to resume")
        train(x.mode,Path(x.source_root),Path(x.data_root),x.workers)
    elif x.mode=="status": status()
    else: raise RuntimeError("Use the command printed after training to run the standalone aggregate analysis.")
if __name__=="__main__":
    import multiprocessing as mp
    mp.freeze_support(); main()


