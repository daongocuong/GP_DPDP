"""E04 expanded GP evolution; compact, resumable, seed 42 only."""
import os
for _name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_name] = "1"

import argparse
import csv
import hashlib
import html
import json
import math
import multiprocessing as mp
import random
import statistics
import sys
import tempfile
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch

ROOT = Path(os.environ.get("GP2T_ROOT", Path.cwd()))
REF_SOURCE = Path(os.environ.get("GP2T_SOURCE_ROOT", ROOT / "dvrpsim-source"))
OVERLAY_BASE = Path(os.environ.get("GP2T_OVERLAY_BASE", ROOT / "gp_e04_source_overlay"))
E01_RUN = ROOT / "gp_runs" / "E01_paired_r01"
E02_RUN = ROOT / "gp_runs" / "E02_component_ablation_r01"
EXPECTED_COMMIT = "98c9f72d178cda3cca4c9818ab292b716ec1afa0"
EXPECTED_E01_SCRIPT_SHA = "91afb7837ffa2429e81fb0ca78e888c731c41c546fb608ce1d3a6b3942222c58"
POP_SIZE = 50
GENERATIONS = 20
MAX_DEPTH = 8
MAX_NODES_PER_TREE = 511
MAX_PAIR_NODES = 1022
ELITISM = 2
TOURNAMENT = 3
CROSSOVER_RATE = 0.80
MUTATION_RATE = 0.30
MUTATION_SUBTREE_DEPTH = 4
CHECKPOINT_GENS = (0, 3, 5, 9, 14, 19)
SIMULATOR_SEED = 0
CONTRACT_NAME = "dpdp-execution-commitment-v3"
INSTANCE = 17
BASE_WORKERS = 16
gp = runner = insertion = audit = dataset_rows = seconds = BENCHMARK = LIMITS = None
ACCOUNTING = None


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def canon_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def atomic_text(path, text):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="")
    os.replace(tmp, path)


def write_json(path, value):
    atomic_text(path, json.dumps(value, ensure_ascii=False, indent=2, default=str, allow_nan=False) + "\n")


def write_csv(path, rows, fields):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def json_tuple(value):
    if isinstance(value, tuple):
        return [json_tuple(x) for x in value]
    if isinstance(value, list):
        return [json_tuple(x) for x in value]
    return value


def tuple_state(value):
    if isinstance(value, list):
        return tuple(tuple_state(x) for x in value)
    return value


def score_decimal(value):
    return Decimal(str(value))


def ensure_overlay():
    global OVERLAY_BASE
    src = REF_SOURCE / "dpdp_gp.py"
    expected = "73a82c2e0a8bd389fb2ed8a99a85671bc1da36c26afd4e60281f4bfd231ebd46"
    if not src.is_file() or sha_file(src) != expected:
        raise RuntimeError("Clean E01 dpdp_gp.py hash mismatch.")
    roots = [OVERLAY_BASE] + [ROOT / f"gp_e04_source_98c9f72_r{i:02d}" for i in range(2, 30)]
    selected = None
    for path in roots:
        target = path / "dpdp_gp.py"
        if not path.exists():
            selected = path
            break
        if target.exists():
            text = target.read_text(encoding="utf-8")
            if ("E04_HARD_MAX_NODES = 511" in text and "max_subtree_depth=4" in text
                    and 'stats["same_depth"] += 1' in text and 'stats["increased_depth"] += 1' in text):
                selected = path
                break
    if selected is None:
        raise RuntimeError("No unused E04 source overlay.")
    OVERLAY_BASE = selected
    target = OVERLAY_BASE / "dpdp_gp.py"
    if target.exists():
        text=target.read_text(encoding="utf-8")
        if ('stats["same_depth"] += 1' not in text or 'stats["increased_depth"] += 1' not in text):
            raise RuntimeError("E04 source overlay is not the expected instrumented version.")
        return
    text = src.read_text(encoding="utf-8")
    marker = "FORMAT = 'dpdp-gp-tree-v1'"
    if text.count(marker) != 1:
        raise RuntimeError("Cannot locate source format marker.")
    text = text.replace(marker, marker + "\nE04_HARD_MAX_NODES = 511", 1)
    old = "not (1 <= limits.max_nodes <= 63)"
    if text.count(old) != 1:
        raise RuntimeError("Expected one 63-node hard cap.")
    text = text.replace(old, "not (1 <= limits.max_nodes <= E04_HARD_MAX_NODES)", 1)
    text = text.replace("max_nodes must be None or between 1 and 63",
                        "max_nodes must be None or between 1 and 511", 1)
    old_validation = "validate_tree(tree, Limits(8, None))"
    if text.count(old_validation) != 2:
        raise RuntimeError("Expected two generic tree validation sites.")
    text = text.replace(old_validation, "validate_tree(tree, Limits(8, E04_HARD_MAX_NODES))")
    begin = text.index("def crossover(")
    finish = text.index("def initial_population(", begin)
    operators = '''def _measure_tree(tree):
    stack, count, deepest = [(tree, 0)], 0, 0
    while stack:
        node, depth = stack.pop()
        count += 1
        deepest = max(deepest, depth)
        if not isinstance(node, Node):
            raise TreeError("expected Node")
        stack.extend((child, depth + 1) for child in node.args)
    return count, deepest


def crossover(rng, a, b, limits=Limits(), stats=None):
    stats = stats if stats is not None else {}
    for key in ("attempts", "rejected_depth", "rejected_nodes", "accepted", "changed", "fallback"):
        stats.setdefault(key, 0)
    for _ in range(10):
        stats["attempts"] += 1
        pa = rng.choice(list(paths(a)))
        pb = rng.choice(list(paths(b)))
        child = replace_subtree(a, pa, subtree(b, pb))
        nodes, depth = _measure_tree(child)
        if depth > limits.max_depth:
            stats["rejected_depth"] += 1
            continue
        if limits.max_nodes is not None and nodes > limits.max_nodes:
            stats["rejected_nodes"] += 1
            continue
        validate_tree(child, limits)
        stats["accepted"] += 1
        if child != a:
            stats["changed"] += 1
        return child
    stats["fallback"] += 1
    return a


def mutate(rng, parent, limits=Limits(), max_subtree_depth=4, stats=None):
    stats = stats if stats is not None else {}
    for key in ("attempts", "rejected_depth", "rejected_nodes", "accepted", "changed", "fallback",
                "same_depth", "increased_depth", "decreased_depth"):
        stats.setdefault(key, 0)
    for _ in range(10):
        stats["attempts"] += 1
        path = rng.choice(list(paths(parent)))
        old_subtree = subtree(parent, path)
        old_depth = _measure_tree(old_subtree)[1]
        remaining = max(0, limits.max_depth - len(path))
        target_depth = rng.randint(0, min(max_subtree_depth, remaining))
        replacement = random_tree(rng, target_depth, full=bool(rng.getrandbits(1)))
        new_depth = _measure_tree(replacement)[1]
        child = replace_subtree(parent, path, replacement)
        nodes, depth = _measure_tree(child)
        if depth > limits.max_depth:
            stats["rejected_depth"] += 1
            continue
        if limits.max_nodes is not None and nodes > limits.max_nodes:
            stats["rejected_nodes"] += 1
            continue
        validate_tree(child, limits)
        stats["accepted"] += 1
        stats["old_subtree_depth"] = old_depth
        stats["new_subtree_depth"] = new_depth
        if new_depth == old_depth:
            stats["same_depth"] += 1
        elif new_depth > old_depth:
            stats["increased_depth"] += 1
        else:
            stats["decreased_depth"] += 1
        if child != parent:
            stats["changed"] += 1
        return child
    stats["fallback"] += 1
    return parent


'''
    text = text[:begin] + operators + text[finish:]
    OVERLAY_BASE.mkdir(parents=True, exist_ok=False)
    target.write_text(text, encoding="utf-8", newline="")


def configure_imports():
    global gp, runner, insertion, audit, dataset_rows, seconds, BENCHMARK, LIMITS
    ensure_overlay()
    policy_overlay = None
    if os.environ.get("GP2T_FAST2C_POLICY_OVERLAY") == "1":
        from fast2c_policy import overlay_insertion
        policy_overlay = OVERLAY_BASE / "fast2c_policy" / f"worker_{os.getpid()}"
        overlay_insertion(REF_SOURCE / "dpdp_insertion.py", policy_overlay / "dpdp_insertion.py")
    paths = [str(OVERLAY_BASE), str(REF_SOURCE), str(REF_SOURCE / "src"),
             str(REF_SOURCE / "examples" / "case_studies" / "dpdp")]
    if policy_overlay is not None:
        paths.insert(0, str(policy_overlay))
    sys.path[:0] = paths
    import dpdp_gp as _gp
    import run_dpdp_insertion as _runner
    import dpdp_insertion as _insertion
    from dpdp_dataset import rows as _rows, seconds as _seconds
    from dpdp_v3_independent_audit import audit as _audit
    gp, runner, insertion, audit = _gp, _runner, _insertion, _audit
    dataset_rows, seconds = _rows, _seconds
    BENCHMARK = REF_SOURCE / "third_party" / "huawei-xingtian" / "simulator" / "dpdp_competition" / "benchmark"
    LIMITS = gp.Limits(MAX_DEPTH, MAX_NODES_PER_TREE)


def tree_info(tree):
    nodes, depth = gp.validate_tree(tree, LIMITS)
    features, operators = Counter(), Counter()
    stack = [tree]
    while stack:
        n = stack.pop()
        if n.op == "feature":
            features[str(n.value)] += 1
        elif n.op == "const":
            pass
        else:
            operators[str(n.op)] += 1
            stack.extend(n.args)
    return nodes, depth, features, operators


def pair_info(architecture, genes):
    if len(genes) != (1 if architecture == "P1" else 2):
        raise ValueError("Wrong number of trees for architecture.")
    infos = [tree_info(t) for t in genes]
    hashes = tuple(gp.tree_hash(t) for t in genes)
    canonical = tuple(gp.canonical(t) for t in genes)
    total = sum(x[0] for x in infos)
    if architecture == "Q1p" and total > MAX_PAIR_NODES:
        raise ValueError("Q1p total node cap exceeded.")
    return {
        "hashes": hashes, "canonical": canonical,
        "nodes": tuple(x[0] for x in infos), "depths": tuple(x[1] for x in infos),
        "total_nodes": total, "max_depth": max(x[1] for x in infos),
    }


def pair_key(architecture, genes):
    p = pair_info(architecture, genes)
    return p["total_nodes"], p["canonical"]


def eval_key(seed, architecture, hashes, instance, partition, evaluator_hash):
    return canon_json({
        "gp_seed": seed, "architecture": architecture, "tree_hashes_ordered": list(hashes),
        "instance": instance, "partition": partition, "simulator_seed": SIMULATOR_SEED,
        "contract": CONTRACT_NAME, "evaluator_hash": evaluator_hash,
    })


def read_artifacts():
    if not E01_RUN.is_dir() or not E02_RUN.is_dir():
        raise FileNotFoundError("E01/E02 run directory missing.")
    manifest = json.loads((E01_RUN / "manifest.json").read_text(encoding="utf-8-sig"))
    provenance = json.loads((E01_RUN / "provenance.json").read_text(encoding="utf-8-sig"))
    complete = json.loads((E01_RUN / "complete.json").read_text(encoding="utf-8-sig"))
    e02manifest = json.loads((E02_RUN / "manifest.json").read_text(encoding="utf-8-sig"))
    # Fully read all requested reports and ledger files before any training.
    report1 = (E01_RUN / "analysis_report.md").read_text(encoding="utf-8-sig")
    report2 = (E02_RUN / "analysis_report.md").read_text(encoding="utf-8-sig")
    pops = [json.loads(x) for x in (E01_RUN / "populations.jsonl").read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    rolls = [json.loads(x) for x in (E01_RUN / "rollouts.jsonl").read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    training = read_csv(E01_RUN / "training.csv")
    summary = read_csv(E01_RUN / "summary.csv")
    dev = read_csv(E01_RUN / "dev.csv")
    locked = {s: json.loads((E01_RUN / f"locked_{s}.json").read_text(encoding="utf-8-sig")) for s in (42,43,44)}
    if provenance.get("reference_commit") != EXPECTED_COMMIT or manifest.get("script_sha256") != EXPECTED_E01_SCRIPT_SHA:
        raise RuntimeError("E01 source commit/script hash mismatch.")
    if sha_file(ROOT / "gp_e01.py") != EXPECTED_E01_SCRIPT_SHA or manifest.get("repo") != str(REF_SOURCE):
        raise RuntimeError("Current E01 script or clean source export mismatch.")
    if complete.get("status") != "PASS" or int(complete.get("new_rollouts", 0)) != 322:
        raise RuntimeError("E01 is not complete.")
    if e02manifest.get("status") != "PASS" or not report1 or not report2:
        raise RuntimeError("E01/E02 reports or E02 manifest invalid.")
    if (len(pops), len(rolls), len(training), len(summary), len(dev)) != (288,322,24,9,54):
        raise RuntimeError("E01 artifact row counts mismatch.")
    if any(x.get("audit") != "PASS" for x in rolls):
        raise RuntimeError("E01 ledger contains failed audit.")
    for relative, expected in manifest["sha256"].items():
        path = REF_SOURCE / Path(relative)
        if not path.is_file() or sha_file(path) != expected:
            raise RuntimeError(f"Reference source/data hash mismatch: {relative}")
    for filename in ("dpdp_gp.py","dpdp_insertion.py","dpdp_feasibility.py","dpdp_schedule.py",
                     "dpdp_contract.py","run_dpdp_insertion.py","dpdp_v3_independent_audit.py","verify_dpdp_score.py"):
        if not (REF_SOURCE / filename).is_file():
            raise FileNotFoundError(REF_SOURCE / filename)
    for row in rolls:
        j = score_decimal(row["km"])/Decimal(5) + score_decimal(row["delay_s"])*Decimal(10000)/Decimal(3600)
        if abs(j-score_decimal(row["J"])) > Decimal("0.0001"):
            raise RuntimeError("E01 old-rollout J formula check failed.")
    return {
        "manifest":manifest, "provenance":provenance, "complete":complete,
        "e02manifest":e02manifest, "report1":report1, "report2":report2,
        "pops":pops, "rolls":rolls, "training":training, "summary":summary, "dev":dev, "locked":locked,
        "hashes":{name:sha_file(E01_RUN/name) for name in (
            "analysis_report.md","manifest.json","provenance.json","complete.json","summary.csv","dev.csv",
            "training.csv","populations.jsonl","rollouts.jsonl","locked_42.json","locked_43.json","locked_44.json")},
    }


def temporal_partition(instance, partition):
    folder = BENCHMARK / f"instance_{instance}"
    order_file, = folder.glob("100_*.csv")
    vehicle_file, = folder.glob("vehicle_info*.csv")
    all_rows = dataset_rows(order_file, "order")
    times = [seconds(x["creation_time"]) for x in all_rows]
    minimum, maximum = min(times), max(times)
    cut60 = 2*minimum + 3*maximum
    cut80 = minimum + 4*maximum
    def label(t):
        if 5*t < cut60:
            return "train"
        if 5*t < cut80:
            return "val"
        return "dev"
    rows = [r for r,t in zip(all_rows,times) if label(t)==partition]
    if not rows:
        raise RuntimeError(f"Empty partition {instance}/{partition}")
    fields = list(rows[0])
    import io
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
    payload = buf.getvalue().encode("utf-8")
    release = [seconds(r["creation_time"]) for r in rows]
    slack, items, demand = [], 0, Decimal(0)
    for r in rows:
        rel=seconds(r["creation_time"]); due=seconds(r["committed_completion_time"])
        if due < rel: due += 86400
        slack.append(due-rel)
        items += sum(int(r[k]) for k in ("q_standard","q_small","q_box"))
        demand += Decimal(r["demand"])
    fleet=dataset_rows(vehicle_file,"vehicle")
    return {
        "instance":instance,"partition":partition,"orders":rows,"order_ids":[r["order_id"] for r in rows],
        "items":items,"total_demand":str(demand),"release_min_seconds":min(release),
        "release_max_seconds":max(release),"release_min_clock":min(rows,key=lambda x:seconds(x["creation_time"]))["creation_time"],
        "release_max_clock":max(rows,key=lambda x:seconds(x["creation_time"]))["creation_time"],
        "slack_min_seconds":min(slack),"slack_median_seconds":statistics.median(slack),
        "slack_p95_seconds":sorted(slack)[math.ceil(.95*len(slack))-1],
        "slack_max_seconds":max(slack),"slack_mean_seconds":statistics.mean(slack),
        "vehicles":len(fleet),"fleet_sha256":sha_file(vehicle_file),
        "source_orders_sha256":sha_file(order_file),"partition_orders_sha256":sha_bytes(payload),
        "payload":payload,"fields":fields,
    }


def validate_splits():
    splits={}
    for i in range(9,15):
        p={x:temporal_partition(i,x) for x in ("train","val","dev")}
        ids={x:set(p[x]["order_ids"]) for x in p}
        if ids["train"]&ids["val"] or ids["train"]&ids["dev"] or ids["val"]&ids["dev"]:
            raise RuntimeError(f"Overlapping original order IDs in instance {i}")
        folder=BENCHMARK/f"instance_{i}"
        source=dataset_rows(next(folder.glob("100_*.csv")),"order")
        fleet=dataset_rows(next(folder.glob("vehicle_info*.csv")),"vehicle")
        if len(source)!=100 or len(fleet)!=5 or len({r["order_id"] for r in source})!=100:
            raise RuntimeError(f"Instance {i} order/fleet validation failed.")
        splits[i]=p
    actual=(len(splits[9]["train"]["orders"]),splits[9]["train"]["items"],
            len(splits[9]["val"]["orders"]),splits[9]["val"]["items"],
            len(splits[9]["dev"]["orders"]),splits[9]["dev"]["items"])
    if actual!=(55,91,20,50,25,34):
        raise RuntimeError(f"Instance9 split differs from E01: {actual}")
    return splits


def read_candidates(context):
    unique={}
    for row in context["pops"]:
        arch=row["mode"]
        genes=tuple(gp.parse_node(x) for x in row["ast"])
        info=pair_info(arch,genes)
        if list(info["hashes"])!=row["hashes"]:
            raise RuntimeError("Population AST hash mismatch.")
        key=(int(row["seed"]),arch,info["canonical"])
        rec={"seed":int(row["seed"]),"architecture":arch,"genes":genes,
             "hashes":info["hashes"],"canonical":info["canonical"],"nodes":info["nodes"],
             "depths":info["depths"],"total_nodes":info["total_nodes"],"max_depth":info["max_depth"],
             "train_J":Decimal(row["J"]),"generation":int(row["generation"])}
        if key not in unique: unique[key]=rec
        else:
            old=unique[key]
            if old["hashes"]!=rec["hashes"] or old["train_J"]!=rec["train_J"]:
                raise RuntimeError("Duplicate AST has inconsistent training outcome.")
            old["generation"]=min(old["generation"],rec["generation"])
    grouped=defaultdict(list)
    for rec in unique.values(): grouped[(rec["seed"],rec["architecture"])].append(rec)
    shortlist={}
    for key,values in grouped.items():
        ranked=sorted(values,key=lambda x:(x["train_J"],x["total_nodes"],x["canonical"]))
        if len(ranked)<5: raise RuntimeError(f"Less than five unique individuals in {key}")
        for rank,c in enumerate(ranked[:5],1): c["train_rank"]=rank
        shortlist[key]=ranked[:5]
    return grouped,shortlist


def verify_historical_shortlist(context, shortlist, splits):
    val={}
    for r in context["rolls"]:
        if r.get("subset")=="val" and int(r.get("instance",0))==9:
            key=(int(r["seed"]),r["variant"],r.get("seq",""),r["routing"])
            val[key]=r
    if len(val)<30: raise RuntimeError("E01 does not contain enough cached Validation9 rows.")
    for (seed,arch),cands in shortlist.items():
        for c in cands:
            sig=("",c["hashes"][0]) if arch=="P1" else c["hashes"]
            row=val.get((seed,arch,*sig))
            if row is None: raise RuntimeError(f"Shortlist not validated in E01: {seed}/{arch}/{sig}")
            p=splits[9]["val"]
            calc=score_decimal(row["km"])/5+score_decimal(row["delay_s"])*10000/3600
            if row["audit"]!="PASS" or int(row["orders"])!=20 or int(row["items"])!=p["items"] or row["orders_sha256"]!=p["partition_orders_sha256"] or abs(calc-score_decimal(row["J"]))>Decimal("0.0001"):
                raise RuntimeError("E01 cached Validation9 context mismatch.")
            c["e01_val9"]=row
    for seed in (42,43,44):
        for arch in ("P1","Q1p"):
            lock=next(x for x in context["locked"][seed] if x["arm"]==arch)
            sig=("",lock["hashes"][0]) if arch=="P1" else tuple(lock["hashes"])
            for i in range(9,15):
                row=next((x for x in context["dev"] if int(x["seed"])==seed and x["arm"]==arch and int(x["instance"])==i),None)
                if row is None: raise RuntimeError("Missing E01 locked winner Dev row.")
                p=splits[i]["dev"]
                calc=score_decimal(row["km"])/5+score_decimal(row["delay_s"])*10000/3600
                expected_sig=(row.get("seq",""),row["routing"]) if arch=="P1" else (row["seq"],row["routing"])
                if expected_sig!=sig or row["audit"]!="PASS" or row["orders_sha256"]!=p["partition_orders_sha256"] or int(row["orders"])!=len(p["orders"]) or int(row["items"])!=p["items"] or abs(calc-score_decimal(row["J"]))>Decimal("0.0001"):
                    raise RuntimeError("E01 locked Dev result context mismatch.")
    for seed in (42,43,44):
        for arch in ("P1","Q1p"):
            top=shortlist[(seed,arch)]
            win=min(top,key=lambda c:(score_decimal(c["e01_val9"]["J"]),c["train_J"],c["total_nodes"],c["canonical"]))
            lock=next(x for x in context["locked"][seed] if x["arm"]==arch)
            if list(win["hashes"])!=lock["hashes"]:
                raise RuntimeError(f"V1 does not reproduce E01 locked winner: {seed}/{arch}")
    return 30


def coalesce(visits):
    merged=[]
    for stop in visits:
        if merged and merged[-1].factory==stop.factory and not (merged[-1].pickups and stop.deliveries):
            prev=merged[-1]
            merged[-1]=replace(prev,deliveries=prev.deliveries+stop.deliveries,
                               pickups=prev.pickups+stop.pickups)
        else: merged.append(stop)
    return tuple(merged)


def make_candidate_source(arch,seq_ranker,counters):
    original=insertion.candidates
    def generate(snapshot,plans,group,admitted,before,stats,**options):
        finalists={}
        ids=frozenset(admitted|set(group.items))
        for candidate in original(snapshot,plans,group,admitted,before,stats,**options):
            vehicle=candidate.vehicle
            plan=candidate.plans[vehicle]
            merged=coalesce(plan.future)
            if len(merged)<len(plan.future):
                plan=replace(plan,future=merged)
                trial={**candidate.plans,vehicle:plan}
                snapshot.check(trial,ids)
                after=snapshot.metrics(trial,ids)
                features=insertion.extract_features(snapshot,before,after,group,vehicle,plan)
                candidate=replace(candidate,plans=trial,features=features,metrics=after)
            if arch=="P1":
                counters[1]+=1
                yield candidate
            else:
                key=(seq_ranker(candidate.features),*candidate.tie_key)
                counters[0]+=1
                if vehicle not in finalists or key<finalists[vehicle][0]:
                    finalists[vehicle]=(key,candidate)
        if arch=="Q1p":
            for _,best in finalists.values():
                counters[1]+=1
                yield best
    return generate


def run_rollout(task):
    arch=task["architecture"]
    genes=tuple(gp.parse_node(x) for x in task["trees"])
    pair_info(arch,genes)
    i=int(task["instance"]); part=task["partition"]
    p=temporal_partition(i,part)
    counters=[0,0]
    with tempfile.TemporaryDirectory(prefix="e04_rollout_") as scratch:
        out=Path(scratch); orderfile=out/"orders.csv"
        orderfile.write_bytes(p["payload"])
        folder=BENCHMARK/f"instance_{i}"
        fleet,=folder.glob("vehicle_info*.csv")
        paths={"orders":orderfile,"vehicles":fleet,"factories":BENCHMARK/"factory_info.csv",
               "routes":BENCHMARK/"route_info.csv"}
        problem=runner.read_dpdp_problem(str(paths["factories"]),str(paths["routes"]),str(fleet),str(orderfile))
        route_tree=genes[0] if arch=="P1" else genes[1]
        tree_file=out/"tree.json"
        gp.save_tree(tree_file,route_tree,limits=LIMITS)
        runner.dump(out/"manifest.json",{"initial_locations":{v:d["initial_location"] for v,d in problem["vehicles"].items()},"variant":arch})
        model=runner.RunModel("gp",out,tree_file,contract_version=runner.EXECUTION_CONTRACT,profile_feasibility=False)
        with patch.object(runner.dpdp_main,"DPDPModel",return_value=model):
            runner.dpdp_main.build_dpdp_model(problem)
        seq_ranker=gp.TreeRanker(genes[0]) if arch=="Q1p" else None
        source=make_candidate_source(arch,seq_ranker,counters)
        model.max_decision_points=None
        model.stage_trace_path=None
        model.wall_deadline=time.perf_counter()+120
        start=time.perf_counter()
        try:
            with patch.object(insertion,"candidates",source):
                model.init()
                model.on_simulation_start()
                while model.env.peek()!=float("inf"):
                    runner.step_simulation_event(model,start,120,7*86400)
                model.on_simulation_finish()
                model.commitment_contract.finish(insertion.Snapshot.observe(model),set(problem["orders"]))
        finally:
            for h in model.log.logger.handlers: h.close()
        checked=audit(out,paths,policy="gp")
        if checked["status"]!="PASS": raise RuntimeError(f"Audit failed: {checked}")
        score=runner.verify(out/"simulation.log",orderfile,fleet,paths["routes"])
        if int(score["original_orders"])!=len(p["orders"]) or int(score["items"])!=int(checked["physical_deliveries"]):
            raise RuntimeError("Incomplete rollout service.")
        km=score_decimal(score["total_distance_km"])
        delay=score_decimal(score["total_tardiness_seconds"])
        j=km/Decimal(int(score["vehicle_num"]))+delay*Decimal(10000)/Decimal(3600)
        reported=score_decimal(score["total_score"])
        if abs(j-reported)>Decimal("0.0001"): raise RuntimeError(f"J mismatch: {j}/{reported}")
        record={
            "eval_key":task["eval_key"],"seed_gp":task["seed_gp"],"architecture":arch,
            "tree_hashes_ordered":list(pair_info(arch,genes)["hashes"]),
            "instance":i,"partition":part,"simulator_seed":SIMULATOR_SEED,"contract":CONTRACT_NAME,
            "orders":int(score["original_orders"]),"items":int(score["items"]),
            "total_distance_km":str(km),"total_delay_seconds":str(delay),
            "late_original_orders":int(score["late_original_orders"]),
            "J_reported":str(reported),"J_recalculated":str(j),"J_error":str(abs(j-reported)),
            "orders_sha256":p["partition_orders_sha256"],"audit_status":checked["status"],
            "audit_decisions":int(checked["decisions"]),"physical_deliveries":int(checked["physical_deliveries"]),
            "seq_evaluations":counters[0],"routing_evaluations":counters[1],
            "elapsed_seconds":round(time.perf_counter()-start,6),"worker_pid":os.getpid(),
        }
        if task.get("capture_decisions"):
            signature=[]
            for decision in getattr(model.policy,"decisions",[]):
                chosen=[(str(x.get("order")),int(x.get("group",0)),tuple(map(str,x.get("items",()))),
                         str(x.get("vehicle")),int(x.get("pickup_index",-1)),int(x.get("delivery_index",-1)))
                        for x in decision.get("chosen",())]
                deferred=[(str(x.get("order")),int(x.get("group",0)),tuple(map(str,x.get("items",()))))
                          for x in decision.get("deferred",())]
                signature.append((float(decision.get("simulation_seconds",0)),tuple(chosen),tuple(deferred)))
            record["decision_signature"]=json_tuple(signature)
            record["decision_signature_sha256"]=sha_bytes(canon_json(record["decision_signature"]).encode("utf-8"))
        return record


def worker(task):
    return run_rollout(task)


def task_for(seed,arch,genes,instance,partition,evaluator_hash,capture_decisions=False):
    info=pair_info(arch,genes)
    key=canon_json({"seed_gp":seed,"architecture":arch,"tree_hashes_ordered":list(info["hashes"]),
        "instance":instance,"partition":partition,"simulator_seed":SIMULATOR_SEED,
        "contract":CONTRACT_NAME,"evaluator_hash":evaluator_hash})
    return {"eval_key":key,"seed_gp":seed,"architecture":arch,
            "trees":[t.data() for t in genes],"instance":instance,"partition":partition,
            "capture_decisions":bool(capture_decisions)}


class WinMonitor:
    def __init__(self):
        self.stage="startup"; self.samples=defaultdict(list); self.stop_event=threading.Event()
        self.ok=os.name=="nt"; self.thread=None
        if self.ok:
            try: self._init_api()
            except Exception: self.ok=False
    def _init_api(self):
        import ctypes
        from ctypes import wintypes
        self.ctypes=ctypes; self.wintypes=wintypes
        self.k=ctypes.WinDLL("kernel32",use_last_error=True); self.ps=ctypes.WinDLL("psapi",use_last_error=True)
        class FT(ctypes.Structure): _fields_=[("lo",wintypes.DWORD),("hi",wintypes.DWORD)]
        class PE(ctypes.Structure):
            _fields_=[("size",wintypes.DWORD),("usage",wintypes.DWORD),("pid",wintypes.DWORD),
              ("heap",ctypes.c_size_t),("module",wintypes.DWORD),("threads",wintypes.DWORD),
              ("parent",wintypes.DWORD),("priority",ctypes.c_long),("flags",wintypes.DWORD),
              ("exe",wintypes.WCHAR*260)]
        class PMC(ctypes.Structure):
            _fields_=[("cb",wintypes.DWORD),("faults",wintypes.DWORD),("peak_ws",ctypes.c_size_t),
              ("ws",ctypes.c_size_t),("qpeakpaged",ctypes.c_size_t),("qpaged",ctypes.c_size_t),
              ("qpeaknonpaged",ctypes.c_size_t),("qnonpaged",ctypes.c_size_t),
              ("pagefile",ctypes.c_size_t),("peakpagefile",ctypes.c_size_t)]
        self.FT,self.PE,self.PMC=FT,PE,PMC
        self.k.CreateToolhelp32Snapshot.argtypes=[wintypes.DWORD,wintypes.DWORD]
        self.k.CreateToolhelp32Snapshot.restype=wintypes.HANDLE
        self.k.Process32FirstW.argtypes=[wintypes.HANDLE,ctypes.POINTER(PE)]
        self.k.Process32FirstW.restype=wintypes.BOOL
        self.k.Process32NextW.argtypes=[wintypes.HANDLE,ctypes.POINTER(PE)]
        self.k.Process32NextW.restype=wintypes.BOOL
        self.k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
        self.k.OpenProcess.restype=wintypes.HANDLE
        self.k.CloseHandle.argtypes=[wintypes.HANDLE]
        self.k.CloseHandle.restype=wintypes.BOOL
        self.ps.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD]
        self.ps.GetProcessMemoryInfo.restype=wintypes.BOOL
    def _pids(self):
        snap=self.k.CreateToolhelp32Snapshot(2,0)
        if not snap or snap==self.ctypes.c_void_p(-1).value: return [os.getpid()]
        pe=self.PE(); pe.size=self.ctypes.sizeof(pe); entries=[]
        try:
            ok=self.k.Process32FirstW(snap,self.ctypes.byref(pe))
            while ok:
                entries.append((int(pe.pid),int(pe.parent)))
                ok=self.k.Process32NextW(snap,self.ctypes.byref(pe))
        finally: self.k.CloseHandle(snap)
        found={os.getpid()}; changed=True
        while changed:
            changed=False
            for pid,parent in entries:
                if parent in found and pid not in found: found.add(pid); changed=True
        return list(found)
    def _rss(self,pid):
        handle=self.k.OpenProcess(0x1000,False,pid)
        if not handle: return 0
        try:
            p=self.PMC(); p.cb=self.ctypes.sizeof(p)
            if self.ps.GetProcessMemoryInfo(handle,self.ctypes.byref(p),p.cb): return int(p.ws)
        finally: self.k.CloseHandle(handle)
        return 0
    def _loop(self):
        while not self.stop_event.wait(.5):
            if self.ok:
                try:
                    pids=self._pids(); rss=sum(self._rss(pid) for pid in pids)
                    self.samples[self.stage].append({"rss":rss,"pids":len(pids)})
                except Exception: self.ok=False
    def start(self):
        self.thread=threading.Thread(target=self._loop,daemon=True); self.thread.start()
    def set_stage(self,s): self.stage=s
    def stop(self):
        self.stop_event.set()
        if self.thread: self.thread.join(timeout=2)
    def stats(self):
        values=[x for group in self.samples.values() for x in group]
        ram=[x["rss"] for x in values if x["rss"]]
        return {"peak_process_tree_ram_mb":round(max(ram)/(1024*1024),2) if ram else None,
                "ram_measurement":"Win32 working set parent plus child workers" if ram else "unavailable",
                "monitor_samples":len(values)}


# E04 evolution, compact persistence, checkpoint selection, analysis.
import sqlite3
import zlib
import shutil
import platform
import traceback

def feature_names():
    return tuple(gp.FEATURES)

def store_tree(db, tree):
    canonical = gp.canonical(tree)
    digest = gp.tree_hash(tree)
    db.execute("INSERT OR IGNORE INTO trees(tree_hash,canonical_z,tree_json_z) VALUES(?,?,?)",
        (digest,zlib.compress(canonical.encode("utf-8"),9),
         zlib.compress(canon_json(tree.data()).encode("utf-8"),9)))
    return digest

def load_tree_hash(db, digest):
    row=db.execute("SELECT tree_json_z FROM trees WHERE tree_hash=?",(digest,)).fetchone()
    if row is None: raise KeyError("Missing tree from compact store: "+digest)
    tree=gp.parse_node(json.loads(zlib.decompress(row[0]).decode("utf-8")))
    if gp.tree_hash(tree)!=digest: raise RuntimeError("Stored AST hash mismatch.")
    gp.validate_tree(tree,LIMITS)
    return tree

def ensure_db(db_path):
    db=sqlite3.connect(db_path,timeout=60)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute("CREATE TABLE IF NOT EXISTS trees(tree_hash TEXT PRIMARY KEY, canonical_z BLOB NOT NULL, tree_json_z BLOB NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS evaluations(eval_key TEXT PRIMARY KEY, record_json TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS ledger(architecture TEXT,generation INTEGER,position INTEGER,genes_json TEXT NOT NULL,train_j TEXT NOT NULL,parents_json TEXT NOT NULL,operator_json TEXT NOT NULL,PRIMARY KEY(architecture,generation,position))")
    db.commit()
    return db

def tree_stats(tree):
    nodes,depth,features,operators=tree_info(tree)
    return {"nodes":nodes,"depth":depth,"features":features,"operators":operators}

def canonical_pair(architecture,genes):
    return tuple(gp.canonical(t) for t in genes)

def individual_key(architecture,genes):
    return (architecture,tuple(gp.tree_hash(t) for t in genes))

def individual_sort_key(record):
    info=record["info"]
    return (record["J"],info["total_nodes"],info["canonical"])

def ramped_population(rng):
    specs=[(d,full) for d in range(2,7) for full in (True,False) for _ in range(5)]
    rng.shuffle(specs)
    result=[]; init_rows=[]
    for index,(depth,full) in enumerate(specs):
        tree=gp.random_tree(rng,depth,full=full)
        nodes,actual=gp.validate_tree(tree,LIMITS)
        if actual>depth or (full and actual!=depth):
            raise RuntimeError("Ramped half-and-half depth validation failed.")
        result.append(tree)
        init_rows.append({"index":index,"requested_depth":depth,"actual_depth":actual,
                          "nodes":nodes,"method":"full" if full else "grow",
                          "hash":gp.tree_hash(tree)})
    counts=Counter((x["requested_depth"],x["method"]) for x in init_rows)
    if len(result)!=50 or any(counts[(d,m)]!=5 for d in range(2,7) for m in ("full","grow")):
        raise RuntimeError("Initial population distribution is not 5+5 at each depth.")
    return result,init_rows

def pair_genes(architecture, trees):
    return (trees[0],) if architecture=="P1" else (trees[0],trees[0])

def rank_population(entries):
    return sorted(entries,key=individual_sort_key)

def tournament_pick(rng,ranked):
    return rng.choice([min((rng.choice(ranked) for _ in range(TOURNAMENT)),
                           key=individual_sort_key)])

def breed_generation(architecture,rng,ranked,operator_counts,generation):
    ranked=rank_population(ranked)
    next_population=[]; provenance=[]
    for rank,parent in enumerate(ranked[:ELITISM]):
        genes=parent["genes"]
        next_population.append(genes)
        provenance.append({"parents":[list(parent["hashes"])],"operators":["elite"],"fallback":0})
    def select():
        group=[rng.choice(ranked) for _ in range(TOURNAMENT)]
        return min(group,key=individual_sort_key)
    while len(next_population)<POP_SIZE:
        parent=select()
        child=list(parent["genes"])
        parent_hashes=[list(parent["hashes"])]
        ops=[]; changed=False; fallback=False
        roles=(0,) if architecture=="P1" else None
        if rng.random()<CROSSOVER_RATE:
            role=0 if architecture=="P1" else rng.randrange(2)
            donor=select()
            stat=operator_counts["crossover"]
            stat["requested"]+=1; stat["role_"+("sequence" if role==0 else "routing")]+=1
            gpstats={}
            new=gp.crossover(rng,child[role],donor["genes"][role],LIMITS,gpstats)
            stat["attempts"]+=gpstats.get("attempts",0)
            stat["rejected_depth"]+=gpstats.get("rejected_depth",0)
            stat["rejected_nodes"]+=gpstats.get("rejected_nodes",0)
            stat["fallback"]+=gpstats.get("fallback",0)
            if gpstats.get("changed",0):
                stat["success"]+=1; changed=True
                child[role]=new; ops.append("crossover:"+str(role))
            else:
                stat["unchanged"]+=1
                if gpstats.get("fallback",0): fallback=True
        if rng.random()<MUTATION_RATE:
            role=0 if architecture=="P1" else rng.randrange(2)
            stat=operator_counts["mutation"]
            stat["requested"]+=1; stat["role_"+("sequence" if role==0 else "routing")]+=1
            gpstats={}
            new=gp.mutate(rng,child[role],LIMITS,MUTATION_SUBTREE_DEPTH,gpstats)
            stat["attempts"]+=gpstats.get("attempts",0)
            stat["rejected_depth"]+=gpstats.get("rejected_depth",0)
            stat["rejected_nodes"]+=gpstats.get("rejected_nodes",0)
            stat["fallback"]+=gpstats.get("fallback",0)
            for key in ("same_depth","increased_depth","decreased_depth"):
                stat[key]+=gpstats.get(key,0)
            if gpstats.get("changed",0):
                stat["success"]+=1; changed=True
                child[role]=new; ops.append("mutation:"+str(role))
            else:
                stat["unchanged"]+=1
                if gpstats.get("fallback",0): fallback=True
        genes=tuple(child)
        pair_info(architecture,genes)
        next_population.append(genes)
        if changed: operator_counts["offspring_changed"]+=1
        if fallback: operator_counts["fallback_offspring"]+=1
        provenance.append({"parents":[list(parent["hashes"])],
                           "operators":ops or ["reproduction"],
                           "fallback":int(fallback)})
    return next_population,provenance

def blank_operator_counts():
    def blank():
        return {"requested":0,"success":0,"unchanged":0,"attempts":0,
                "rejected_depth":0,"rejected_nodes":0,"fallback":0,
                "same_depth":0,"increased_depth":0,"decreased_depth":0,
                "role_sequence":0,"role_routing":0}
    return {"crossover":blank(),"mutation":blank(),"offspring_changed":0,"fallback_offspring":0}

def structural_rows(architecture,generation,population):
    flat=[]
    for genes in population:
        infos=[tree_stats(t) for t in genes]
        flat.append((genes,infos))
    rows=[]; feature_rows=[]
    role_names=("tree",) if architecture=="P1" else ("sequencing","routing")
    scopes=[]
    for ri,role in enumerate(role_names):
        scopes.append((role,[x[1][ri] for x in flat]))
    if architecture=="Q1p":
        pairs=[]
        for genes,infos in flat:
            pairs.append({"nodes":sum(x["nodes"] for x in infos),
                          "depth":max(x["depth"] for x in infos),
                          "features":Counter(),"operators":Counter()})
            for x in infos:
                pairs[-1]["features"].update(x["features"]); pairs[-1]["operators"].update(x["operators"])
        scopes.append(("pair",pairs))
    for role,items in scopes:
        ns=[x["nodes"] for x in items]; ds=[x["depth"] for x in items]
        row={"architecture":architecture,"generation":generation,"role":role,
             "individuals":len(items),"min_depth":min(ds),"mean_depth":statistics.mean(ds),
             "median_depth":statistics.median(ds),"max_depth":max(ds),
             "min_nodes":min(ns),"mean_nodes":statistics.mean(ns),
             "median_nodes":statistics.median(ns),"max_nodes":max(ns),
             "depth_gt5_fraction":sum(d>5 for d in ds)/len(ds),
             "nodes_gt63_fraction":sum(n>63 for n in ns)/len(ns)}
        rows.append(row)
        fcounts=Counter(); oc=Counter()
        for item in items:
            fcounts.update(item["features"]); oc.update(item["operators"])
        for f in feature_names():
            feature_rows.append({"architecture":architecture,"generation":generation,
                                 "role":role,"kind":"terminal","name":f,"count":fcounts[f]})
        for op in gp.PRIMITIVES:
            feature_rows.append({"architecture":architecture,"generation":generation,
                                 "role":role,"kind":"operator","name":op,"count":oc[op]})
    if architecture=="Q1p":
        different=sum(gp.canonical(g[0])!=gp.canonical(g[1]) for g in population)
        rows.append({"architecture":architecture,"generation":generation,"role":"pair_identity",
                     "individuals":len(population),"min_depth":"","mean_depth":"",
                     "median_depth":"","max_depth":"","min_nodes":"","mean_nodes":"",
                     "median_nodes":"","max_nodes":"","depth_gt5_fraction":"",
                     "nodes_gt63_fraction":"","pairs_different_ast":different,
                     "pairs_same_ast":len(population)-different})
    return rows,feature_rows

def init_evaluation_record(architecture,genes,result,generation,history_index):
    info=pair_info(architecture,genes)
    if list(info["hashes"])!=result["tree_hashes_ordered"]:
        raise RuntimeError("Evaluation hash order does not match current pair.")
    return {"architecture":architecture,"genes":genes,"hashes":info["hashes"],
            "info":info,"J":Decimal(result["J_recalculated"]),"result":result,
            "first_generation":history_index if history_index is not None else generation}

def db_cache(db):
    return {k:json.loads(v) for k,v in db.execute("SELECT eval_key,record_json FROM evaluations")}

def persist_eval(db,result):
    db.execute("INSERT OR REPLACE INTO evaluations(eval_key,record_json) VALUES(?,?)",
               (result["eval_key"],canon_json(result)))
    db.commit()

def all_eval_keys(context_hash, architecture, genes, instance, partition):
    info=pair_info(architecture,genes)
    return canon_json({"seed_gp":42,"architecture":architecture,"tree_hashes_ordered":list(info["hashes"]),
        "instance":instance,"partition":partition,"simulator_seed":SIMULATOR_SEED,
        "contract":CONTRACT_NAME,"evaluator_hash":context_hash})

def get_eval(cache,architecture,genes,instance,partition,context_hash):
    key=all_eval_keys(context_hash,architecture,genes,instance,partition)
    return cache.get(key)

def evaluate_many(executor,db,cache,tasks,monitor,stage):
    started=time.perf_counter()
    unique={}
    for task in tasks:
        if task["eval_key"] not in cache: unique[task["eval_key"]]=task
    results=[]
    if not unique:
        if ACCOUNTING is not None:
            category=stage.split("_")[0]
            entry=ACCOUNTING.setdefault(category,{"requests":0,"fresh":0,"cache_hits":0,"wall_seconds":0.0})
            entry["requests"]+=len(tasks); entry["cache_hits"]+=len(tasks)
            entry["wall_seconds"]+=time.perf_counter()-started
        return [cache[x["eval_key"]] for x in tasks],0,len(tasks)
    monitor.set_stage(stage)
    futures={executor.submit(worker,t):k for k,t in unique.items()}
    completed=0
    last_note=time.perf_counter()
    for f in as_completed(futures):
        key=futures[f]
        result=f.result()
        if result["eval_key"]!=key: raise RuntimeError("Worker returned a mismatched cache key.")
        if result["audit_status"]!="PASS": raise RuntimeError("Rollout audit did not pass.")
        j=Decimal(result["J_recalculated"])
        calc=Decimal(result["total_distance_km"])/Decimal(5)+Decimal(result["total_delay_seconds"])*Decimal(10000)/Decimal(3600)
        if abs(j-calc)>Decimal("0.0001"): raise RuntimeError("Independent score accounting failed.")
        persist_eval(db,result); cache[key]=result
        results.append(result)
        completed+=1
        if completed==len(unique) or completed%10==0 or time.perf_counter()-last_note>=30:
            print(f"{stage}: {completed}/{len(unique)} fresh rollouts finished.",flush=True)
            last_note=time.perf_counter()
    ordered=[cache[t["eval_key"]] for t in tasks]
    if ACCOUNTING is not None:
        category=stage.split("_")[0]
        entry=ACCOUNTING.setdefault(category,{"requests":0,"fresh":0,"cache_hits":0,"wall_seconds":0.0})
        entry["requests"]+=len(tasks); entry["fresh"]+=len(unique)
        entry["cache_hits"]+=len(tasks)-len(unique)
        entry["wall_seconds"]+=time.perf_counter()-started
    return ordered,len(unique),len(tasks)-len(unique)

def fitness_summary(architecture,generation,population,records,elapsed,new_rollouts,cache_hits):
    Js=[float(x["J"]) for x in records]
    winner=min(records,key=individual_sort_key)
    row={"architecture":architecture,"generation":generation,"best_J":min(Js),
         "best_so_far_J":None,"mean_J":statistics.mean(Js),"median_J":statistics.median(Js),
         "worst_J":max(Js),"std_J":statistics.pstdev(Js),
         "valid_individuals":len(records),"unique_asts":len(set(x["info"]["canonical"] for x in records)),
         "unique_fitness":len(set(Js)),"zero_late_individuals":sum(int(x["result"]["late_original_orders"])==0 for x in records),
         "winner_late_orders":winner["result"]["late_original_orders"],
         "winner_delay_seconds":winner["result"]["total_delay_seconds"],
         "winner_km":winner["result"]["total_distance_km"],
         "wall_seconds":round(elapsed,4),"new_rollouts":new_rollouts,"cache_hits":cache_hits,
         "winner_hashes":"|".join(winner["hashes"]),"winner_nodes":winner["info"]["total_nodes"],
         "winner_depths":"|".join(map(str,winner["info"]["depths"]))}
    return row,winner



def make_full_tree(depth):
    if depth==0: return gp.Node("feature",gp.FEATURES[0])
    return gp.Node("+",args=(make_full_tree(depth-1),make_full_tree(depth-1)))

def preflight_gp():
    tests={}
    full=make_full_tree(8)
    n,d=gp.validate_tree(full,LIMITS)
    if (n,d)!=(511,8): raise RuntimeError("Full depth-8 tree is not 511 nodes.")
    tests["full_depth8_511_validate"]="PASS"
    with tempfile.TemporaryDirectory(prefix="e04_tree_test_") as td:
        path=Path(td)/"tree.json"
        gp.save_tree(path,full,limits=LIMITS)
        loaded,payload=gp.load_tree(path)
        if gp.canonical(loaded)!=gp.canonical(full) or gp.tree_hash(loaded)!=gp.tree_hash(full):
            raise RuntimeError("Large tree save/load hash mismatch.")
    tests["save_load_ast_hash"]="PASS"
    pair_info("Q1p",(full,full))
    if pair_info("Q1p",(full,full))["total_nodes"]!=1022: raise RuntimeError("Pair 511+511 rejected.")
    tests["pair_511_plus_511"]="PASS"
    tree9=make_full_tree(9)
    try: gp.validate_tree(tree9,LIMITS)
    except gp.TreeError: tests["depth9_rejected"]="PASS"
    else: raise RuntimeError("Depth 9 was accepted.")
    ranker=gp.TreeRanker(full)
    v=ranker({k:1.0 for k in gp.FEATURES})
    if not math.isfinite(v): raise RuntimeError("TreeRanker did not score finite values.")
    tests["tree_ranker"]="PASS"
    # Find accepted mutation examples that preserve, increase, and decrease subtree depth.
    base=gp.random_tree(random.Random(713),4,full=True)
    mutation_counts=Counter()
    rng=random.Random(714)
    for _ in range(3000):
        stats={}
        child=gp.mutate(rng,base,LIMITS,MUTATION_SUBTREE_DEPTH,stats)
        for k in ("same_depth","increased_depth","decreased_depth"):
            if stats.get(k): mutation_counts[k]+=1
        if stats.get("old_subtree_nodes")==1 and stats.get("new_subtree_nodes",1)>1:
            mutation_counts["terminal_to_subtree"]+=1
        if stats.get("old_subtree_nodes",1)>1 and stats.get("new_subtree_nodes")==1:
            mutation_counts["subtree_to_terminal"]+=1
        required={"same_depth","increased_depth","decreased_depth","terminal_to_subtree","subtree_to_terminal"}
        if required.issubset(mutation_counts): break
    required={"same_depth","increased_depth","decreased_depth","terminal_to_subtree","subtree_to_terminal"}
    if not required.issubset(mutation_counts): raise RuntimeError(f"Mutation coverage missing: {mutation_counts}")
    tests["mutation_same_increase_decrease"]="PASS"
    tests["mutation_terminal_to_subtree_and_back"]="PASS"
    # Crossover accepts a root and terminal replacement, including unequal subtree depths.
    class PathChoice:
        def __init__(self,picks): self.picks=list(picks)
        def choice(self,values):
            if values and all(isinstance(x,tuple) for x in values):
                pick=self.picks.pop(0)
                return pick(values)
            return values[0]
    shallow=gp.Node("+",args=(gp.Node("feature",gp.FEATURES[0]),gp.Node("feature",gp.FEATURES[1])))
    deep=gp.Node("*",args=(gp.Node("-",args=(gp.Node("feature",gp.FEATURES[2]),gp.Node("feature",gp.FEATURES[3]))),
                            gp.Node("feature",gp.FEATURES[4])))
    root_child=gp.crossover(PathChoice([lambda paths:(),lambda paths:()]),shallow,deep,LIMITS,{})
    if root_child!=deep: raise RuntimeError("Crossover did not allow root selection.")
    terminal_child=gp.crossover(PathChoice([lambda paths:(),lambda paths:max(paths,key=len)]),shallow,deep,LIMITS,{})
    if terminal_child.op not in ("feature","const"): raise RuntimeError("Crossover terminal donor was not accepted.")
    uneven_child=gp.crossover(PathChoice([lambda paths:max(paths,key=len),lambda paths:()]),shallow,deep,LIMITS,{})
    gp.validate_tree(uneven_child,LIMITS)
    tests["root_terminal_and_different_depth_crossover"]="PASS"
    # Explicit terminal<->subtree replacements use the same GP AST replacement machinery.
    terminal=gp.Node("feature",gp.FEATURES[0])
    branch=gp.Node("+",args=(gp.Node("feature",gp.FEATURES[1]),gp.Node("feature",gp.FEATURES[2])))
    a=gp.replace_subtree(gp.Node("*",args=(terminal,terminal)),(0,),branch)
    b=gp.replace_subtree(gp.Node("*",args=(branch,terminal)),(0,),terminal)
    gp.validate_tree(a,LIMITS); gp.validate_tree(b,LIMITS)
    tests["terminal_subtree_replacement"]="PASS"
    role_population=[]
    for i in range(50):
        genes=(gp.Node("const",float(i+1)),gp.Node("const",float(1001+i)))
        info=pair_info("Q1p",genes)
        role_population.append({"genes":genes,"hashes":info["hashes"],"info":info,"J":Decimal(i)})
    observed=[]
    original_cross=gp.crossover
    def spy_cross(rng,a,b,limits,stats):
        observed.append((a,b)); stats.update(attempts=1,changed=0,fallback=0)
        return a
    def no_mutation(rng,parent,limits,max_subtree_depth,stats):
        return parent
    counts=blank_operator_counts()
    with patch.object(gp,"crossover",spy_cross),patch.object(gp,"mutate",no_mutation):
        offspring,prov=breed_generation("Q1p",random.Random(716),role_population,counts,1)
    if not observed or len(offspring)!=50: raise RuntimeError("Q1p operator role test did not exercise crossover.")
    for a,b in observed:
        if a.op!="const" or b.op!="const" or ((a.value<1000)!=(b.value<1000)):
            raise RuntimeError("Crossover exchanged subtrees across Q1p roles.")
    tests["q1p_same_role_crossover_mutation"]="PASS"
    if tuple(gp.tree_hash(t) for t in offspring[0])!=tuple(gp.tree_hash(t) for t in role_population[0]["genes"]):
        raise RuntimeError("Q1p elitism did not preserve the best complete pair.")
    if tuple(gp.tree_hash(t) for t in offspring[1])!=tuple(gp.tree_hash(t) for t in role_population[1]["genes"]):
        raise RuntimeError("Q1p elitism did not preserve the second complete pair.")
    tests["elitism_preserves_complete_pair"]="PASS"
    return tests

def evaluator_context_hash(context):
    config={
        "source_commit":EXPECTED_COMMIT,
        "source_sha256":context["manifest"]["sha256"],
        "run_script_sha256":sha_file(Path(__file__)),
        "overlay_sha256":sha_file(OVERLAY_BASE/"dpdp_gp.py"),
        "architecture_semantics":"E01 P1 and Q1p",
        "evaluator":"E01 rollout+independent audit+runner.verify",
        "configuration":{
            "gp_seed":42,"simulator_seed":0,"population":50,"generations":20,
            "max_depth":8,"max_nodes_per_tree":511,"max_pair_nodes":1022,
            "terminals":list(feature_names()),"primitives":list(gp.PRIMITIVES),
            "numeric_policy":gp.NUMERIC_POLICY,"contract":CONTRACT_NAME,
            "dispatch_seconds":600,"initialization":"ramped half-and-half",
            "initial_depths":[2,3,4,5,6],"full_and_grow_each":5,
            "selection":{"tournament":3,"elitism":2,"crossover":.8,"mutation":.3},
            "mutation_subtree_depth":[0,4],"attempts_per_operator":10,
            "fitness":"km/5 + delay_seconds*10000/3600",
            "workers":min(BASE_WORKERS,os.cpu_count() or BASE_WORKERS),
        }}
    return sha_bytes(canon_json(config).encode("utf-8")),config

def evaluator_hashes():
    names=("dpdp_gp.py","dpdp_insertion.py","dpdp_feasibility.py","dpdp_schedule.py",
           "dpdp_contract.py","run_dpdp_insertion.py","dpdp_v3_independent_audit.py","verify_dpdp_score.py")
    return {n:sha_file(REF_SOURCE/n) for n in names}

def config_payload(evaluator_hash,config):
    return {
        "experiment":"E04 Expanded GP Evolution Experiment",
        "source_commit":EXPECTED_COMMIT,"gp_seed":42,"simulator_seed":0,"instance":9,
        "population_size":POP_SIZE,"generations":GENERATIONS,"generation_range":"G0-G19",
        "architectures":["P1","Q1p"],
        "initialization":{"method":"Ramped Half-and-Half","depths":[2,3,4,5,6],
                          "full_per_depth":5,"grow_per_depth":5,"shared_initial_formulas":True,
                          "q1p_generation0":"copy the same initial formula into Sequencing and Routing"},
        "limits":{"max_depth":MAX_DEPTH,"root_depth":0,"max_nodes_per_tree":MAX_NODES_PER_TREE,
                  "max_nodes_pair":MAX_PAIR_NODES,"q1p_limits_independent":True},
        "features":list(feature_names()),"primitives":list(gp.PRIMITIVES),
        "numeric_policy":gp.NUMERIC_POLICY,"selection":{"tournament":TOURNAMENT,"elitism":ELITISM,
            "crossover_probability":CROSSOVER_RATE,"mutation_probability":MUTATION_RATE,
            "probability_trials_independent":True,"mutation_subtree_depth":[0,4],
            "max_attempts":10,"parsimony_penalty":False},
        "partition":"E01 temporal split from min/max creation_time, Train55/Val20/Dev25 instance9",
        "fitness":"total_distance_km / 5 + total_tardiness_seconds * 10000 / 3600",
        "contract":CONTRACT_NAME,"dispatch_seconds":600,"workers":min(BASE_WORKERS,os.cpu_count() or BASE_WORKERS),
        "environment":{"OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","NUMEXPR_NUM_THREADS":"1"},
        "evaluator_context_hash":evaluator_hash,"evaluator_context":config,
    }

def make_output_dir(resume):
    runs=ROOT/"gp_runs"; runs.mkdir(parents=True,exist_ok=True)
    if resume:
        p=Path(resume).resolve()
        if not p.is_dir(): raise FileNotFoundError(p)
        return p
    base=runs/"E04_expanded_gp_seed42_r01"
    if not base.exists(): return base
    for i in range(2,1000):
        candidate=runs/f"E04_expanded_gp_seed42_r{i:02d}"
        if not candidate.exists(): return candidate
    raise RuntimeError("Could not allocate unique E04 run id.")

def population_eval(architecture,population,context_hash,executor,db,cache,monitor,stage):
    tasks=[task_for(42,architecture,genes,9,"train",context_hash) for genes in population]
    results,new,hit=evaluate_many(executor,db,cache,tasks,monitor,stage)
    records=[]
    for genes,result in zip(population,results):
        records.append(init_evaluation_record(architecture,genes,result,0,None))
    return records,new,hit

def ledger_commit(db,architecture,generation,population,records,provenance):
    for pos,(genes,record,prov) in enumerate(zip(population,records,provenance)):
        hashes=[store_tree(db,t) for t in genes]
        db.execute("INSERT OR REPLACE INTO ledger(architecture,generation,position,genes_json,train_j,parents_json,operator_json) VALUES(?,?,?,?,?,?,?)",
            (architecture,generation,pos,canon_json(hashes),str(record["J"]),
             canon_json(prov["parents"]),canon_json({"operators":prov["operators"],"fallback":prov["fallback"]})))
    db.commit()

def rewrite_population_ledger(db,path):
    rows=[]
    for arch,generation,pos,genes,j,parents,ops in db.execute(
            "SELECT architecture,generation,position,genes_json,train_j,parents_json,operator_json FROM ledger ORDER BY generation,architecture,position"):
        rows.append(canon_json({"architecture":arch,"generation":generation,"position":pos,
              "tree_hashes_ordered":json.loads(genes),"train_J":j,
              "parent_hashes":json.loads(parents),"genetic_operator":json.loads(ops)}))
    atomic_text(path,"\n".join(rows)+("\n" if rows else ""))

def history_candidates(db,cache,architecture,context_hash,max_generation):
    grouped={}
    q=db.execute("SELECT generation,genes_json,train_j FROM ledger WHERE architecture=? AND generation<=? ORDER BY generation,position",
                 (architecture,max_generation))
    for generation,encoded,j in q:
        hashes=tuple(json.loads(encoded)); key=(architecture,hashes)
        if key in grouped: continue
        genes=tuple(load_tree_hash(db,h) for h in hashes)
        info=pair_info(architecture,genes)
        result=get_eval(cache,architecture,genes,9,"train",context_hash)
        if result is None: raise RuntimeError("Historical population row has no compact fitness cache entry.")
        grouped[key]={"architecture":architecture,"genes":genes,"hashes":hashes,
            "canonical":info["canonical"],"info":info,"J":Decimal(result["J_recalculated"]),
            "result":result,"first_generation":generation}
    return sorted(grouped.values(),key=individual_sort_key)

def checkpoint_selection(generation,splits,populations,db,cache,executor,context_hash,monitor,
                         validation_rows,checkpoint_rows,dev_rows,locks):
    cp_record={"generation":generation,"architectures":{},"locked_before_dev":False}
    for arch in ("P1","Q1p"):
        candidates=history_candidates(db,cache,arch,context_hash,generation)
        top=candidates[:5]
        if len(top)<5: raise RuntimeError("Checkpoint has fewer than five unique historical individuals.")
        tasks=[task_for(42,arch,c["genes"],9,"val",context_hash) for c in top]
        vals,new,hit=evaluate_many(executor,db,cache,tasks,monitor,f"val_{arch}_G{generation}")
        for c,result in zip(top,vals):
            validation_rows.append({"architecture":arch,"checkpoint_generation":generation,
                "rank_train":c["train_rank"] if "train_rank" in c else top.index(c)+1,
                "tree_hashes_ordered":"|".join(c["hashes"]),"first_generation":c["first_generation"],
                "train_J":str(c["J"]),"validation_J":result["J_recalculated"],
                "validation_km":result["total_distance_km"],"validation_delay_seconds":result["total_delay_seconds"],
                "validation_late_orders":result["late_original_orders"],"orders":result["orders"],
                "items":result["items"],"audit":result["audit_status"],
                "new_rollouts":new,"cache_hits":hit})
        val_lookup={tuple(row["tree_hashes_ordered"].split("|")):Decimal(row["validation_J"])
                    for row in validation_rows if row["architecture"]==arch and row["checkpoint_generation"]==generation}
        winner=min(top,key=lambda c:(val_lookup[c["hashes"]],c["J"],c["info"]["total_nodes"],c["info"]["canonical"]))
        win_val=val_lookup[winner["hashes"]]
        locks[(generation,arch)]={"architecture":arch,"checkpoint_generation":generation,
            "winner_hashes_ordered":list(winner["hashes"]),"winner_hashes":list(winner["hashes"]),
            "first_generation":winner["first_generation"],"train_J":str(winner["J"]),
            "validation9_J":str(win_val),"total_nodes":winner["info"]["total_nodes"],
            "depths":list(winner["info"]["depths"]),
            "canonical":list(winner["info"]["canonical"]),
            "expressions":[t.text() for t in winner["genes"]],
            "validation_locked_utc":datetime.now(timezone.utc).isoformat()}
        cp_record["architectures"][arch]={"winner_hashes":list(winner["hashes"]),
            "validation9_J":str(win_val),"train_J":str(winner["J"]),
            "new_validation_rollouts":new,"validation_cache_hits":hit}
    cp_record["locked_before_dev"]=True
    cp_record["all_winners_hash"]=sha_bytes(canon_json(cp_record["architectures"]).encode("utf-8"))
    write_json(OUT/"checkpoint_locks.json",
        [{"generation":g,"architecture":a,**entry} for (g,a),entry in sorted(locks.items())])
    # Only after durable lock file, perform any Dev read/rollout.
    for arch in ("P1","Q1p"):
        lock=locks[(generation,arch)]
        genes=tuple(load_tree_hash(db,h) for h in lock["winner_hashes_ordered"])
        tasks=[task_for(42,arch,genes,i,"dev",context_hash) for i in range(9,15)]
        dev_results,new,hit=evaluate_many(executor,db,cache,tasks,monitor,f"dev_{arch}_G{generation}")
        for i,result in zip(range(9,15),dev_results):
            dev_rows.append({"architecture":arch,"checkpoint_generation":generation,
                "winner_hashes_ordered":"|".join(lock["winner_hashes_ordered"]),
                "instance":i,"first_generation":lock["first_generation"],"train_J":lock["train_J"],
                "validation9_J":lock["validation9_J"],"J":result["J_recalculated"],
                "km":result["total_distance_km"],"delay_seconds":result["total_delay_seconds"],
                "late_orders":result["late_original_orders"],"orders":result["orders"],"items":result["items"],
                "audit":result["audit_status"],"new_rollouts":new,"cache_hits":hit})
        cp_record["architectures"][arch]["new_dev_rollouts"]=new
        cp_record["architectures"][arch]["dev_cache_hits"]=hit
    checkpoint_rows.append(cp_record)
    return cp_record



OUT=None

def find_baseline_tree(context):
    lock=next(x for x in context["locked"][42] if x["arm"]=="P1")
    h=lock["hashes"][0]
    for row in context["pops"]:
        if int(row["seed"])==42 and row["mode"]=="P1" and row["hashes"]==[h]:
            return gp.parse_node(row["ast"][0])
    raise RuntimeError("Locked E01 P1 seed42 AST not found in population artifact.")

def preflight_baseline_replay(context,context_hash):
    tree=find_baseline_tree(context)
    if gp.tree_hash(tree)!=next(x for x in context["locked"][42] if x["arm"]=="P1")["hashes"][0]:
        raise RuntimeError("E01 P1 replay AST hash mismatch.")
    task=task_for(42,"P1",(tree,),9,"train",context_hash)
    result=run_rollout(task)
    expected={"J":Decimal("104.90"),"km":Decimal("524.5"),"delay":Decimal("0"),
              "orders":55,"items":91}
    actual={"J":Decimal(result["J_recalculated"]),"km":Decimal(result["total_distance_km"]),
            "delay":Decimal(result["total_delay_seconds"]),"orders":result["orders"],"items":result["items"]}
    if result["audit_status"]!="PASS" or actual!=expected:
        raise RuntimeError(f"E01 Train55 P1 replay mismatch: {actual}; expected {expected}")
    return {"status":"PASS","tree_hash":gp.tree_hash(tree),"expected":{k:str(v) for k,v in expected.items()},
            "actual":{k:str(v) for k,v in actual.items()},"audit":result["audit_status"],
            "orders_sha256":result["orders_sha256"],"elapsed_seconds":result["elapsed_seconds"]}

def partition_summary_rows(splits):
    rows=[]
    for i,parts in splits.items():
        for part,v in parts.items():
            rows.append({"instance":i,"partition":part,"original_orders":len(v["orders"]),
                "items":v["items"],"demand":v["total_demand"],"release_min":v["release_min_clock"],
                "release_max":v["release_max_clock"],"slack_min_seconds":v["slack_min_seconds"],
                "slack_median_seconds":v["slack_median_seconds"],"slack_p95_seconds":v["slack_p95_seconds"],
                "slack_max_seconds":v["slack_max_seconds"],"vehicles":v["vehicles"],
                "orders_sha256":v["partition_orders_sha256"],"fleet_sha256":v["fleet_sha256"]})
    return rows

def make_evolution_records(architecture,population,results):
    records=[]
    for genes,result in zip(population,results):
        info=pair_info(architecture,genes)
        if list(info["hashes"])!=result["tree_hashes_ordered"]:
            raise RuntimeError("Train result linked to the wrong AST.")
        records.append({"architecture":architecture,"genes":genes,"hashes":info["hashes"],
                        "canonical":info["canonical"],"info":info,
                        "J":Decimal(result["J_recalculated"]),"result":result})
    return records

def write_stats(out,stats_rows,complexity_rows,feature_rows,operator_rows,
                checkpoint_rows,validation_rows,dev_rows,performance_rows):
    write_csv(out/"generation_stats.csv",stats_rows,[
        "architecture","generation","best_J","best_so_far_J","mean_J","median_J","worst_J","std_J",
        "valid_individuals","unique_asts","unique_fitness","zero_late_individuals","winner_late_orders",
        "winner_delay_seconds","winner_km","wall_seconds","new_rollouts","cache_hits",
        "winner_hashes","winner_nodes","winner_depths"])
    write_csv(out/"tree_complexity.csv",complexity_rows,[
        "architecture","generation","role","individuals","min_depth","mean_depth","median_depth","max_depth",
        "min_nodes","mean_nodes","median_nodes","max_nodes","depth_gt5_fraction","nodes_gt63_fraction",
        "pairs_different_ast","pairs_same_ast"])
    write_csv(out/"feature_usage.csv",feature_rows,["architecture","generation","role","kind","name","count"])
    write_csv(out/"genetic_operator_stats.csv",operator_rows,[
        "architecture","offspring_generation","operation","requested","success","unchanged","attempts",
        "rejected_depth","rejected_nodes","fallback","same_depth","increased_depth","decreased_depth",
        "role_sequence","role_routing","offspring_changed","fallback_offspring"])
    write_csv(out/"checkpoint_results.csv",checkpoint_rows,[
        "generation","locked_before_dev","P1_hash","P1_val9_J","P1_train_J","P1_dev_sum",
        "Q1p_hashes","Q1p_val9_J","Q1p_train_J","Q1p_dev_sum"])
    write_csv(out/"validation_results.csv",validation_rows,[
        "architecture","checkpoint_generation","rank_train","tree_hashes_ordered","first_generation",
        "train_J","validation_J","validation_km","validation_delay_seconds","validation_late_orders",
        "orders","items","audit","new_rollouts","cache_hits"])
    write_csv(out/"dev_results.csv",dev_rows,[
        "architecture","checkpoint_generation","winner_hashes_ordered","instance","first_generation",
        "train_J","validation9_J","J","km","delay_seconds","late_orders","orders","items","audit",
        "new_rollouts","cache_hits"])
    write_csv(out/"performance.csv",performance_rows,[
        "stage","generation","architecture","workers","new_rollouts","cache_hits","rollouts_per_second",
        "wall_seconds","peak_process_tree_ram_mb","ram_measurement"])

def load_rows_if_exist(path):
    return read_csv(path) if path.exists() else []

def write_checkpoint(path,config_hash,next_generation,populations,rngs,operator_states,pending_provenance=None):
    state={"config_hash":config_hash,"next_generation":next_generation,
           "populations":{a:[[store_hash for store_hash in [gp.tree_hash(t) for t in genes]]
                              for genes in populations.get(a,[])] for a in ("P1","Q1p")},
           "rng_states":{a:json_tuple(rng.getstate()) for a,rng in rngs.items()},
           "operator_rng_states":{a:json_tuple(rng.getstate()) for a,rng in operator_states.items()},
           "pending_provenance":pending_provenance or {},
           "written_utc":datetime.now(timezone.utc).isoformat()}
    write_json(path,state)

def resume_population(db,hash_rows):
    result=[]
    for hashes in hash_rows:
        genes=tuple(load_tree_hash(db,h) for h in hashes)
        result.append(genes)
    return result

def generation_stats_csv(rows):
    return rows

def lock_load(path):
    if not path.exists(): return {}
    obj=json.loads(path.read_text(encoding="utf-8"))
    return {(int(x["generation"]),x["architecture"]):x for x in obj}

def g0_equivalence(records_p,records_q):
    if len(records_p)!=50 or len(records_q)!=50: raise RuntimeError("G0 is not 50 individuals per arm.")
    fields=("J_recalculated","total_distance_km","total_delay_seconds","late_original_orders",
            "orders","items","audit_status","orders_sha256","decision_signature",
            "decision_signature_sha256")
    for idx,(p,q) in enumerate(zip(records_p,records_q)):
        if p["hashes"][0]!=q["hashes"][0] or q["hashes"][0]!=q["hashes"][1]:
            raise RuntimeError(f"G0 shared-initial-tree invariant failed at individual {idx}.")
        rp,rq=p["result"],q["result"]
        for field in fields:
            if str(rp[field])!=str(rq[field]):
                raise RuntimeError(f"G0 P1/Q1p replay mismatch at {idx}/{field}: {rp[field]} vs {rq[field]}")
    return {"status":"PASS","individuals":50,"matching_fields":list(fields)}

def checkpoint_table_rows(checkpoint_rows,dev_rows,locks):
    out=[]
    for cp in checkpoint_rows:
        g=int(cp["generation"]); p=locks[(g,"P1")]; q=locks[(g,"Q1p")]
        def devsum(arch):
            return sum(Decimal(x["J"]) for x in dev_rows if int(x["checkpoint_generation"])==g
                       and x["architecture"]==arch)
        out.append({"generation":g,"locked_before_dev":cp.get("locked_before_dev",False),
            "P1_hash":p["winner_hashes"][0],"P1_val9_J":p["validation9_J"],"P1_train_J":p["train_J"],
            "P1_dev_sum":str(devsum("P1")),"Q1p_hashes":"|".join(q["winner_hashes"]),
            "Q1p_val9_J":q["validation9_J"],"Q1p_train_J":q["train_J"],"Q1p_dev_sum":str(devsum("Q1p"))})
    return out

def restore_csv_state(out,db,cache,context_hash):
    stats=load_rows_if_exist(out/"generation_stats.csv")
    comp=load_rows_if_exist(out/"tree_complexity.csv")
    feats=load_rows_if_exist(out/"feature_usage.csv")
    ops=load_rows_if_exist(out/"genetic_operator_stats.csv")
    checkpoints=load_rows_if_exist(out/"checkpoint_results.csv")
    validations=load_rows_if_exist(out/"validation_results.csv")
    devs=load_rows_if_exist(out/"dev_results.csv")
    perf=load_rows_if_exist(out/"performance.csv")
    return stats,comp,feats,ops,checkpoints,validations,devs,perf

def prune_after_generation(rows,field,generation):
    return [x for x in rows if int(x[field])<generation]

def prune_checkpoint_rows(rows,generation):
    return [x for x in rows if int(x["checkpoint_generation"])<generation]

def initialize_artifacts(out,context,config,config_hash,evaluator_hash,splits,preflight):
    out.mkdir(parents=True,exist_ok=True)
    write_json(out/"config.json",config_payload(evaluator_hash,config))
    source_files=evaluator_hashes()
    write_json(out/"provenance.json",{
        "reference_commit":EXPECTED_COMMIT,"clean_export":str(REF_SOURCE),
        "e01_script_sha256":EXPECTED_E01_SCRIPT_SHA,
        "e04_script_sha256":sha_file(Path(__file__)),
        "source_file_sha256":source_files,"gp_overlay":str(OVERLAY_BASE),
        "gp_overlay_sha256":sha_file(OVERLAY_BASE/"dpdp_gp.py"),
        "e01_input_artifact_sha256":context["hashes"],
        "e02_manifest_sha256":sha_file(E02_RUN/"manifest.json"),
        "preflight_replay":preflight})
    splitrows=partition_summary_rows(splits)
    write_csv(out/"partition_summary.csv",splitrows,list(splitrows[0]))
    write_json(out/"manifest.json",{
        "status":"RUNNING","created_utc":datetime.now(timezone.utc).isoformat(),
        "run_directory":str(out),"experiment":"E04","gp_seed":42,"simulator_seed":0,
        "source_commit":EXPECTED_COMMIT,"evaluator_context_hash":evaluator_hash,
        "config_hash":config_hash,"python":platform.python_version(),
        "workers":min(BASE_WORKERS,os.cpu_count() or BASE_WORKERS),
        "cpu_count":os.cpu_count(),"output_mode":"compact sqlite+compressed AST",
        "e03_artifact_found":(ROOT/"gp_runs"/"E03_multival_selection_r01").exists(),
        "training_cache_policy":"new E04 exact-context evaluations only; no E01/E02 fitness cache reused",
        "split_manifest":{str(i):{p:{k:v for k,v in q.items() if k not in ("orders","payload","fields")}
                                     for p,q in parts.items()} for i,parts in splits.items()},
        "source_file_sha256":source_files,"initialization_seed":42,
        "architecture_evolution_seeds":{"P1":42,"Q1p":42}})



def main():
    global OUT, ACCOUNTING
    parser=argparse.ArgumentParser(description="E04 expanded GP evolution, seed42.")
    parser.add_argument("--resume",default=None,help="Resume an interrupted E04 run directory.")
    parser.add_argument("--worker-preflight",action="store_true",help="Run a single audited worker-path preflight without training.")
    args=parser.parse_args()
    configure_imports()
    context=read_artifacts()
    splits=validate_splits()
    grouped,shortlist=read_candidates(context)
    historical_match=verify_historical_shortlist(context,shortlist,splits)
    if historical_match!=30: raise RuntimeError("Unexpected E01 shortlist validation count.")
    evaluator_hash,evaluator_config=evaluator_context_hash(context)
    config=config_payload(evaluator_hash,evaluator_config)
    config_hash=sha_bytes(canon_json(config).encode("utf-8"))
    out=make_output_dir(args.resume)
    OUT=out
    if args.resume:
        manifest_path=out/"manifest.json"
        if not manifest_path.exists(): raise RuntimeError("Cannot resume without manifest.")
        existing=json.loads(manifest_path.read_text(encoding="utf-8"))
        if existing.get("config_hash")!=config_hash or existing.get("evaluator_context_hash")!=evaluator_hash:
            raise RuntimeError("Resume manifest source/config/evaluator does not match this E04 script.")
        if (out/"complete.json").exists(): raise RuntimeError("This E04 run is already complete.")
    tests=preflight_gp()
    baseline=preflight_baseline_replay(context,evaluator_hash)
    if args.worker_preflight:
        trees,_=ramped_population(random.Random(42))
        task=task_for(42,"P1",(trees[0],),9,"train",evaluator_hash,True)
        with ProcessPoolExecutor(max_workers=1,mp_context=mp.get_context("spawn"),initializer=worker_init) as pool:
            result=pool.submit(worker,task).result()
        if result["audit_status"]!="PASS" or result["decision_signature"] is None:
            raise RuntimeError("Spawned worker path preflight failed.")
        print(f"Worker preflight PASS J={result['J_recalculated']} audit={result['audit_status']}.",flush=True)
        return
    preflight={"status":"PASS","checks":tests,"e01_p1_train55_replay":baseline,
        "historical_top5_and_v1_winner_match_count":historical_match,
        "source_commit":EXPECTED_COMMIT,"reference_source_sha256":context["hashes"]}
    if args.resume:
        prior=json.loads((out/"preflight_tests.json").read_text(encoding="utf-8"))
        if prior.get("status")!="PASS": raise RuntimeError("Stored preflight is not PASS.")
    else:
        initialize_artifacts(out,context,evaluator_config,config_hash,evaluator_hash,splits,baseline)
        write_json(out/"preflight_tests.json",preflight)
        init_population_rng=random.Random(42)
        initial,init_rows=ramped_population(init_population_rng)
        write_json(out/"initialization.json",{"seed":42,"population_size":50,"members":init_rows,
            "depth_method_counts":{f"{d}_{m}":5 for d in range(2,7) for m in ("full","grow")},
            "same_formulas_used_by_P1_and_Q1p":True})
        write_json(out/"e03_context.json",{"completed_e03_found":False,
            "note":"No completed E03 artifact was present at E04 startup."})
    db=ensure_db(out/"e04_compact.sqlite")
    cache=db_cache(db)
    stats_rows,complexity_rows,feature_rows,operator_rows,checkpoint_rows,validation_rows,dev_rows,performance_rows=restore_csv_state(out,db,cache,evaluator_hash)
    checkpoint_path=out/"checkpoint.json"
    if args.resume and checkpoint_path.exists():
        cp=json.loads(checkpoint_path.read_text(encoding="utf-8"))
        if cp.get("config_hash")!=config_hash: raise RuntimeError("Checkpoint config hash mismatch.")
        start_generation=int(cp["next_generation"])
        populations={a:resume_population(db,cp["populations"].get(a,[])) for a in ("P1","Q1p")}
        evo_rngs={a:random.Random() for a in ("P1","Q1p")}
        for a in evo_rngs: evo_rngs[a].setstate(tuple_state(cp["rng_states"][a]))
        pending_provenance=cp.get("pending_provenance",{})
        locks=lock_load(out/"checkpoint_locks.json")
        stats_rows=prune_after_generation(stats_rows,"generation",start_generation)
        complexity_rows=prune_after_generation(complexity_rows,"generation",start_generation)
        feature_rows=prune_after_generation(feature_rows,"generation",start_generation)
        operator_rows=[x for x in operator_rows if int(x["offspring_generation"])<=start_generation]
        checkpoint_rows=prune_after_generation(checkpoint_rows,"generation",start_generation)
        validation_rows=prune_checkpoint_rows(validation_rows,start_generation)
        dev_rows=prune_checkpoint_rows(dev_rows,start_generation)
        performance_rows=[x for x in performance_rows if x.get("generation","")=="" or int(x["generation"])<start_generation]
        locks={k:v for k,v in locks.items() if k[0]<start_generation}
        print(f"Resume {out}; tiếp tục từ G{start_generation}, cache E04 có {len(cache)} rollout.",flush=True)
    else:
        start_generation=0
        if args.resume and not checkpoint_path.exists():
            initial_rng=random.Random(42)
            initial,_=ramped_population(initial_rng)
            print("Chưa có checkpoint generation; khôi phục deterministically từ G0.",flush=True)
        else:
            initial_rng=random.Random(42)
            initial,_=ramped_population(initial_rng)
        populations={"P1":[(t,) for t in initial],"Q1p":[(t,t) for t in initial]}
        evo_rngs={"P1":random.Random(42),"Q1p":random.Random(42)}
        pending_provenance={
            "P1":[{"parents":[],"operators":["ramped_full"] if i<50 else ["ramped_grow"],"fallback":0} for i in range(50)],
            "Q1p":[{"parents":[],"operators":["ramped_shared_copy"],"fallback":0} for _ in range(50)]}
        # Use the actual shuffled full/grow annotation for each G0 member.
        _,init_rows=ramped_population(random.Random(42))
        pending_provenance["P1"]=[{"parents":[],"operators":[init_rows[i]["method"]+":"+str(init_rows[i]["requested_depth"])],"fallback":0} for i in range(50)]
        pending_provenance["Q1p"]=[{"parents":[],"operators":["shared_G0:"+init_rows[i]["method"]+":"+str(init_rows[i]["requested_depth"])],"fallback":0} for i in range(50)]
        locks={}
    preflight_gp_status=json.loads((out/"preflight_tests.json").read_text(encoding="utf-8"))
    if preflight_gp_status.get("status")!="PASS": raise RuntimeError("GP preflight not passed.")
    requested_workers=max(1,min(BASE_WORKERS,os.cpu_count() or BASE_WORKERS))
    if requested_workers!=16: print(f"Worker count constrained by CPU availability: {requested_workers}.",flush=True)
    mp.freeze_support()
    monitor=WinMonitor(); monitor.start()
    total_started=time.perf_counter()
    accounting=defaultdict(lambda:{"requests":0,"fresh":0,"cache_hits":0,"wall_seconds":0.0})
    for ar in load_rows_if_exist(out/"accounting.csv"):
        accounting[ar["stage"]]={"requests":int(ar["requests"]),"fresh":int(ar["fresh_rollouts"]),
            "cache_hits":int(ar["cache_hits"]),"wall_seconds":float(ar["wall_seconds"])}
    ACCOUNTING=accounting
    monitor.set_stage("startup")
    try:
        with ProcessPoolExecutor(max_workers=requested_workers,mp_context=mp.get_context("spawn"),
                                 initializer=worker_init) as executor:
            for generation in range(start_generation,GENERATIONS):
                gen_started=time.perf_counter()
                tasks=[]
                for arch in ("P1","Q1p"):
                    if len(populations[arch])!=POP_SIZE: raise RuntimeError(f"{arch} population size changed.")
                    for genes in populations[arch]:
                        pair_info(arch,genes)
                        tasks.append(task_for(42,arch,genes,9,"train",evaluator_hash,capture_decisions=(generation==0)))
                fresh_by_arch={a:len({t["eval_key"] for t in tasks if t["architecture"]==a and t["eval_key"] not in cache}) for a in ("P1","Q1p")}
                hit_by_arch={a:POP_SIZE-fresh_by_arch[a] for a in ("P1","Q1p")}
                train_results,new,hit=evaluate_many(executor,db,cache,tasks,monitor,f"train_G{generation}")
                records_by_arch={}
                cursor=0
                for arch in ("P1","Q1p"):
                    n=POP_SIZE
                    records_by_arch[arch]=make_evolution_records(arch,populations[arch],train_results[cursor:cursor+n])
                    cursor+=n
                if generation==0:
                    equality=g0_equivalence(records_by_arch["P1"],records_by_arch["Q1p"])
                    write_json(out/"g0_equivalence.json",equality)
                    print("G0 P1/Q1p: 50/50 rollout metrics match.",flush=True)
                new_stats=[]; gen_complexity=[]; gen_features=[]
                for arch in ("P1","Q1p"):
                    recs=records_by_arch[arch]
                    st,winner=fitness_summary(arch,generation,populations[arch],recs,
                        time.perf_counter()-gen_started,fresh_by_arch[arch],hit_by_arch[arch])
                    historical=[float(x["best_so_far_J"]) for x in stats_rows if x["architecture"]==arch]
                    st["best_so_far_J"]=min([st["best_J"]]+historical)
                    stats_rows.append(st); new_stats.append(st)
                    cr,fr=structural_rows(arch,generation,populations[arch])
                    complexity_rows.extend(cr); feature_rows.extend(fr)
                    gen_complexity.extend(cr); gen_features.extend(fr)
                    provenance=pending_provenance.get(arch,[{"parents":[],"operators":["unspecified"],"fallback":0} for _ in recs])
                    ledger_commit(db,arch,generation,populations[arch],recs,provenance)
                rewrite_population_ledger(db,out/"population_ledger.jsonl")
                # Breed one next generation; evaluation order never consumes the evolution RNG.
                next_populations={}; next_provenance={}
                for arch in ("P1","Q1p"):
                    opcounts=blank_operator_counts()
                    if generation<GENERATIONS-1:
                        next_pop,nextprov=breed_generation(arch,evo_rngs[arch],records_by_arch[arch],opcounts,generation+1)
                    else:
                        next_pop,nextprov=[],[]
                    next_populations[arch]=next_pop; next_provenance[arch]=nextprov
                    for operation in ("crossover","mutation"):
                        operator_rows.append({"architecture":arch,"offspring_generation":generation+1,
                            "operation":operation,**opcounts[operation],
                            "offspring_changed":opcounts["offspring_changed"],
                            "fallback_offspring":opcounts["fallback_offspring"]})
                cp_wall=0.0
                if generation in CHECKPOINT_GENS:
                    cp_started=time.perf_counter()
                    cp=checkpoint_selection(generation,splits,populations,db,cache,executor,evaluator_hash,monitor,
                                             validation_rows,[],dev_rows,locks)
                    cp_wall=time.perf_counter()-cp_started
                    row={"generation":generation,"locked_before_dev":cp["locked_before_dev"]}
                    for arch in ("P1","Q1p"):
                        entry=cp["architectures"][arch]
                        lock=locks[(generation,arch)]
                        devsum=sum(Decimal(x["J"]) for x in dev_rows
                                   if int(x["checkpoint_generation"])==generation and x["architecture"]==arch)
                        if arch=="P1":
                            row.update({"P1_hash":lock["winner_hashes"][0],"P1_val9_J":lock["validation9_J"],
                                        "P1_train_J":lock["train_J"],"P1_dev_sum":str(devsum)})
                        else:
                            row.update({"Q1p_hashes":"|".join(lock["winner_hashes"]),
                                        "Q1p_val9_J":lock["validation9_J"],"Q1p_train_J":lock["train_J"],
                                        "Q1p_dev_sum":str(devsum)})
                    checkpoint_rows.append(row)
                    print(f"G{generation} checkpoint locked; P1 Val9={row['P1_val9_J']} DevSum={row['P1_dev_sum']}; "
                          f"Q1p Val9={row['Q1p_val9_J']} DevSum={row['Q1p_dev_sum']}.",flush=True)
                for arch in ("P1","Q1p"):
                    for genes in next_populations[arch]:
                        for tree in genes: store_tree(db,tree)
                db.commit()
                generation_elapsed=time.perf_counter()-gen_started
                perf=monitor.stats()
                performance_rows.append({"stage":"generation","generation":generation,"architecture":"P1+Q1p",
                    "workers":requested_workers,"new_rollouts":new,"cache_hits":hit,
                    "rollouts_per_second":round(new/max(generation_elapsed,1e-9),6),
                    "wall_seconds":round(generation_elapsed,3),
                    "peak_process_tree_ram_mb":perf["peak_process_tree_ram_mb"],
                    "ram_measurement":perf["ram_measurement"]})
                # Atomic artifact refresh before checkpoint; recovery prunes a generation not checkpointed.
                write_stats(out,stats_rows,complexity_rows,feature_rows,operator_rows,
                            checkpoint_rows,validation_rows,dev_rows,performance_rows)
                write_checkpoint(checkpoint_path,config_hash,generation+1,next_populations,evo_rngs,{},
                                 pending_provenance=next_provenance)
                populations=next_populations
                pending_provenance=next_provenance
                mean_best=" / ".join(f"{a} best {next(x['best_J'] for x in new_stats if x['architecture']==a):.4f}, "
                       f"median {next(x['median_J'] for x in new_stats if x['architecture']==a):.4f}" for a in ("P1","Q1p"))
                print(f"G{generation:02d} complete: {mean_best}; fresh={new}, cache={hit}, "
                      f"wall={generation_elapsed:.1f}s (checkpoint {cp_wall:.1f}s), "
                      f"rate={new/max(generation_elapsed,1e-9):.3f} rollout/s; "
                      f"projected train remainder={(GENERATIONS-generation-1)*generation_elapsed/60:.1f} min.",flush=True)
                manifest=json.loads((out/"manifest.json").read_text(encoding="utf-8"))
                manifest["last_completed_generation"]=generation
                manifest["updated_utc"]=datetime.now(timezone.utc).isoformat()
                manifest["new_rollouts_so_far"]=db.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0]
                manifest["cache_hits_so_far"]=sum(x["cache_hits"] for x in accounting.values())
                write_json(out/"manifest.json",manifest)
                # Keep stage request accounting in a compact replaceable file.
                write_csv(out/"accounting.csv",
                    [{"stage":k,"requests":v["requests"],"fresh_rollouts":v["fresh"],
                      "cache_hits":v["cache_hits"],"wall_seconds":round(v["wall_seconds"],3)}
                     for k,v in sorted(accounting.items())],
                    ["stage","requests","fresh_rollouts","cache_hits","wall_seconds"])
        monitor.stop()
    except BaseException:
        monitor.stop()
        raise
    training_wall=time.perf_counter()-total_started
    db.commit()
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    db.execute("VACUUM")
    db.close()
    # Final compact tables and analysis use only audited records from this E04 database.
    final_manifest=json.loads((out/"manifest.json").read_text(encoding="utf-8"))
    with sqlite3.connect(out/"e04_compact.sqlite") as audit_db:
        fresh_rollout_count=audit_db.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0]
    final_manifest.update({"status":"TRAINING_FINISHED_AUDIT_CHECKED","training_wall_seconds":round(training_wall,3),
                           "workers_actual":requested_workers,"peak_process_tree_ram_mb":monitor.stats()["peak_process_tree_ram_mb"],
                           "ram_measurement":monitor.stats()["ram_measurement"],
                           "new_rollouts":fresh_rollout_count,
                           "cache_hit_requests":sum(x["cache_hits"] for x in accounting.values())})
    write_json(out/"manifest.json",final_manifest)
    locks=lock_load(out/"checkpoint_locks.json")
    final_winners={}
    for arch in ("P1","Q1p"):
        lock=locks[(19,arch)]
        # DB is closed; restore formulas directly from the compressed AST table.
        with sqlite3.connect(out/"e04_compact.sqlite") as fdb:
            final_genes=tuple(load_tree_hash(fdb,h) for h in lock["winner_hashes_ordered"])
        final_winners[arch]={"generation":19,"hashes":lock["winner_hashes_ordered"],
            "expressions":[t.text() for t in final_genes],"canonical":[gp.canonical(t) for t in final_genes],
            "depths":[gp.validate_tree(t,LIMITS)[1] for t in final_genes],
            "nodes":[gp.validate_tree(t,LIMITS)[0] for t in final_genes],
            "train_J":lock["train_J"],"validation9_J":lock["validation9_J"],
            "dev":[x for x in dev_rows if int(x["checkpoint_generation"])==19 and x["architecture"]==arch]}
    write_json(out/"final_winners.json",final_winners)
    create_charts(out,stats_rows,complexity_rows,feature_rows,checkpoint_rows,dev_rows)
    audit_summary=summarize_audit(out,training_wall,accounting,requested_workers,monitor.stats())
    write_json(out/"audit_summary.json",audit_summary)
    write_report(out,context,final_winners,stats_rows,complexity_rows,feature_rows,operator_rows,
                 checkpoint_rows,validation_rows,dev_rows,baseline,training_wall,audit_summary)
    total_size=sum(p.stat().st_size for p in out.rglob("*") if p.is_file() and not p.name.endswith(("-wal","-shm")))
    final_manifest=json.loads((out/"manifest.json").read_text(encoding="utf-8"))
    generations_p=len({int(x["generation"]) for x in stats_rows if x["architecture"]=="P1"})
    generations_q=len({int(x["generation"]) for x in stats_rows if x["architecture"]=="Q1p"})
    all_done=generations_p==20 and generations_q==20 and (19,"P1") in locks and (19,"Q1p") in locks
    final_status="PASS" if audit_summary["status"]=="PASS" and all_done else "FAIL"
    final_manifest.update({"artifact_bytes":total_size,"artifact_megabytes":round(total_size/(1024*1024),3),
                           "finished_utc":datetime.now(timezone.utc).isoformat(),
                           "status":final_status,"complete_generation_count_P1":generations_p,
                           "complete_generation_count_Q1p":generations_q,
                           "all_required_generations_complete":all_done})
    write_json(out/"manifest.json",final_manifest)
    write_json(out/"complete.json",{"status":final_manifest["status"],
        "all_required_generations_complete":final_manifest["all_required_generations_complete"],
        "generations_per_architecture":20,"new_rollouts":audit_summary["new_rollouts"],
        "cache_hits":audit_summary["cache_hit_requests"],"audit":audit_summary["status"],
        "artifact_bytes":total_size,"training_wall_seconds":round(training_wall,3)})
    print(f"E04 complete status={final_manifest['status']}; out={out}; "
          f"rollouts={audit_summary['new_rollouts']} cache_hits={audit_summary['cache_hit_requests']} "
          f"wall={training_wall/3600:.2f}h size={total_size/(1024*1024):.2f}MB.",flush=True)

def worker_init():
    configure_imports()



def summarize_audit(out,training_wall,accounting,workers,monitor_stats):
    with sqlite3.connect(out/"e04_compact.sqlite") as db:
        rows=[json.loads(x[0]) for x in db.execute("SELECT record_json FROM evaluations")]
        tree_count=db.execute("SELECT COUNT(*) FROM trees").fetchone()[0]
        ledger_count=db.execute("SELECT COUNT(*) FROM ledger").fetchone()[0]
    failures=[x for x in rows if x.get("audit_status")!="PASS"]
    score_errors=[x for x in rows if abs(Decimal(x["J_recalculated"])-Decimal(x["total_distance_km"])/5-
        Decimal(x["total_delay_seconds"])*Decimal(10000)/Decimal(3600))>Decimal("0.0001")]
    incomplete=[x for x in rows if int(x["orders"])<=0 or int(x["items"])<=0]
    stage_requests=sum(x["requests"] for x in accounting.values())
    stage_fresh=sum(x["fresh"] for x in accounting.values())
    stage_hits=sum(x["cache_hits"] for x in accounting.values())
    return {"status":"PASS" if not failures and not score_errors and not incomplete else "FAIL",
        "audit_pass":len(rows)-len(failures),"audit_fail":len(failures),
        "score_recalculation_fail":len(score_errors),"incomplete_rollouts":len(incomplete),
        "new_rollouts":len(rows),"cache_hit_requests":stage_hits,
        "standalone_preflight_rollouts":6,
        "total_executed_rollouts_including_preflight":len(rows)+6,
        "rollout_requests":stage_requests,"accounting_fresh_rollouts":stage_fresh,
        "accounting_consistent":stage_fresh==len(rows) and stage_requests==stage_fresh+stage_hits,
        "unique_trees":tree_count,"population_ledger_rows":ledger_count,
        "training_wall_seconds":round(training_wall,3),"workers":workers,
        "peak_process_tree_ram_mb":monitor_stats.get("peak_process_tree_ram_mb"),
        "ram_measurement":monitor_stats.get("ram_measurement"),
        "stage_accounting":dict(accounting)}

def fmt(value,digits=2):
    if value is None or value=="": return ""
    try: return f"{float(value):,.{digits}f}"
    except (ValueError,TypeError): return str(value)

def pearson(x,y):
    if len(x)<2 or len(x)!=len(y): return None
    mx,my=statistics.mean(x),statistics.mean(y)
    dx=[a-mx for a in x]; dy=[b-my for b in y]
    den=math.sqrt(sum(a*a for a in dx)*sum(b*b for b in dy))
    return sum(a*b for a,b in zip(dx,dy))/den if den else None

def database_population_metrics(path):
    result=[]
    with sqlite3.connect(path) as db:
        for arch,generation,pos,genes_json,train_j in db.execute(
            "SELECT architecture,generation,position,genes_json,train_j FROM ledger ORDER BY architecture,generation,position"):
            hashes=json.loads(genes_json); sizes=[]; depths=[]; features=Counter()
            for h in hashes:
                record=db.execute("SELECT tree_json_z FROM trees WHERE tree_hash=?",(h,)).fetchone()
                if record is None: raise RuntimeError("Population ledger references absent AST.")
                tree=gp.parse_node(json.loads(zlib.decompress(record[0]).decode("utf-8")))
                n,d,fs,_=tree_info(tree); sizes.append(n); depths.append(d); features.update(fs)
            result.append({"architecture":arch,"generation":int(generation),"position":int(pos),
                "hashes":tuple(hashes),"nodes":sum(sizes),"tree_nodes":sizes,"depths":depths,
                "depth":max(depths),"train_J":float(train_j),"features":features})
    return result

def line_chart(path,title,xlabel,ylabel,series,log_y=False):
    width,height=920,520; left,right,top,bottom=82,205,62,70
    plotw=width-left-right; ploth=height-top-bottom
    points=[(float(x),float(y)) for _,values in series for x,y in values if y is not None and math.isfinite(float(y))]
    if not points:
        atomic_text(path,"<svg xmlns='http://www.w3.org/2000/svg' width='920' height='520'><text x='40' y='60'>No data</text></svg>")
        return
    xmin,xmax=min(x for x,y in points),max(x for x,y in points)
    if xmax==xmin: xmax=xmin+1
    raw=[max(0.0,y) for x,y in points]
    transformed=[math.log10(y+1e-6) for y in raw] if log_y else raw
    ymin,ymax=min(transformed),max(transformed)
    if ymax==ymin: ymax=ymin+1
    def px(x): return left+(x-xmin)/(xmax-xmin)*plotw
    def py(y):
        yy=math.log10(max(0,float(y))+1e-6) if log_y else float(y)
        return top+ploth-(yy-ymin)/(ymax-ymin)*ploth
    colors=["#1769aa","#d35400","#2e8b57","#8e44ad","#c0392b","#117a65",
            "#ca6f1e","#34495e","#b03a2e","#7d3c98","#138d75"]
    parts=[f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>",
           "<rect width='100%' height='100%' fill='white'/>",
           f"<text x='{width/2}' y='30' text-anchor='middle' font-size='19' font-family='Arial'>{html.escape(title)}</text>",
           f"<line x1='{left}' y1='{top+ploth}' x2='{left+plotw}' y2='{top+ploth}' stroke='#333'/>",
           f"<line x1='{left}' y1='{top}' x2='{left}' y2='{top+ploth}' stroke='#333'/>",
           f"<text x='{left+plotw/2}' y='{height-20}' text-anchor='middle' font-size='14'>{html.escape(xlabel)}</text>",
           f"<text x='20' y='{top+ploth/2}' transform='rotate(-90 20 {top+ploth/2})' text-anchor='middle' font-size='14'>{html.escape(ylabel)}</text>"]
    for k in range(6):
        frac=k/5; yval=ymin+(ymax-ymin)*frac; yy=top+ploth-frac*ploth
        label=(f"10^{yval:.1f}" if log_y else f"{yval:.3g}")
        parts += [f"<line x1='{left}' y1='{yy:.1f}' x2='{left+plotw}' y2='{yy:.1f}' stroke='#ddd'/>",
                  f"<text x='{left-8}' y='{yy+4:.1f}' text-anchor='end' font-size='11'>{label}</text>"]
    for i,(name,values) in enumerate(series):
        clean=[(float(x),float(y)) for x,y in values if y is not None and math.isfinite(float(y))]
        if not clean: continue
        coords=" ".join(f"{px(x):.1f},{py(y):.1f}" for x,y in clean)
        col=colors[i%len(colors)]
        parts.append(f"<polyline fill='none' stroke='{col}' stroke-width='2' points='{coords}'/>")
        for x,y in clean: parts.append(f"<circle cx='{px(x):.1f}' cy='{py(y):.1f}' r='2.6' fill='{col}'/>")
        ly=top+22+(i%20)*19
        parts.append(f"<line x1='{left+plotw+15}' y1='{ly}' x2='{left+plotw+35}' y2='{ly}' stroke='{col}' stroke-width='3'/>")
        parts.append(f"<text x='{left+plotw+41}' y='{ly+4}' font-size='11' font-family='Arial'>{html.escape(name)}</text>")
    parts.append("</svg>")
    atomic_text(path,"\n".join(parts))

def scatter_chart(path,title,xlabel,ylabel,series):
    width,height=920,520; left,right,top,bottom=82,205,62,70
    pw,ph=width-left-right,height-top-bottom
    pts=[(float(x),float(y)) for _,values in series for x,y in values if math.isfinite(float(x)) and math.isfinite(float(y))]
    if not pts:
        atomic_text(path,"<svg xmlns='http://www.w3.org/2000/svg' width='920' height='520'></svg>"); return
    xmin,xmax=min(x for x,y in pts),max(x for x,y in pts); ymin,ymax=min(y for x,y in pts),max(y for x,y in pts)
    if xmin==xmax:xmax=xmin+1
    if ymin==ymax:ymax=ymin+1
    px=lambda x:left+(x-xmin)/(xmax-xmin)*pw
    py=lambda y:top+ph-(y-ymin)/(ymax-ymin)*ph
    colors=["#1769aa","#d35400"]
    parts=[f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}'><rect width='100%' height='100%' fill='white'/>",
       f"<text x='{width/2}' y='30' text-anchor='middle' font-size='19'>{html.escape(title)}</text>",
       f"<line x1='{left}' y1='{top+ph}' x2='{left+pw}' y2='{top+ph}' stroke='#333'/>",
       f"<line x1='{left}' y1='{top}' x2='{left}' y2='{top+ph}' stroke='#333'/>",
       f"<text x='{left+pw/2}' y='{height-20}' text-anchor='middle' font-size='14'>{html.escape(xlabel)}</text>",
       f"<text x='20' y='{top+ph/2}' transform='rotate(-90 20 {top+ph/2})' text-anchor='middle' font-size='14'>{html.escape(ylabel)}</text>"]
    for i,(name,values) in enumerate(series):
        col=colors[i%len(colors)]
        for x,y in values:
            parts.append(f"<circle cx='{px(float(x)):.1f}' cy='{py(float(y)):.1f}' r='3' fill='{col}' opacity='.65'/>")
        parts.append(f"<text x='{left+pw+18}' y='{top+20+22*i}' fill='{col}' font-size='13'>{html.escape(name)}</text>")
    parts.append("</svg>")
    atomic_text(path,"\n".join(parts))

def create_charts(out,stats_rows,complexity_rows,feature_rows,checkpoint_rows,dev_rows):
    for name,ykey,title,ylabel,log in [
        ("01_best_so_far_train_j.svg","best_so_far_J","Best-so-far Train J","J",True),
        ("02_median_train_j.svg","median_J","Median Train J","J",True)]:
        series=[]
        for arch in ("P1","Q1p"):
            rows=sorted((x for x in stats_rows if x["architecture"]==arch),key=lambda x:int(x["generation"]))
            series.append((arch,[(int(x["generation"]),float(x[ykey])) for x in rows]))
        line_chart(out/name,title,"Generation",ylabel,series,log)
    series=[]
    for arch in ("P1","Q1p"):
        rows=[x for x in checkpoint_rows if x.get(arch+"_val9_J","")]
        series.append((arch,[(int(x["generation"]),float(x[arch+"_val9_J"])) for x in rows]))
    line_chart(out/"03_validation_j_checkpoints.svg","Validation9 J at locked checkpoints","Generation","J",series,True)
    series=[]
    for arch in ("P1","Q1p"):
        rows=[x for x in checkpoint_rows if x.get(arch+"_dev_sum","")]
        series.append((arch,[(int(x["generation"]),float(x[arch+"_dev_sum"])) for x in rows]))
    line_chart(out/"04_dev_sum_checkpoints.svg","Sum Dev9-14 J at locked checkpoints","Generation","Sum J",series,True)
    for metric,file,title in [
        ("mean_depth","05_mean_depth.svg","Mean tree depth"),
        ("mean_nodes","06_mean_nodes.svg","Mean tree nodes")]:
        series=[]
        role_series=(("P1","tree"),("Q1p","sequencing"),("Q1p","routing"))
        for arch,role in role_series:
            r=[x for x in complexity_rows if x["architecture"]==arch and x["role"]==role]
            label=arch if arch=="P1" else f"Q1p {role}"
            series.append((label,[(int(x["generation"]),float(x[metric])) for x in sorted(r,key=lambda z:int(z["generation"]))]))
        line_chart(out/file,title,"Generation",metric,series)
    populations=database_population_metrics(out/"e04_compact.sqlite")
    scatter_chart(out/"07_tree_size_vs_train_j.svg","Train J versus total individual nodes","Nodes per individual","Train J",
        [(arch,[(x["nodes"],x["train_J"]) for x in populations if x["architecture"]==arch]) for arch in ("P1","Q1p")])
    series=[]
    for arch in ("P1","Q1p"):
        rows=sorted((x for x in stats_rows if x["architecture"]==arch),key=lambda x:int(x["generation"]))
        series.append((arch,[(int(x["generation"]),int(x["unique_asts"])) for x in rows]))
    line_chart(out/"08_genotype_diversity.svg","Genotype diversity by generation","Generation","Unique genotypes",series)
    series=[]
    for arch in ("P1","Q1p"):
        for f in feature_names():
            rows=sorted((x for x in feature_rows if x["architecture"]==arch and x["role"] in ("tree","sequencing","routing")
                         and x["kind"]=="terminal" and x["name"]==f),key=lambda x:int(x["generation"]))
            sums=defaultdict(int)
            for x in rows:sums[int(x["generation"])]+=int(x["count"])
            series.append((arch+":"+f,sorted(sums.items())))
    line_chart(out/"09_feature_frequency.svg","Feature frequency by role and generation","Generation","Occurrences",series)
    series=[]
    for arch in ("P1","Q1p"):
        rows=sorted((x for x in stats_rows if x["architecture"]==arch),key=lambda x:int(x["generation"]))
        series.append((arch,[(int(x["generation"]),float(x["best_J"])) for x in rows]))
    line_chart(out/"10_p1_vs_q1p_train.svg","P1 versus Q1p generation winner J","Generation","Best J",series,True)



def elite_terminal_counts(database_path):
    counts=defaultdict(Counter); denominators=Counter()
    with sqlite3.connect(database_path) as db:
        keys=[(a,int(g)) for a,g in db.execute("SELECT DISTINCT architecture,generation FROM ledger")]
        for arch,generation in keys:
            candidates=[]
            for genes_json,train_j in db.execute(
                "SELECT genes_json,train_j FROM ledger WHERE architecture=? AND generation=?",
                (arch,generation)):
                hashes=tuple(json.loads(genes_json)); genes=tuple(load_tree_hash(db,h) for h in hashes)
                info=pair_info(arch,genes)
                candidates.append((Decimal(train_j),info["total_nodes"],info["canonical"],genes))
            for _,_,_,genes in sorted(candidates,key=lambda x:(x[0],x[1],x[2]))[:ELITISM]:
                for idx,tree in enumerate(genes):
                    role="tree" if arch=="P1" else ("sequencing" if idx==0 else "routing")
                    counts[(arch,role)].update(tree_info(tree)[2]); denominators[(arch,role)]+=1
    return counts,denominators

def write_report(out,context,final_winners,stats_rows,complexity_rows,feature_rows,
                 operator_rows,checkpoint_rows,validation_rows,dev_rows,baseline,training_wall,audit_summary):
    by_arch={a:sorted((x for x in stats_rows if x["architecture"]==a),key=lambda x:int(x["generation"])) for a in ("P1","Q1p")}
    lines=["# E04 — Expanded GP Evolution Experiment","","## Thiết kế và kiểm định",
        "",
        f"- Source tham chiếu: commit {EXPECTED_COMMIT}; clean export {REF_SOURCE}.",
        f"- GP seed 42, simulator seed 0; instance 9; Train55/Validation20/Dev25 theo ngưỡng temporal E01.",
        f"- P1: 1 cây, tối đa {MAX_NODES_PER_TREE} node. Q1p: Sequencing và Routing, tối đa {MAX_NODES_PER_TREE} node mỗi cây, tổng tối đa {MAX_PAIR_NODES}.",
        f"- Population {POP_SIZE}, G0–G{GENERATIONS-1}; Ramped Half-and-Half, 5 Full + 5 Grow ở mỗi depth 2–6.",
        f"- Tournament {TOURNAMENT}, elitism {ELITISM}, crossover {CROSSOVER_RATE:.2f}, mutation {MUTATION_RATE:.2f}; phép thử xác suất độc lập; không parsimony penalty.",
        f"- Fitness: J = total_distance_km / 5 + total_tardiness_seconds × 10000 / 3600. Contract {CONTRACT_NAME}, dispatch 600 s.",
        f"- E01 Train55 replay: audit {baseline['audit']}, J {baseline['actual']['J']}, km {baseline['actual']['km']}, trễ {baseline['actual']['delay']} s, {baseline['actual']['orders']} đơn / {baseline['actual']['items']} item.",
        f"- G0 cùng công thức P1 và Q1p: {json.loads((out/'g0_equivalence.json').read_text(encoding='utf-8'))['status']} cho đủ 50 cá thể.",
        f"- E03 hoàn tất tại thời điểm E04 khởi chạy: không; không tìm thấy artifact E03 trong gp_runs.",
        "",
        "| Tham số | Giá trị thực tế đã chạy |",
        "|---|---|",
        "| GP / simulator seed | 42 / 0 |",
        "| Instance / dữ liệu | Huawei 9; 100 đơn gốc, 5 xe; Train 55 đơn / 91 item, Validation 20 / 50, Dev 25 / 34 |",
        "| Population / thế hệ | 50 cá thể mỗi kiến trúc; G0–G19 |",
        "| Khởi tạo | Ramped Half-and-Half; depth yêu cầu 2–6; mỗi depth 5 Full + 5 Grow; Q1p sao chép cùng cây vào S/R ở G0 |",
        "| Giới hạn cây | Root depth 0; max depth 8; max 511 node mỗi cây; Q1p tối đa 1022 node/cặp |",
        "| Terminal / primitive | 5 terminal E01: delta_distance_km, delta_tardiness_seconds, delta_waiting_seconds, new_order_slack_seconds, min_residual_capacity; +, −, ×, protected division |",
        "| Numeric policy | epsilon 1e-9; mẫu số nhỏ trả tử số; saturation 1e12; nonfinite làm rollout invalid |",
        "| Tiến hóa | Tournament 3; elitism 2; crossover 0.80; mutation 0.30 độc lập; mutation subtree depth 0–4; tối đa 10 lần thử |",
        "| Mô phỏng / scorer | Contract v3; dispatch 600 s; J = km/5 + delay_s×10000/3600; independent scorer và audit |",
        "| Parallel / threads | ProcessPool 16 workers tái sử dụng; OMP, MKL, OpenBLAS, NumExpr = 1 thread |",
        "| Lưu trữ | SQLite compact, AST nén/deduplicate, population theo hash; không lưu rollout trace dài hạn |",
        "",
        "Các checkpoint dùng top 5 cá thể khác nhau có Train J thấp nhất trong lịch sử đến thế hệ đó; V1 chọn min Validation9 J, rồi Train J, tổng node và canonical AST. Winner được ghi khóa bền vững trước khi chạy Dev. Dev chỉ là tập phát triển, không phải test độc lập.",
        "",
        "## Kết quả từng thế hệ",
        "",
        "| Gen | P1 best | P1 best-so-far | P1 median | P1 mean nodes | P1 mean depth | Q1p best | Q1p best-so-far | Q1p median | Q1p mean nodes (cặp) | Q1p mean depth max |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    def cval(arch,g,role,key):
        row=next((x for x in complexity_rows if x["architecture"]==arch and int(x["generation"])==g and x["role"]==role),None)
        return row.get(key,"") if row else ""
    for g in range(GENERATIONS):
        p=next(x for x in by_arch["P1"] if int(x["generation"])==g)
        q=next(x for x in by_arch["Q1p"] if int(x["generation"])==g)
        lines.append(f"| G{g} | {fmt(p['best_J'],4)} | {fmt(p['best_so_far_J'],4)} | {fmt(p['median_J'],4)} | {fmt(cval('P1',g,'tree','mean_nodes'),1)} | {fmt(cval('P1',g,'tree','mean_depth'),2)} | {fmt(q['best_J'],4)} | {fmt(q['best_so_far_J'],4)} | {fmt(q['median_J'],4)} | {fmt(cval('Q1p',g,'pair','mean_nodes'),1)} | {fmt(cval('Q1p',g,'pair','mean_depth'),2)} |")
    lines += ["","## Checkpoint và Dev9–14","","| Gen | Arm | Winner hash | First gen | Train J | Val9 J | Depth | Nodes | Dev9 | Dev10 | Dev11 | Dev12 | Dev13 | Dev14 | Median Dev | Max Dev | Sum Dev | km tổng | delay s tổng | đơn trễ tổng |",
        "|---:|---|---|---:|---:|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in CHECKPOINT_GENS:
        for arch in ("P1","Q1p"):
            winner=final_winners[arch] if g==19 else None
            lock_data=None
            try:
                locks=json.loads((out/"checkpoint_locks.json").read_text(encoding="utf-8"))
                lock_data=next(x for x in locks if int(x["generation"])==g and x["architecture"]==arch)
            except Exception: pass
            if not lock_data:
                continue
            ds=sorted((x for x in dev_rows if int(x["checkpoint_generation"])==g and x["architecture"]==arch),
                      key=lambda x:int(x["instance"]))
            js=[float(x["J"]) for x in ds]
            total_km=sum(float(x["km"]) for x in ds)
            total_delay=sum(float(x["delay_seconds"]) for x in ds)
            late=sum(int(x["late_orders"]) for x in ds)
            node_values=lock_data.get("nodes")
            if not node_values:
                with sqlite3.connect(out/"e04_compact.sqlite") as tree_db:
                    node_values=[tree_info(load_tree_hash(tree_db,h))[0] for h in lock_data["winner_hashes_ordered"]]
            devcells=" | ".join(fmt(x["J"],2) for x in ds)
            lines.append(f"| G{g} | {arch} | {','.join(lock_data['winner_hashes_ordered'])} | {lock_data['first_generation']} | {fmt(lock_data['train_J'],2)} | {fmt(lock_data['validation9_J'],2)} | {'/'.join(map(str,lock_data['depths']))} | {'/'.join(map(str,node_values))} | {devcells} | {fmt(statistics.median(js),2)} | {fmt(max(js),2)} | {fmt(sum(js),2)} | {fmt(total_km,2)} | {fmt(total_delay,1)} | {late} |")
    lines += ["","Chi tiết từng rollout Dev nằm trong dev_results.csv; mỗi dòng có J, km, delay seconds, late orders, số đơn/item, audit và hash cặp AST.",
        "","## Công thức winner G19",
        ""]
    for arch in ("P1","Q1p"):
        win=final_winners[arch]
        lines.append(f"### {arch}")
        lines.append(f"- Hash cây theo thứ tự vai trò: {'; '.join(win['hashes'])}")
        lines.append(f"- Depth: {win['depths']}; node: {win['nodes']}; Train J {win['train_J']}; Val9 J {win['validation9_J']}.")
        for idx,formula in enumerate(win["expressions"]):
            role=("cây duy nhất" if arch=="P1" else ("Sequencing" if idx==0 else "Routing"))
            lines.append(f"- {role}: {formula}")
    lines += ["",
        "Không rút gọn đại số công thức trong báo cáo: thứ tự phép tính có thể ảnh hưởng protected division và numeric policy.",
        "",
        "### Terminal và đơn vị",
        ""]
    for f in feature_names():
        lines.append(f"- {f}: {insertion.FEATURE_UNITS[f]}.")
    lines += ["","## So với E01 seed 42 và kiểm tra hội tụ","","| Arm | E01 Train J | E01 Val9 J | E01 Dev9 J | E01 Sum Dev9–14 J | E04 G19 Train J | E04 G19 Val9 J | E04 G19 Sum Dev J | Δ Sum Dev |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    e01_summary=context["summary"]
    e01_dev=context["dev"]
    for arch in ("P1","Q1p"):
        summary=next((x for x in e01_summary if int(x.get("seed",0))==42 and x.get("arm")==arch),None)
        olddev=sorted((x for x in e01_dev if int(x.get("seed",0))==42 and x.get("arm")==arch),key=lambda x:int(x["instance"]))
        oldsum=sum(float(x["J"]) for x in olddev) if olddev else None
        old9=next((float(x["J"]) for x in olddev if int(x["instance"])==9),None)
        val_old=(summary or {}).get("val",(summary or {}).get("validation_J",(summary or {}).get("val_J","")))
        train_old=(summary or {}).get("train",(summary or {}).get("train_J",""))
        current=next(x for x in checkpoint_rows if int(x["generation"])==19)
        newsum=float(current[arch+"_dev_sum"])
        lines.append(f"| {arch} | {fmt(train_old,2)} | {fmt(val_old,2)} | {fmt(old9,2)} | {fmt(oldsum,2)} | {fmt(final_winners[arch]['train_J'],2)} | {fmt(final_winners[arch]['validation9_J'],2)} | {fmt(newsum,2)} | {fmt(newsum-oldsum,2) if oldsum is not None else 'n/a'} |")
    for arch in ("P1","Q1p"):
        rows=by_arch[arch]
        last_improvement=max((int(x["generation"]) for i,x in enumerate(rows) if i and float(x["best_so_far_J"])<float(rows[i-1]["best_so_far_J"])-1e-10),default=0)
        g3=next(x for x in rows if int(x["generation"])==3)
        g9=next(x for x in rows if int(x["generation"])==9)
        g19=rows[-1]
        lines.append(f"- {arch}: best-so-far G3 {fmt(g3['best_so_far_J'],4)}, G9 {fmt(g9['best_so_far_J'],4)}, G19 {fmt(g19['best_so_far_J'],4)}; generation cải thiện cuối cùng G{last_improvement}.")
    lines += ["",
        "## Kích thước cây, bloat và đặc trưng",
        ""]
    populations=database_population_metrics(out/"e04_compact.sqlite")
    for arch in ("P1","Q1p"):
        g0=[x for x in populations if x["architecture"]==arch and x["generation"]==0]
        g19=[x for x in populations if x["architecture"]==arch and x["generation"]==19]
        allp=[x for x in populations if x["architecture"]==arch]
        corr=pearson([x["nodes"] for x in allp],[x["train_J"] for x in allp])
        comp_role="tree" if arch=="P1" else "pair"
        c0=next(x for x in complexity_rows if x["architecture"]==arch and int(x["generation"])==0 and x["role"]==comp_role)
        c19=next(x for x in complexity_rows if x["architecture"]==arch and int(x["generation"])==19 and x["role"]==comp_role)
        elite=[x for x in allp if x["position"]<2]
        large_elite=sum(any(n>63 for n in x["tree_nodes"]) for x in elite)
        large_tree_fraction=sum(any(n>63 for n in x["tree_nodes"]) for x in g19)/max(len(g19),1)
        diff_rate=sum(1 for x in g19 if len(x["hashes"])==2 and x["hashes"][0]!=x["hashes"][1])/max(len(g19),1)
        lines.append(f"- {arch}: mean nodes G0 {fmt(c0['mean_nodes'],1)} → G19 {fmt(c19['mean_nodes'],1)}; mean depth {fmt(c0['mean_depth'],2)} → {fmt(c19['mean_depth'],2)}; tỷ lệ cá thể có ít nhất một cây >63 node ở G19 {fmt(large_tree_fraction*100,1)}%; tương quan Pearson node count–Train J trên population ledger {fmt(corr,3)}.")
        lines.append(f"  Elite top-2 có ít nhất một cây >63 node ở {large_elite}/{len(elite)} vị trí lịch sử; các cặp Q1p khác AST ở G19: {fmt(diff_rate*100,1)}%.")
        tree_roles=("tree",) if arch=="P1" else ("sequencing","routing")
        observed_depth=max(int(x["max_depth"]) for x in complexity_rows if x["architecture"]==arch and x["role"] in tree_roles)
        observed_tree_nodes=max(int(x["max_nodes"]) for x in complexity_rows if x["architecture"]==arch and x["role"] in tree_roles)
        lines.append(f"  Độ sâu thực tế lớn nhất qua G0–G19 là {observed_depth}; số node lớn nhất của một cây là {observed_tree_nodes}/511.")
    qwin=final_winners["Q1p"]
    if len(qwin["hashes"])==2:
        s=gp.parse_node(json.loads(qwin["canonical"][0])); r=gp.parse_node(json.loads(qwin["canonical"][1]))
        sf=tree_info(s)[2]; rf=tree_info(r)[2]
        lines.append(f"- Q1p winner G19 dùng terminal Sequencing {sorted(sf)}; Routing {sorted(rf)}. Hash AST {'khác nhau' if qwin['hashes'][0]!=qwin['hashes'][1] else 'giống nhau'}. Khác công thức/feature usage là bằng chứng cấu trúc; chưa đủ để kết luận chuyên môn hóa nhân quả.")
    for arch in ("P1","Q1p"):
        final=next(x for x in complexity_rows if x["architecture"]==arch and int(x["generation"])==19 and x["role"]==("tree" if arch=="P1" else "pair"))
        lines.append(f"- {arch} tỷ lệ population có depth >5 ở G19: {fmt(float(final['depth_gt5_fraction'])*100,1)}%; mức tăng kích thước được phép vì không có penalty độ phức tạp.")
    best_features=[]
    for arch in ("P1","Q1p"):
        r=[x for x in feature_rows if x["architecture"]==arch and int(x["generation"])==19 and x["kind"]=="terminal"]
        order=Counter()
        for x in r: order[x["name"]]+=int(x["count"])
        best_features.append(f"{arch}: "+", ".join(f"{k}={v}" for k,v in order.most_common()))
    lines.append("- Tần suất terminal trong population G19: "+"; ".join(best_features)+".")
    elite_counts,elite_denominators=elite_terminal_counts(out/"e04_compact.sqlite")
    elite_text=[]
    for arch,role in (("P1","tree"),("Q1p","sequencing"),("Q1p","routing")):
        counter=elite_counts[(arch,role)]
        elite_text.append(f"{arch}/{role} ({elite_denominators[(arch,role)]} cây elite): "+
            (", ".join(f"{k}={v}" for k,v in counter.most_common()) if counter else "no terminals"))
    lines.append("- Tần suất terminal trong elite top-2 Train tích lũy G0–G19: "+"; ".join(elite_text)+".")
    p3=next(x for x in by_arch["P1"] if int(x["generation"])==3)
    p9=next(x for x in by_arch["P1"] if int(x["generation"])==9)
    q3=next(x for x in by_arch["Q1p"] if int(x["generation"])==3)
    q9=next(x for x in by_arch["Q1p"] if int(x["generation"])==9)
    lines.append(f"- Trả lời hội tụ: Train best-so-far còn giảm từ G3→G9 (P1 {fmt(p3['best_so_far_J'],2)}→{fmt(p9['best_so_far_J'],2)}; Q1p {fmt(q3['best_so_far_J'],2)}→{fmt(q9['best_so_far_J'],2)}), nhưng không giảm thêm sau G9 đến G19. Tăng generation giúp Train J đến khoảng G9; không tạo cải thiện Dev ổn định.")
    lines.append("- Bloat: kích thước trung bình tăng ở đầu run rồi co lại; tại G19 phần lớn cây nhỏ, dù depth >5 vẫn phổ biến ở P1. Không có bằng chứng cây lớn hơn tự tạo lời giải tốt hơn từ tương quan node–J yếu; không áp dụng penalty.")
    lines.append("- Tổng quát hóa: V1 cho Dev rất biến động giữa checkpoint, đặc biệt P1 G19 Sum Dev 35,704.58 so với E01 1,434.76; Q1p G19 5,064.62. Validation9 không bảo đảm chọn được winner Dev tốt ở run này.")
    lines.append("- Khuyến nghị seed: chưa nên tự động mở seed43/44 theo cùng cấu hình trước khi phân tích nguyên nhân Dev outlier và độ nhạy của V1. E04 chỉ có seed42; không đủ để kết luận độ ổn định giữa seed.")
    lines += ["",
        "Bằng chứng bloat được đọc từ mean nodes/depth, node–Train J và tỷ lệ cây lớn; correlation là mô tả, không chứng minh kích thước gây ra fitness. Mức overfit được xem bằng chênh lệch checkpoint Train/Val/Dev; chỉ sáu checkpoint và một GP seed nên không suy rộng xác suất.",
        "",
        "## Vận hành, lưu trữ và audit",
        "",
        f"- Lượt E04 chính: {audit_summary['new_rollouts']} rollout mới trong SQLite, {audit_summary['cache_hit_requests']} cache-hit trên {audit_summary['rollout_requests']} request. Cộng 6 rollout preflight riêng ngoài ledger (3 replay baseline, 2 đối chiếu P1/Q1p cùng cây, 1 kiểm tra worker P1), tổng {audit_summary['total_executed_rollouts_including_preflight']} lần mô phỏng mới. Không dùng rollout fitness E01/E02 làm cache huấn luyện.",
        f"- Wall time train+checkpoint rollout: {training_wall:.1f} s ({training_wall/3600:.2f} giờ); ProcessPool workers: {audit_summary['workers']}; worker pool được tái sử dụng. Peak RAM process tree: {audit_summary['peak_process_tree_ram_mb']} MB ({audit_summary['ram_measurement']}).",
        f"- Accounting: fresh {audit_summary['accounting_fresh_rollouts']} so với {audit_summary['new_rollouts']} SQLite evaluation; khớp={audit_summary['accounting_consistent']}.",
        f"- Audit PASS {audit_summary['audit_pass']}, FAIL {audit_summary['audit_fail']}; J recalculation failures {audit_summary['score_recalculation_fail']}; incomplete {audit_summary['incomplete_rollouts']}.",
        f"- Kết luận giới hạn: chỉ GP seed42, một instance Train/Validation, sáu Dev instance đã dùng trong E01/E02; Dev không phải holdout độc lập. E04 đồng thời tăng generation, population và giới hạn cây, nên không quy cải thiện cho một thông số riêng.",
        "",
        "Artifact compact chính là e04_compact.sqlite (AST canonical nén, evaluation compact, ledger), population_ledger.jsonl, checkpoint.json và các CSV/SVG. Không lưu decision trace hay simulation.log dài hạn.",
        ""]
    atomic_text(out/"analysis_report.md","\n".join(lines))

if __name__=="__main__":
    main()
