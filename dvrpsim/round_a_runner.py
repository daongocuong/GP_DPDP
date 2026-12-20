"""F4 two-tree GP, instance 17, first 225 chronological orders (75%).

Uses the pinned dvrpsim source plus the depth/node overlay inherited from E04.
No validation/test/full-day evaluation is present in this entry point.
"""
from __future__ import annotations

import os
for _n in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_n] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import argparse
import csv
import hashlib
import json
import math
import multiprocessing as mp
import random
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import zlib
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
import e04_support as e04
import gp2t_core as core
import test_gp2t_features
import f4_depthmatched_operator as depthmatched

SOURCE_COMMIT = "98c9f72d178cda3cca4c9818ab292b716ec1afa0"
ROUND = "A"
FEATURE_SETS = tuple(f"F{i}" for i in range(8))
GP_SEEDS = (51, 52)
INSTANCE = 17
TRAIN_ORDER_COUNT = 225
TOTAL_SOURCE_ORDERS = 300
EXPECTED_TRAIN_ITEMS = 447
EXPECTED_TOTAL_ITEMS = 592
EXPECTED_TEST_ITEMS = 145
EXPECTED_TEST_ORDERS = 75
FLEET_COUNT = 20
DISTANCE_DIVISOR = 20
EXPECTED_TRAIN_PAYLOAD_SHA256 = "412b3600241a0a2360f37035805840255559c5ca611ae62c929bf4d1f235a091"
EXPECTED_ORDER_FILE_SHA256 = "a018b581bb39d4376872e4613414591cc81914db3056d4a050fa54e2237bdc8c"
EXPECTED_FLEET_FILE_SHA256 = "18f20368d1e9849a874184cf98f40f5c8680f813c4bee133531041c5e3f2bd13"
EXPECTED_FACTORY_FILE_SHA256 = "ed0f987404c09c0bf562212478784f29e29ce41f52cebbb277e1e219dd9a81e4"
EXPECTED_ROUTE_FILE_SHA256 = "26e6cc70cf96c2a73e0ce3fdd9d002715a0719c92802544aa810b669772a3550"
SIMULATOR_SEED = 0
CONTRACT = "dpdp-execution-commitment-v3"
POPULATION = 100
GENERATIONS = 10
MAX_DEPTH = 8
MAX_NODES_TREE = 511
MAX_NODES_PAIR = 1022
ELITISM = 2
TOURNAMENT = 3
CROSSOVER_RATE = 0.80
MUTATION_RATE = 0.30
MAX_RETRIES = 2
MAX_PREFLIGHT_ROLLOUTS = 6
PRIOR_FAILED_PREFLIGHT_DISPATCH_UPPER_BOUND = 13
MAX_TRAIN_POSITIONS = POPULATION * GENERATIONS
MAX_LOCAL_BYTES = 20 * 1024 * 1024
MAX_WORKERS_ACTUAL = 16
ROLLOUT_WALL_SECONDS = 600.0
_E04 = None
_LAST_PHASE_PROFILE = {}


def last_phase_profile():
    return dict(_LAST_PHASE_PROFILE)
_TRAIN_PARTITION = None
_ADAPTER_STATE = None
_BASE_RUN_ROLLOUT = None
_BASE_CANDIDATE_SOURCE = None
_PROGRESS = None
_RUN_CONTEXTS = {}

FEATURE_FORMULAS = {
    "C1": "delta_distance_km = evaluator distance(after) - distance(before)",
    "C2": "delta_tardiness_seconds = original-order tardiness(after) - tardiness(before)",
    "C3": "delta_waiting_seconds = forecast waiting(after) - waiting(before)",
    "C4": "new_order_slack_seconds = group due - latest admitted item delivery forecast for its original order",
    "C5": "min_residual_capacity = minimum route residual for the candidate vehicle",
    "C6": "new_order_tardiness_slots = max(0,-C4)/600",
    "C7": "delta_late_order_count = distinct late original orders(after) - before",
    "C8": "max_admitted_tardiness_slots = max positive order tardiness after / 600",
    "S1": "sum(max(0,latest_after[o]-latest_before[o])) over distinct old orders / 600",
    "S2": "sum(max(0,clip(due-latest_before,0,1800)-clip(due-latest_after,0,1800))) / 600",
    "S3": "max positive old-order latest-delivery push / 600",
    "S4": "min signed due-latest_after among old orders / 600; empty=0",
    "S5": "mean max(0,due-latest_after) among old orders / 600; empty=0",
    "S6": "fraction of old orders with after slack <1800 seconds, including late; empty=0",
    "S7": "number of distinct old original orders late after insertion",
    "S8": "maximum positive old-order tardiness after / 600; empty=0",
    "S9": "group final pickup_time from forecast - now, /600; pickup_time is after dock, unload, and ordered loading",
    "S10": "maximum delivery arrival time of this group's items - now, /600",
    "S11": "S10 absolute event minus S9 absolute event, /600",
    "S12": "max(0,S11 seconds - direct pickup-to-delivery travel time)/600",
    "S13": "coalesced future stop count after minus before on candidate vehicle",
    "S14": "zero-based coalesced pickup stop index / max(1,after stop count-1)",
    "S15": "zero-based coalesced delivery stop index / max(1,after stop count-1)",
    "S16": "sum positive push for old orders with item onboard selected vehicle /600",
    "R1": "max(0,last forecast leave-now)/600 for candidate vehicle after",
    "R2": "vehicle tail after minus before, /600, signed",
    "R3": "forecast time until active current/locked first destination commitment ends, /600; no commitment=0",
    "R4": "candidate vehicle remaining route distance after in evaluator distance units (km)",
    "R5": "coalesced future stop count after on candidate vehicle",
    "R6": "distinct original orders assigned/onboard and not delivered on candidate vehicle after",
    "R7": "current onboard quantity before insertion / capacity",
    "R8": "forecast onboard quantity immediately after all new group items picked / capacity",
    "R9": "candidate vehicle after tail minus minimum fleet after tail, /600",
    "R10": "(max tail-min tail) after minus before for fleet, /600",
    "R11": "(candidate vehicle min residual before - after)/capacity",
    "R12": "direct travel time from first editable origin after committed prefix to pickup /600",
    "R13": "signed C1 / max(direct pickup-delivery distance,1 km)",
    "R14": "count of candidate vehicle before future coalesced stops at pickup factory",
    "R15": "count of candidate vehicle before future coalesced stops at delivery factory",
    "R16": "fraction of all feasible insertion candidates for this vehicle with delta tardiness <=1e-9",
}

def utc_now(): return datetime.now(timezone.utc).isoformat()
def canon(value): return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
def sha_bytes(data: bytes): return hashlib.sha256(data).hexdigest()
def sha_file(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()
def atomic_text(path, text):
    path=Path(path); tmp=path.with_name(path.name+".tmp")
    tmp.write_text(text,encoding="utf-8",newline="")
    os.replace(tmp,path)

def directory_bytes(path):
    total=0
    for p in Path(path).rglob("*"):
        if p.is_file():
            try: total+=p.stat().st_size
            except OSError: pass
    return total
def write_json(path, obj): atomic_text(path,json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
def write_csv(path, rows, fields):
    path=Path(path); tmp=path.with_name(path.name+".tmp")
    with tmp.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    os.replace(tmp,path)
def read_json(path): return json.loads(Path(path).read_text(encoding="utf-8-sig"))
def decimal(value): return Decimal(str(value))
def jsonable(value):
    if isinstance(value,tuple): return [jsonable(x) for x in value]
    if isinstance(value,list): return [jsonable(x) for x in value]
    if isinstance(value,dict): return {str(k):jsonable(v) for k,v in value.items()}
    return value
def tuple_state(value):
    if isinstance(value,list): return tuple(tuple_state(x) for x in value)
    if isinstance(value,dict): return {k:tuple_state(v) for k,v in value.items()}
    return value
def db_blob(value): return zlib.compress(canon(value).encode("utf-8"),6)
def blob_json(value): return json.loads(zlib.decompress(value).decode("utf-8"))

def source_hashes(source_root: Path):
    names=("dpdp_gp.py","dpdp_insertion.py","dpdp_feasibility.py","dpdp_schedule.py",
           "dpdp_contract.py","run_dpdp_insertion.py","dpdp_dataset.py",
           "dpdp_v3_independent_audit.py","verify_dpdp_score.py","dpdp_v3_trace.py",
           "dpdp_rollout_manifest.py","examples/case_studies/dpdp/dpdp_main.py",
           "examples/case_studies/dpdp/dpdp_problemdata.py","src/dvrpsim/model.py",
           "src/dvrpsim/elements/vehicle.py","src/dvrpsim/elements/order.py",
           "protocols/dpdp_execution_commitment_v3.json")
    result={}
    for name in names:
        p=source_root/name
        if not p.is_file(): raise FileNotFoundError(f"Pinned source component missing: {name}")
        result[name]=sha_file(p)
    return result

def git_head(source_root: Path):
    # Offline export: verify the original commit object and every locked execution-source digest.
    root=Path(source_root).resolve()
    meta=read_json(OUT/"input_git_metadata.json")
    manifest=read_json(OUT/"input_manifest.json")
    raw=meta["git_commit_object"].encode("utf-8")
    commit=hashlib.sha1(b"commit "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if commit!=SOURCE_COMMIT or meta["source_commit"]!=commit or manifest["source_commit"]!=commit:
        raise RuntimeError("Offline commit object mismatch")
    if source_hashes(root)!=manifest["source_hashes"]:
        raise RuntimeError("Offline execution source digest mismatch")
    return commit

def build_train_partition(e04, data_root: Path):
    folder=data_root/f"instance_{INSTANCE}"
    orders_file,=folder.glob(f"{TOTAL_SOURCE_ORDERS}_*.csv")
    rows=e04.dataset_rows(orders_file,"order")
    indexed=list(enumerate(rows))
    indexed.sort(key=lambda x:(e04.seconds(x[1]["creation_time"]),x[0]))
    sorted_rows=[x[1] for x in indexed]
    order_ids=[str(r["order_id"]) for r in sorted_rows]
    if len(sorted_rows)!=TOTAL_SOURCE_ORDERS or len(set(order_ids))!=TOTAL_SOURCE_ORDERS:
        raise RuntimeError(f"Instance {INSTANCE} source is not {TOTAL_SOURCE_ORDERS} unique original orders")
    release=[e04.seconds(r["creation_time"]) for r in sorted_rows]
    if sum(release[i]==release[i-1] for i in range(1,len(release)))>0:
        tie_count=sum(release[i]==release[i-1] for i in range(1,len(release)))
    else: tie_count=0
    selected=sorted_rows[:TRAIN_ORDER_COUNT]
    fields=list(selected[0])
    import io
    buf=io.StringIO(newline="")
    writer=csv.DictWriter(buf,fieldnames=fields); writer.writeheader(); writer.writerows(selected)
    payload=buf.getvalue().encode("utf-8")
    items=sum(sum(int(r[k]) for k in ("q_standard","q_small","q_box")) for r in selected)
    total_items=sum(sum(int(r[k]) for k in ("q_standard","q_small","q_box")) for r in sorted_rows)
    heldout_rows=sorted_rows[TRAIN_ORDER_COUNT:]
    heldout_items=sum(sum(int(r[k]) for k in ("q_standard","q_small","q_box")) for r in heldout_rows)
    if (len(selected),items,len(heldout_rows),heldout_items,total_items)!=(TRAIN_ORDER_COUNT,EXPECTED_TRAIN_ITEMS,EXPECTED_TEST_ORDERS,EXPECTED_TEST_ITEMS,EXPECTED_TOTAL_ITEMS):
        raise RuntimeError(f"Instance17 75/25 order/item partition mismatch: train={len(selected)}/{items}, remaining={len(heldout_rows)}/{heldout_items}, total_items={total_items}")
    fleet_file,=folder.glob("vehicle_info*.csv")
    fleet_rows=e04.dataset_rows(fleet_file,"vehicle")
    if len(fleet_rows)!=FLEET_COUNT: raise RuntimeError(f"Instance {INSTANCE} fleet does not contain {FLEET_COUNT} vehicles")
    return {"instance":INSTANCE,"partition":"train75","orders":selected,"order_ids":order_ids[:TRAIN_ORDER_COUNT],
            "orders_count":TRAIN_ORDER_COUNT,"items":items,"source_orders_count":TOTAL_SOURCE_ORDERS,
            "source_items_count":total_items,"heldout_orders_count":len(heldout_rows),"heldout_items_count":heldout_items,
            "payload":payload,"fields":fields,
            "partition_orders_sha256":sha_bytes(payload),"source_orders_sha256":sha_file(orders_file),
            "fleet_sha256":sha_file(fleet_file),"fleet_count":len(fleet_rows),
            "creation_time_min_seconds":min(release),"creation_time_max_seconds":max(release),
            "boundary_tie_count":tie_count,"boundary_first_release":selected[-1]["creation_time"],
            "boundary_next_release":sorted_rows[TRAIN_ORDER_COUNT]["creation_time"],
            "source_order_file":f"instance_{INSTANCE}/{TOTAL_SOURCE_ORDERS}_1.csv"}

def setup_runtime(source_root: Path, data_root: Path, out: Path):
    global _E04,_TRAIN_PARTITION,_ADAPTER_STATE,_BASE_RUN_ROLLOUT
    source_root=Path(source_root).resolve(); data_root=Path(data_root).resolve(); out=Path(out).resolve()
    if git_head(source_root)!=SOURCE_COMMIT:
        raise RuntimeError("Source checkout is not the pinned 98c9f72 commit")
    e04.ROOT=out.parent.parent
    e04.REF_SOURCE=source_root
    e04.OVERLAY_BASE=out/"source_overlay"
    e04.configure_imports()
    e04.BENCHMARK=data_root
    e04.INSTANCE=INSTANCE
    e04.LIMITS=e04.gp.Limits(MAX_DEPTH,MAX_NODES_TREE)
    _E04=e04
    _TRAIN_PARTITION=build_train_partition(e04,data_root)
    _ADAPTER_STATE,_=core.install_gp_adapter(e04,"F0")
    _BASE_RUN_ROLLOUT=e04.run_rollout
    install_worker_adapters()
    return _TRAIN_PARTITION

def install_worker_adapters():
    global _BASE_RUN_ROLLOUT
    e04=_E04; gp=e04.gp
    def role_pair_info(architecture, genes):
        if architecture!="Q1p": raise ValueError("Round A accepts only paired Q1p individuals")
        return core.pair_info(genes,_ADAPTER_STATE["feature_set"],gp,e04.LIMITS)
    e04.pair_info=role_pair_info
    def candidate_source(architecture,seq_ranker,counters):
        if architecture!="Q1p": raise ValueError("Round A requires both S and R trees")
        job=_ADAPTER_STATE["job"]
        job["seq_ranker"]=seq_ranker
        return core.make_candidate_source(e04,gp,_ADAPTER_STATE["feature_set"],job)
    e04.make_candidate_source=candidate_source
    base_run=_BASE_RUN_ROLLOUT
    def train_only_partition(instance,partition):
        if int(instance)!=INSTANCE or partition!="train":
            raise RuntimeError("Round A worker was asked to access a non-Train75 partition")
        return _TRAIN_PARTITION
    original_step=e04.runner.step_simulation_event
    def guarded_step(model,started,wall_seconds,max_simulation_seconds):
        return original_step(model,started,ROLLOUT_WALL_SECONDS,365*86400.0)
    original_dump=e04.runner.dump
    def rollout(task):
        old_feature_set=_ADAPTER_STATE["feature_set"]
        feature_set=task["feature_set"]
        if feature_set not in FEATURE_SETS: raise ValueError("Unregistered feature set")
        _ADAPTER_STATE["feature_set"]=feature_set
        _ADAPTER_STATE["serial_role"]="R"
        _ADAPTER_STATE["role_queue"]=["R","S"]
        job=core.new_job(feature_set,gp,None)
        _ADAPTER_STATE["job"]=job
        capture={}
        def dump_capture(path,value):
            if isinstance(value,dict) and "initial_locations" in value:
                locations=value["initial_locations"]
                capture["initial_locations_sha256"]=sha_bytes(canon(locations).encode("utf-8"))
            return original_dump(path,value)
        old_partition=e04.temporal_partition
        try:
            e04.temporal_partition=train_only_partition
            e04.runner.step_simulation_event=guarded_step
            e04.runner.dump=dump_capture
            raw=dict(task); raw["architecture"]="Q1p"; raw["partition"]="train"; raw["instance"]=INSTANCE
            raw["capture_decisions"]=True
            result=base_run(raw)
            if _ADAPTER_STATE["role_queue"]:
                raise RuntimeError("Sequencing/Routing TreeRanker construction order was not fully consumed")
            result.pop("decision_signature",None)
            if not result.get("decision_signature_sha256"):
                raise RuntimeError("Independent action signature was not captured")
            if int(result["orders"])!=TRAIN_ORDER_COUNT or int(result["items"])!=EXPECTED_TRAIN_ITEMS:
                raise RuntimeError(f"Train75% rollout did not complete all {TRAIN_ORDER_COUNT} orders/{EXPECTED_TRAIN_ITEMS} items")
            if result.get("audit_status")!="PASS": raise RuntimeError("Independent audit did not pass")
            result.update(capture)
            result["feature_diagnostics"]={
                "terminal_values":job["terminal_values"],
                "candidate_sets":job["candidate_sets"],
                "candidate_count":job["candidates"],
                "sequencing_evaluations":job["seq_evaluations"],
                "routing_evaluations":job["routing_evaluations"],
                "feature_extraction_seconds":job["feature_extraction_seconds"],
                "s_input_marshal_seconds":job.get("s_input_marshal_seconds",0.0),
                "native_s_batch_call_seconds":job.get("native_s_batch_call_seconds",0.0),
                "r_feature_projection_seconds":job.get("r_feature_projection_seconds",0.0),
                "r_feature_scale_seconds":job.get("r_feature_scale_seconds",0.0),
            }
            return result
        finally:
            _LAST_PHASE_PROFILE.clear()
            _LAST_PHASE_PROFILE.update(
                candidate_count=job["candidates"],
                sequencing_evaluations=job["seq_evaluations"],
                routing_evaluations=job["routing_evaluations"],
                feature_extraction_seconds=job["feature_extraction_seconds"],
                s_input_marshal_seconds=job.get("s_input_marshal_seconds",0.0),
                native_s_batch_call_seconds=job.get("native_s_batch_call_seconds",0.0),
                r_feature_projection_seconds=job.get("r_feature_projection_seconds",0.0),
                r_feature_scale_seconds=job.get("r_feature_scale_seconds",0.0),
            )
            e04.temporal_partition=old_partition
            e04.runner.step_simulation_event=original_step
            e04.runner.dump=original_dump
            _ADAPTER_STATE["feature_set"]=old_feature_set
            _ADAPTER_STATE["serial_role"]="R"
            _ADAPTER_STATE["role_queue"]=[]
            _ADAPTER_STATE["job"]=None
    e04.run_rollout=rollout
    _BASE_RUN_ROLLOUT=base_run

def worker_init(source_root,data_root,out):
    if Path(out).resolve()!=OUT.resolve():
        raise RuntimeError("Windows build must run from its verified working directory")
    setup_runtime(Path(source_root),Path(data_root),Path(out))
    run_root=str(OUT.resolve())
    sys.path[:]=[run_root]+[p for p in sys.path if str(Path(p).resolve())!=run_root]
    import next_adapter
    next_adapter.install("new10")
    import speed, extra_guard, hold, f4batch, fast_forecast
    speed.install()
    extra_guard.bind(sys.modules[__name__])
    hold.install(_E04,enabled=lambda:_ADAPTER_STATE.get("feature_set")=="F4")
    manifest=read_json(OUT/"native_build_manifest.json")
    for module_name,module in (("f4batch.cp313-win_amd64.pyd",f4batch),
                               ("fast_forecast.cp313-win_amd64.pyd",fast_forecast)):
        if Path(module.__file__).resolve().parent!=OUT.resolve():
            raise RuntimeError("Native backend imported outside the verified Windows run copy")
        if sha_file(module.__file__)!=manifest["binary_hashes"][module_name]:
            raise RuntimeError("Native backend hash does not match the accepted build manifest")
    _ADAPTER_STATE["native_backend"]={"f4batch_sha256":sha_file(f4batch.__file__),
        "fast_forecast_sha256":sha_file(fast_forecast.__file__),"module_dir":str(OUT.resolve()),
        "hold_protocol":"experimental-fixed-tail-v1"}

def worker_rollout(task):
    """Picklable Windows-spawn dispatch into the worker-local E04 adapter."""
    if _E04 is None or not callable(getattr(_E04,"run_rollout",None)):
        raise RuntimeError("Worker runtime adapters were not initialized")
    result=_E04.run_rollout(task)
    result["native_backend"]=_ADAPTER_STATE.get("native_backend")
    return result

def make_train_payload_manifest(partition):
    return {k:v for k,v in partition.items() if k not in ("orders","payload","fields")}

def historical_compatibility(root: Path, old75_path: Path, pinned_source_hashes: dict):
    rows=[]
    def add(run_id, manifest_path, protocol_path=None, notes=""):
        manifest=read_json(manifest_path) if Path(manifest_path).is_file() else {}
        protocol=read_json(protocol_path) if protocol_path and Path(protocol_path).is_file() else {}
        cfg=protocol.get("configuration",protocol.get("config",manifest.get("config",{})))
        if not isinstance(cfg,dict): cfg={}
        gp_cfg=cfg.get("gp",{}) if isinstance(cfg.get("gp",{}),dict) else {}
        split=protocol.get("split",manifest.get("split",manifest.get("temporal_split",{})))
        if not isinstance(split,dict): split={}
        data=manifest.get("data",{}) if isinstance(manifest.get("data",{}),dict) else {}
        train_data=data.get("train",{}) if isinstance(data.get("train",{}),dict) else {}
        validation_data=data.get("validation",{}) if isinstance(data.get("validation",{}),dict) else {}
        held_data=data.get("held_out",{}) if isinstance(data.get("held_out",{}),dict) else {}
        source_cfg=cfg.get("source",{}) if isinstance(cfg.get("source",{}),dict) else {}
        source=manifest.get("source_file_sha256",manifest.get("source_hashes",
               protocol.get("source_hashes",source_cfg.get("source_sha256",{}))))
        if not isinstance(source,dict): source={}
        source_text=";".join(f"{k}={v}" for k,v in sorted(source.items()) if isinstance(v,(str,int,float)))
        evaluator=manifest.get("evaluator_hash",manifest.get("evaluator_context_hash",protocol.get("evaluator_hash","unknown; no compatible evaluator context hash recorded")))
        schema=protocol.get("feature_schema",manifest.get("feature_schema",cfg.get("feature_schema","unknown")))
        if schema=="unknown" and isinstance(gp_cfg.get("features"),list): schema=gp_cfg["features"]
        scaling=protocol.get("scaling",protocol.get("feature_scaling",cfg.get("feature_scaling","see terminal units; not assumed compatible")))
        if isinstance(protocol.get("feature_schema"),dict) and isinstance(protocol["feature_schema"].get("units"),dict):
            scaling="unscaled source units; exact per-terminal units are recorded in the historical protocol schema"
        gp_seeds=protocol.get("gp_seeds",manifest.get("gp_seeds",manifest.get("gp_seed",gp_cfg.get("seed","unknown"))))
        pop=cfg.get("population",cfg.get("population_size",manifest.get("population_size",gp_cfg.get("population_size","unknown"))))
        gens=cfg.get("generations",manifest.get("generations",gp_cfg.get("evaluated_generations","unknown")))
        depth=cfg.get("max_depth",manifest.get("max_depth",gp_cfg.get("maximum_depth","unknown")))
        nodes=cfg.get("max_nodes_per_tree",cfg.get("max_nodes",manifest.get("max_nodes_per_tree",gp_cfg.get("maximum_nodes","unknown"))))
        source_commit=manifest.get("source_commit",manifest.get("reference_commit",source_cfg.get("git_revision","unknown")))
        row={
            "run_id":run_id,
            "split":split.get("name",split.get("partition",protocol.get("partition",manifest.get("split_name",split.get("basis","unknown"))))),
            "train_orders":split.get("train_orders",split.get("orders",protocol.get("train_orders",train_data.get("orders","unknown")))),
            "train_items":split.get("train_items",protocol.get("train_items","unknown")),
            "validation_orders":validation_data.get("orders",protocol.get("validation_orders","unknown")),
            "held_out_orders":held_data.get("original_orders",protocol.get("test_orders","unknown")),
            "feature_schema":schema,
            "scaling":scaling,
            "population":pop,
            "generations":gens,
            "gp_seeds":gp_seeds,
            "simulator_seeds":protocol.get("simulator_seeds",manifest.get("simulator_seed","unknown")),
            "operator_semantics":protocol.get("operators",cfg.get("operators",gp_cfg)),
            "max_depth":depth,
            "node_cap_per_tree":nodes,
            "node_cap_pair":cfg.get("max_nodes_pair",manifest.get("max_nodes_pair","unknown")),
            "source_commit_claim":source_commit,
            "source_hashes":source_text,
            "runner_hash_claim":manifest.get("runner_sha256_at_execution",manifest.get("amended_runner_sha256",
                manifest.get("runner_sha256",manifest.get("script_sha256",protocol.get("runner_sha256","unknown"))))),
            "feature_core_hash_claim":manifest.get("feature_core_sha256_at_execution",manifest.get("core_sha256",
                protocol.get("feature_core_sha256","unknown"))),
            "evaluator_hash":evaluator,
            "historical_rollout_reused":"no",
            "compatibility_reason":notes,
        }
        rows.append(row)
    add("instance9_two_tree_role_features_train75_full_r01",
        old75_path/"reference_run_manifest.json",old75_path/"a1_config.json",
        "Historical label says train75, but its reference manifest records 55 Train + 20 Validation + 25 held out; a1_config uses 55 Train for fitness. It lists five common terminals, Pop100/G0-G9, GP seed42, depth5/node cap63, elitism1 and target depths2-4. Its source revision differs from pinned 98c9. Do not reuse its fitness/cache; no held-out outcome was read.")
    add("E13_full_day_role_features_seed50_r01",
        root/"gp_runs"/"E13_full_day_role_features_seed50_r01"/"manifest.json",
        root/"gp_runs"/"E13_full_day_role_features_seed50_r01"/"protocol.json",
        "100-order continuous full-day fitness on instances 9 and 10, Pop50, seed50 and only 7 terminals/tree; not Train75, not seed51/52. Claimed source commit is separately checked against file hashes.")
    add("E14_locked_start_positions_r02",
        root/"gp_runs"/"E14_locked_start_positions_r02"/"manifest.json",
        root/"gp_runs"/"E14_locked_start_positions_r02"/"protocol.json",
        "Locked-policy start-position sensitivity evaluation, not GP evolution; no Train fitness reuse.")
    add("E14_1_role50_multistart_validation_r01",
        root/"gp_runs"/"E14_1_role50_multistart_validation_r01"/"manifest.json",
        root/"gp_runs"/"E14_1_role50_multistart_validation_r01"/"protocol.json",
        "Role50 multi-start Validation/Dev selection, not Train75 GP evolution; no Train fitness reuse.")
    add("E14_2_validation_objective_r01",
        root/"gp_runs"/"E14_2_validation_objective_r01"/"manifest.json",
        root/"gp_runs"/"E14_2_validation_objective_r01"/"protocol.json",
        "Offline/multi-start selection objective comparison; no GP training reuse.")
    add("current_round_A",
        OUT/"manifest.json",OUT/"protocol.json",
        "This is the only new training context; historical caches are not loaded.")
    fields=list(rows[0]) if rows else []
    write_csv(OUT/"historical_compatibility.csv",rows,fields)
    return rows

def evaluator_contexts(source_hashes, overlay_hash, runner_sha, core_sha, support_sha,
                       partition, data_hashes):
    native_manifest=read_json(OUT/"native_build_manifest.json")
    base={"native_build_manifest":native_manifest,
          "hold_protocol":"experimental-fixed-tail-v1 for completed F4 rollout tails",
          "source_commit":SOURCE_COMMIT,"pinned_source_hashes":source_hashes,
          "gp_depth_node_overlay_sha256":overlay_hash,"e04_support_sha256":support_sha,
          "round_a_runner_sha256":runner_sha,"feature_core_sha256":core_sha,
          "data_hashes":data_hashes,"partition_orders_sha256":partition["partition_orders_sha256"],
          "source_orders_sha256":partition["source_orders_sha256"],
          "fleet_sha256":partition["fleet_sha256"],"instance":INSTANCE,"partition":"Train75",
          "simulator_seed":SIMULATOR_SEED,"contract":CONTRACT,"dispatch_seconds":600,
          "python_version":sys.version.split()[0],
          "coalescing":"E04 same-factory merge after feasibility: merge adjacent equal factories unless left visit has pickups and right visit has deliveries",
          "independent_audit":"pinned dpdp_v3_independent_audit.audit via E04 rollout wrapper",
          "independent_scorer":"pinned run_dpdp_insertion.verify and scorer source hash",
          "tie_breaking":"score then vehicle id, pickup index, delivery index; S chooses per-vehicle finalist, R chooses among finalists",
          "numeric_policy":e04.gp.NUMERIC_POLICY}
    contexts={}
    for f in FEATURE_SETS:
        role_s=core.schema_for(f,"S"); role_r=core.schema_for(f,"R")
        body={**base,"feature_set":f,"scaling":core.scaling_name(f),
              "S_schema":role_s,"R_schema":role_r,
              "effective_units":{"S":core.effective_units(f,"S"),"R":core.effective_units(f,"R")},
              "terminal_sampling":"uniform over role terminals" if f!="F7" else "uniform over 5 registered groups, then uniform within selected role group",
              "feature_implementation_sha256":core_sha}
        contexts[f]={"definition":body,"sha256":sha_bytes(canon(body).encode("utf-8"))}
    return base,contexts

def registered_protocol(source_hashes, overlay_hash, runner_sha, core_sha, support_sha,
                        partition, data_hashes, contexts):
    return {
        "experiment":"GP2T_FEATURE_MUT_DEPTH_I9_T75_Round_A",
        "run_id":OUT.name,"created_utc":utc_now(),"status":"registered_before_rollouts",
        "scope":{"round":"A only","feature_sets":FEATURE_SETS,"gp_seeds":GP_SEEDS,
                 "instance":INSTANCE,"split":f"first {TRAIN_ORDER_COUNT} of {TOTAL_SOURCE_ORDERS} original orders in stable chronological release order (75%); no validation",
                 "orders":TRAIN_ORDER_COUNT,"items":EXPECTED_TRAIN_ITEMS,"fleet_count":FLEET_COUNT,"population_positions":MAX_TRAIN_POSITIONS,
                 "maximum_new_preflight_rollouts":18,"maximum_workers":16,
                 "test25":"not accessed/scored","replay100":"not run",
                 "other_instances":"not read or evaluated"},
        "source":{"commit":SOURCE_COMMIT,"source_hashes":source_hashes,
                  "depth_node_overlay_sha256":overlay_hash,"runner_sha256":runner_sha,
                  "feature_core_sha256":core_sha,"E04_support_sha256":support_sha},
        "data":{f"instance{INSTANCE}_source_orders_sha256":partition["source_orders_sha256"],
                "train75_percent_payload_sha256":partition["partition_orders_sha256"],
                "fleet_sha256":partition["fleet_sha256"],"fleet_count":FLEET_COUNT,
                "item_count":EXPECTED_TRAIN_ITEMS,"full_source_orders":TOTAL_SOURCE_ORDERS,
                "split_rule":f"sort by parsed creation_time seconds; stable original row order breaks exact time ties; first {TRAIN_ORDER_COUNT} of {TOTAL_SOURCE_ORDERS} original order rows only",
                "boundary_ties":partition["boundary_tie_count"],"boundary_time_last_train":partition["boundary_first_release"],
                "boundary_time_first_test":partition["boundary_next_release"],"data_hashes":data_hashes},
        "simulator":{"simulator_seed":0,"dispatch_interval_seconds":600,
                     "contract":"dpdp-execution-commitment-v3","capacity":"source evaluator",
                     "LIFO":"source feasibility validator","same_factory_merge":"exact E04 coalesce function",
                     "independent_audit":True,"independent_scorer":True,
                     "only_released_orders_visible":True},
        "gp":{"architecture":"Q1p; ordered Sequencing S and Routing R trees co-evolve and share rollout J",
              "population":100,"generations":"G0-G9","initialization":depthmatched.INITIALIZATION_DESCRIPTION,
              "initial_randomness":"random.Random(GP seed), S and R generated separately in sequence using the feature sampling specified for F; no warm start",
              "function_set":["+","-","*","protected /"],"leaf_probability":{"feature":0.8,"constant":0.2},
              "constant_distribution":"round(U[-2,2],3)","protected_division_numeric_policy":e04.gp.NUMERIC_POLICY,
              "tournament":3,"elitism":2,"crossover_probability":0.80,
              "mutation_probability":0.30,"crossover_and_mutation_trials":"independent Bernoulli trials, crossover then mutation; at most one role tree per event",
              "role_mating":"S with S; R with R; selected role uniform 50/50",
              "mutation":depthmatched.MUTATION_DESCRIPTION,
              "max_depth_root_zero":8,"max_nodes_each_tree":511,"max_nodes_pair":1022,
              "run_fitness":f"minimize Train75% J = km/{DISTANCE_DIVISOR} + delay_seconds*10000/3600",
              "evolution_rank":"(J, total delay seconds, total nodes, S hash, R hash); complexity is a tie-break only",
              "run_champion_rank":"(J, total delay seconds, total nodes, ordered pair AST hashes)",
              "feature_sets":{f:{"S":core.schema_for(f,"S"),"R":core.schema_for(f,"R"),
                                 "scaling":core.scaling_name(f),
                                 "effective_units":{"S":core.effective_units(f,"S"),"R":core.effective_units(f,"R")},
                                 "sampling":"group-uniform-then-terminal-uniform" if f=="F7" else "terminal-uniform"}
                               for f in FEATURE_SETS},
              "feature_definitions":FEATURE_FORMULAS,
              "pickup_timeline_adapter":"forecast row start + dock + unload + cumulative loading duration through last item of this group; source Vehicle._service unloads before loading and Order.pickup records after each item load",
              "delivery_timeline":"source forecast completion at arrival, matching DPDPVehicle.on_service_finish and independent J scorer semantics",
              "committed_prefix_adapter":"v3 candidate enumeration locks future[0] when destination exists; R3 uses forecast leave of that locked destination, else active current service leave, else exact zero for no committed work. R12 starts from destination factory/current active factory/current origin respectively.",
              "feature_cache":"forecast metrics are reused; before route summary is per group, after metrics from insertion candidate are reused unless E04 coalescing changes route, then validated and forecast once again"},
        "round_schedule":{"executed":"F0-F7 x GP seeds 51,52; Pop100; G0-G9; mutation 0.30 only",
                          "future_mutation_rates_registered_for_B_only":[0.30,0.20,0.15,0.10,0.05],
                          "hard_max_mutation_rate":0.30,"rounds_B_to_E":"not executed"},
        "preflight_budget_amendment":{"reason":"Two superseded preflight batches each dispatched six tasks but failed before durable collection of five outcomes. No valid result or fitness from either run is reused. The recovery batch is explicitly budgeted before any valid training rollout.",
            "superseded_runs":[
                {"run_id":"GP2T_FEATURE_MUT_DEPTH_I9_T75_r02","dispatched_upper_bound":6,"recorded_failures":1,"uncollected_outcomes":5,"root_cause":"undefined worker dispatch target"},
                {"run_id":"GP2T_FEATURE_MUT_DEPTH_I9_T75_r03","dispatched_upper_bound":6,"recorded_failures":1,"uncollected_outcomes":5,"root_cause":"missing terminal failure continuation in batch collector"},
                {"run_id":"GP2T_FEATURE_MUT_DEPTH_I9_T75_r04","dispatched_upper_bound":0,"recorded_failures":0,"uncollected_outcomes":0,"root_cause":"preflight task label field path; stopped before dispatch"},
                {"run_id":"GP2T_FEATURE_MUT_DEPTH_I9_T75_r05","dispatched_upper_bound":1,"recorded_failures":1,"uncollected_outcomes":0,"root_cause":"R16 guard used nonpositive-option count instead of feasible candidate count"}],
            "previous_dispatch_upper_bound":PRIOR_FAILED_PREFLIGHT_DISPATCH_UPPER_BOUND,
            "previous_recorded_failures":2,"previous_uncollected_outcomes":10,
            "additional_recovery_dispatches":6,"campaign_preflight_dispatch_upper_bound":19,
            "previous_results_used_as_fitness":False},
        "rollouts":{"preflight_maximum_campaign_dispatches":19,"preflight_recovery_batch_size":6,"preflight_recovery_mode":"one task at a time until each exact-key outcome is durably saved",
                     "training_positions":MAX_TRAIN_POSITIONS,
                     "training_rollout_cache":"new E13 Round A SQLite only; no historical result/cache reads",
                     "max_retries_per_training_task":MAX_RETRIES,"preflight_retry":"none; stop and diagnose within six physical attempts",
                     "no_candidate_or_forecast_traces":"candidate alternatives, decision traces, simulation logs and full forecasts are not retained"},
        "accounting":{"process_pool":"one Windows spawn ProcessPoolExecutor, max 16 workers total, reused across all 16 configurations",
                      "numerical_threads":1,"progress_interval_seconds":12,
                      "checkpoint":"after every generation and before G0; RNG state, active population hash references, champion and completed rollout ledger",
                      "sqlite":"single parent writer; compressed result/diagnostic blobs; integrity_check after run",
                      "storage_budget_bytes":MAX_LOCAL_BYTES},
        "selection_for_B":{"source":"Train75 only; no Validation/Test",
                           "per_run_champion":"minimum over G0-G9 by registered run_champion_rank",
                           "feature_rank":"F1-F7 by (median two-seed champion J, max two-seed champion J, mean total nodes, feature-set code)",
                           "rule":"choose best F1-F7; if it is not F6/F7, retain the best of F6/F7 as second; if the best is F6/F7, retain the best remaining F1-F7. F0 is a baseline and is excluded from the two retained sets.",
                           "Dev_used":"no"},
        "evaluation_contexts":contexts,
    }

def validate_protocol_immutable(out, protocol):
    path=out/"protocol.json"
    if path.exists():
        existing=read_json(path)
        protocol["created_utc"]=existing.get("created_utc",protocol.get("created_utc"))
    raw=json.dumps(protocol,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    digest=sha_bytes(raw.encode("utf-8"))
    if path.exists():
        existing=path.read_bytes()
        if sha_bytes(existing)!=digest:
            raise RuntimeError("Existing protocol.json does not match current source/config; refusing overwrite/resume")
    else:
        atomic_text(path,raw)
    return digest

def open_db(path):
    db=sqlite3.connect(path,timeout=120)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS runs(run_id TEXT PRIMARY KEY,feature_set TEXT NOT NULL,gp_seed INTEGER NOT NULL,
        status TEXT NOT NULL,next_generation INTEGER NOT NULL,started_utc TEXT,completed_utc TEXT);
    CREATE TABLE IF NOT EXISTS evaluations(eval_key TEXT PRIMARY KEY,context_hash TEXT NOT NULL,feature_set TEXT NOT NULL,
        gp_seed INTEGER NOT NULL,pair_hash TEXT NOT NULL,hash_s TEXT NOT NULL,hash_r TEXT NOT NULL,
        result_z BLOB NOT NULL,diagnostics_z BLOB NOT NULL,source_kind TEXT NOT NULL,created_utc TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS failures(id INTEGER PRIMARY KEY AUTOINCREMENT,eval_key TEXT NOT NULL,run_id TEXT NOT NULL,
        generation INTEGER NOT NULL,attempt INTEGER NOT NULL,error_type TEXT NOT NULL,error_text TEXT NOT NULL,created_utc TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS pairs(run_id TEXT NOT NULL,pair_hash TEXT NOT NULL,hash_s TEXT NOT NULL,hash_r TEXT NOT NULL,
        nodes_s INTEGER NOT NULL,nodes_r INTEGER NOT NULL,depth_s INTEGER NOT NULL,depth_r INTEGER NOT NULL,
        first_generation INTEGER NOT NULL,PRIMARY KEY(run_id,pair_hash));
    CREATE TABLE IF NOT EXISTS trees(run_id TEXT NOT NULL,role TEXT NOT NULL,tree_hash TEXT NOT NULL,nodes INTEGER NOT NULL,
        depth INTEGER NOT NULL,feature_counts_z BLOB NOT NULL,operator_counts_z BLOB NOT NULL,
        PRIMARY KEY(run_id,role,tree_hash));
    CREATE TABLE IF NOT EXISTS active_trees(run_id TEXT NOT NULL,role TEXT NOT NULL,tree_hash TEXT NOT NULL,data_z BLOB NOT NULL,
        PRIMARY KEY(run_id,role,tree_hash));
    CREATE TABLE IF NOT EXISTS positions(run_id TEXT NOT NULL,generation INTEGER NOT NULL,position INTEGER NOT NULL,
        pair_hash TEXT NOT NULL,eval_key TEXT NOT NULL,parent_hashes TEXT NOT NULL,operator_json TEXT NOT NULL,
        PRIMARY KEY(run_id,generation,position));
    CREATE TABLE IF NOT EXISTS generation_stats(run_id TEXT NOT NULL,generation INTEGER NOT NULL,row_z BLOB NOT NULL,
        PRIMARY KEY(run_id,generation));
    CREATE TABLE IF NOT EXISTS operator_stats(run_id TEXT NOT NULL,offspring_generation INTEGER NOT NULL,operation TEXT NOT NULL,
        row_z BLOB NOT NULL,PRIMARY KEY(run_id,offspring_generation,operation));
    CREATE TABLE IF NOT EXISTS winners(run_id TEXT PRIMARY KEY,winner_z BLOB NOT NULL);
    CREATE TABLE IF NOT EXISTS checkpoint(singleton INTEGER PRIMARY KEY CHECK(singleton=1),payload_z BLOB NOT NULL,updated_utc TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS run_checkpoints(run_id TEXT PRIMARY KEY,payload_z BLOB NOT NULL,updated_utc TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS eval_links(run_id TEXT NOT NULL,eval_key TEXT NOT NULL,source_kind TEXT NOT NULL,
        linked_utc TEXT NOT NULL,PRIMARY KEY(run_id,eval_key,source_kind));
    CREATE TABLE IF NOT EXISTS runtime_events(id INTEGER PRIMARY KEY AUTOINCREMENT,stage TEXT NOT NULL,
        event TEXT NOT NULL,details_z BLOB NOT NULL,created_utc TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS rollout_calls(id INTEGER PRIMARY KEY AUTOINCREMENT,eval_key TEXT NOT NULL,
        run_id TEXT NOT NULL,stage TEXT NOT NULL,generation INTEGER,attempt INTEGER NOT NULL,status TEXT NOT NULL,
        elapsed_seconds REAL,worker_pid INTEGER,error_type TEXT,error_text TEXT,created_utc TEXT NOT NULL);
    """)
    db.commit()
    return db

def sqlite_get_checkpoint(db):
    row=db.execute("SELECT payload_z FROM checkpoint WHERE singleton=1").fetchone()
    return blob_json(row[0]) if row else None

def sqlite_set_checkpoint(db,payload):
    db.execute("INSERT INTO checkpoint(singleton,payload_z,updated_utc) VALUES(1,?,?) "
               "ON CONFLICT(singleton) DO UPDATE SET payload_z=excluded.payload_z,updated_utc=excluded.updated_utc",
               (db_blob(payload),utc_now()))
    db.commit()
    atomic_text(OUT/"checkpoint.json",json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+"\n")

def checkpoint_for(db,run_id):
    row=db.execute("SELECT payload_z FROM run_checkpoints WHERE run_id=?",(run_id,)).fetchone()
    return blob_json(row[0]) if row else None

def save_run_checkpoint(db,payload):
    run_id=payload["run_id"]
    raw=db_blob(payload)
    db.execute("INSERT INTO run_checkpoints(run_id,payload_z,updated_utc) VALUES(?,?,?) "
               "ON CONFLICT(run_id) DO UPDATE SET payload_z=excluded.payload_z,updated_utc=excluded.updated_utc",
               (run_id,raw,utc_now()))
    db.commit()
    atomic_text(OUT/f"checkpoint_{run_id}.json",json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+"\n")

def event(db,stage,name,details):
    db.execute("INSERT INTO runtime_events(stage,event,details_z,created_utc) VALUES(?,?,?,?)",
               (stage,name,db_blob(details),utc_now()))
    db.commit()

def pair_identity(pair,feature_set,gp,limits):
    info=core.pair_info(pair,feature_set,gp,limits)
    pair_hash=sha_bytes(canon(list(info["hashes"])).encode("utf-8"))
    return info,pair_hash

def tree_profile(tree,role,feature_set,gp,limits):
    with core.role_scope(feature_set,role,gp):
        nodes,depth=gp.validate_tree(tree,limits)
        features=Counter(); operators=Counter(); stack=[tree]
        while stack:
            n=stack.pop()
            if n.op=="feature": features[str(n.value)]+=1
            elif n.op=="const": pass
            else:
                operators[str(n.op)]+=1; stack.extend(n.args)
        digest=gp.tree_hash(tree); canonical=gp.canonical(tree)
    return {"hash":digest,"canonical":canonical,"nodes":nodes,"depth":depth,
            "features":dict(features),"operators":dict(operators)}

def register_tree(db,run_id,profile):
    db.execute("INSERT OR IGNORE INTO trees VALUES(?,?,?,?,?,?,?)",
        (run_id,profile["role"],profile["hash"],profile["nodes"],profile["depth"],
         db_blob(profile["features"]),db_blob(profile["operators"])))

def register_active_tree(db,run_id,role,tree,feature_set,gp,limits):
    p=tree_profile(tree,role,feature_set,gp,limits)
    register_tree(db,run_id,{**p,"role":role})
    with core.role_scope(feature_set,role,gp):
        data=tree.data()
        if core.tree_hash(tree,role,feature_set,gp)!=p["hash"]: raise RuntimeError("Active AST hash changed")
    db.execute("INSERT OR REPLACE INTO active_trees VALUES(?,?,?,?)",
               (run_id,role,p["hash"],zlib.compress(canon(data).encode("utf-8"),6)))
    return p

def load_active_tree(db,run_id,role,digest,feature_set,gp,limits):
    row=db.execute("SELECT data_z FROM active_trees WHERE run_id=? AND role=? AND tree_hash=?",
                    (run_id,role,digest)).fetchone()
    if row is None: raise RuntimeError(f"Checkpoint AST missing: {run_id}/{role}/{digest}")
    tree=gp.parse_node(json.loads(zlib.decompress(row[0]).decode("utf-8")))
    if core.tree_hash(tree,role,feature_set,gp)!=digest:
        raise RuntimeError("Checkpoint AST SHA mismatch")
    core.validate_tree(tree,role,feature_set,gp,limits)
    return tree

def make_ramped_population(rng,role,feature_set,gp,limits,state):
    specs=depthmatched.ramped_specs()
    rng.shuffle(specs)
    population=[]; init=[]
    state["feature_set"]=feature_set; state["active_role"]=role
    for pos,(target,full) in enumerate(specs):
        tree=core.random_tree_for_role(gp,rng,target,full,role,feature_set)
        nodes,depth=core.validate_tree(tree,role,feature_set,gp,limits)
        if depth>target or (full and depth!=target):
            raise RuntimeError(f"Ramped-Half-and-Half depth error {feature_set}/{role}/{target}/{full}/{depth}")
        population.append(tree)
        init.append({"position":pos,"target_depth":target,"method":"full" if full else "grow",
                     "actual_depth":depth,"nodes":nodes,"hash":core.tree_hash(tree,role,feature_set,gp)})
    counts=Counter((x["target_depth"],x["method"]) for x in init)
    if len(population)!=POPULATION:
        raise RuntimeError("Incorrect initial population size")
    depthmatched.validate_ramp(counts)
    return population,init

def initial_run_state(run_id,feature_set,gp_seed,gp,state,limits):
    rng=random.Random(gp_seed)
    s_pop,s_init=make_ramped_population(rng,"S",feature_set,gp,limits,state)
    r_pop,r_init=make_ramped_population(rng,"R",feature_set,gp,limits,state)
    population=list(zip(s_pop,r_pop))
    if len(population)!=POPULATION: raise RuntimeError("G0 population size mismatch")
    pairs=[]
    for pair in population:
        info,pair_hash=pair_identity(pair,feature_set,gp,limits)
        pairs.append({"hashes":list(info["hashes"]),"pair_hash":pair_hash})
    meta={"run_id":run_id,"feature_set":feature_set,"gp_seed":gp_seed,
          "g0_S_initialization":s_init,"g0_R_initialization":r_init,
          "G0_role_tree_same":sum(x["hashes"][0]==x["hashes"][1] for x in pairs),
          "G0_pair_structure": "independently sampled S/R trees using the shared run RNG in sequence"}
    if feature_set=="F0":
        # Persist G0 parity for F1 comparison from the same seed later.
        meta["G0_hashes_ordered"]= [x["hashes"] for x in pairs]
    return {"run_id":run_id,"feature_set":feature_set,"gp_seed":gp_seed,
            "next_generation":0,"rng_state":jsonable(rng.getstate()),
            "population":pairs,"provenance":[{"parents":[],"operators":[
                f"ramped_{item['method']}_depth{item['target_depth']}_S_and_R"],"fallback":0}
                for item in s_init],
            "hof":None,"best_so_far_J":None,"meta":meta}

def restore_population(db,checkpoint,gp,limits):
    feature_set=checkpoint["feature_set"]; run_id=checkpoint["run_id"]
    pop=[]
    for pair in checkpoint["population"]:
        s=load_active_tree(db,run_id,"S",pair["hashes"][0],feature_set,gp,limits)
        r=load_active_tree(db,run_id,"R",pair["hashes"][1],feature_set,gp,limits)
        pop.append((s,r))
    return pop

class ProgressSampler:
    """Small Win32 sampler for machine/process CPU and process-tree memory."""
    def __init__(self):
        self.ok=os.name=="nt"; self.reason=""
        self.logical=os.cpu_count() or 1
        if self.ok:
            try:
                import ctypes
                from ctypes import wintypes
                self.ctypes=ctypes; self.wintypes=wintypes
                self.k=ctypes.WinDLL("kernel32",use_last_error=True)
                class FT(ctypes.Structure): _fields_=[("lo",wintypes.DWORD),("hi",wintypes.DWORD)]
                self.FT=FT
                self.k.GetSystemTimes.argtypes=[ctypes.POINTER(FT),ctypes.POINTER(FT),ctypes.POINTER(FT)]
                self.k.GetSystemTimes.restype=wintypes.BOOL
                self.k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
                self.k.OpenProcess.restype=wintypes.HANDLE
                self.k.GetProcessTimes.argtypes=[wintypes.HANDLE,ctypes.POINTER(FT),ctypes.POINTER(FT),ctypes.POINTER(FT),ctypes.POINTER(FT)]
                self.k.GetProcessTimes.restype=wintypes.BOOL
                self.k.CloseHandle.argtypes=[wintypes.HANDLE]
                self.last=self._sample()
            except Exception as exc:
                self.ok=False; self.reason=f"Win32 CPU sampler unavailable: {type(exc).__name__}: {exc}"
        else: self.reason="CPU process-tree sampler is Windows-only"
    @staticmethod
    def _num(ft): return (int(ft.hi)<<32)|int(ft.lo)
    def _sample(self):
        idle=self.FT(); kernel=self.FT(); user=self.FT()
        if not self.k.GetSystemTimes(self.ctypes.byref(idle),self.ctypes.byref(kernel),self.ctypes.byref(user)):
            raise OSError("GetSystemTimes failed")
        proc=0
        try:
            from multiprocessing import active_children
            pids=[os.getpid()]+[p.pid for p in active_children() if p.pid]
        except Exception: pids=[os.getpid()]
        for pid in set(pids):
            h=self.k.OpenProcess(0x1000,False,int(pid))
            if not h: continue
            try:
                creation=self.FT(); exit_time=self.FT(); kt=self.FT(); ut=self.FT()
                if self.k.GetProcessTimes(h,self.ctypes.byref(creation),self.ctypes.byref(exit_time),self.ctypes.byref(kt),self.ctypes.byref(ut)):
                    proc+=self._num(kt)+self._num(ut)
            finally: self.k.CloseHandle(h)
        return {"idle":self._num(idle),"kernel":self._num(kernel),"user":self._num(user),"proc":proc,
                "pids":len(set(pids)),"wall":time.perf_counter()}
    def sample(self):
        if not self.ok: return {"machine_cpu_percent":"NA","python_tree_cpu_percent":"NA","live_python_processes":"NA","reason":self.reason}
        try:
            now=self._sample(); old=self.last; self.last=now
            dt=max(1,now["kernel"]+now["user"]-old["kernel"]-old["user"])
            busy=max(0,dt-(now["idle"]-old["idle"]))
            proc=max(0,now["proc"]-old["proc"])
            wall=max(1e-9,now["wall"]-old["wall"])
            machine=100*busy/dt
            group=100*(proc/1e7)/wall/max(1,self.logical)
            return {"machine_cpu_percent":round(machine,2),"python_tree_cpu_percent":round(group,2),
                    "live_python_processes":now["pids"],"reason":"Win32 GetSystemTimes/GetProcessTimes; process CPU divided by logical CPU count"}
        except Exception as exc:
            self.ok=False; self.reason=f"Win32 CPU sample failed: {type(exc).__name__}: {exc}"
            return {"machine_cpu_percent":"NA","python_tree_cpu_percent":"NA","live_python_processes":"NA","reason":self.reason}

def feature_and_operator_counts(tree,role,feature_set,gp,limits):
    profile=tree_profile(tree,role,feature_set,gp,limits)
    return profile

def individual(pair,feature_set,gp,limits,result,first_generation):
    info,pair_hash=pair_identity(pair,feature_set,gp,limits)
    j=decimal(result["J_recalculated"])
    delay=decimal(result["total_delay_seconds"])
    return {"genes":tuple(pair),"hashes":tuple(info["hashes"]),"pair_hash":pair_hash,
            "info":info,"J":j,"delay":delay,"result":result,"first_generation":first_generation}

def rank_key(record):
    return (record["J"],record["delay"],record["info"]["total_nodes"],
            record["info"]["hashes"][0],record["info"]["hashes"][1])

def blank_operator_stats():
    def blank():
        return {k:0 for k in ("requested","success","unchanged","attempts","rejected_depth",
            "rejected_nodes","fallback","same_depth","increased_depth","decreased_depth",
            "role_sequence","role_routing")}
    return {"crossover":blank(),"mutation":blank(),"offspring_changed":0,"fallback_offspring":0,
            "offspring_total":0,"crossover_ast_changes":0,"mutation_ast_changes":0}

def breed_pairs(rng,ranked,feature_set,gp,limits,state,operator_counts):
    ranked=sorted(ranked,key=rank_key)
    next_pairs=[]; provenance=[]
    for parent in ranked[:ELITISM]:
        next_pairs.append(parent["genes"])
        provenance.append({"parents":[list(parent["hashes"])],"operators":["elite"],"fallback":0})
    def select():
        return min((rng.choice(ranked) for _ in range(TOURNAMENT)),key=rank_key)
    while len(next_pairs)<POPULATION:
        parent=select(); child=list(parent["genes"]); original_hashes=parent["hashes"]
        ops=[]; fallback=False; donor_hashes=[]
        if rng.random()<CROSSOVER_RATE:
            role=rng.randrange(2); donor=select(); donor_hashes.append(list(donor["hashes"]))
            stat=operator_counts["crossover"]; stat["requested"]+=1
            stat["role_sequence" if role==0 else "role_routing"]+=1
            role_name=("S","R")[role]; gpstats={}; state["active_role"]=role_name; state["feature_set"]=feature_set
            with core.role_scope(feature_set,role_name,gp):
                crossed=gp.crossover(rng,child[role],donor["genes"][role],limits,gpstats)
            core.validate_tree(crossed,role_name,feature_set,gp,limits)
            stat["attempts"]+=gpstats.get("attempts",0); stat["rejected_depth"]+=gpstats.get("rejected_depth",0)
            stat["rejected_nodes"]+=gpstats.get("rejected_nodes",0); stat["fallback"]+=gpstats.get("fallback",0)
            if gpstats.get("changed",0):
                child[role]=crossed; stat["success"]+=1; operator_counts["crossover_ast_changes"]+=1; ops.append("crossover:"+role_name)
            else:
                stat["unchanged"]+=1; fallback=fallback or bool(gpstats.get("fallback",0))
        if rng.random()<MUTATION_RATE:
            role=rng.randrange(2); role_name=("S","R")[role]
            stat=operator_counts["mutation"]; stat["requested"]+=1; stat["role_sequence" if role==0 else "role_routing"]+=1
            gpstats={}; state["active_role"]=role_name; state["feature_set"]=feature_set
            with core.role_scope(feature_set,role_name,gp):
                mutated=depthmatched.mutate(gp,rng,child[role],limits,gpstats)
            core.validate_tree(mutated,role_name,feature_set,gp,limits)
            stat["attempts"]+=gpstats.get("attempts",0); stat["rejected_depth"]+=gpstats.get("rejected_depth",0)
            stat["rejected_nodes"]+=gpstats.get("rejected_nodes",0); stat["fallback"]+=gpstats.get("fallback",0)
            for k in ("same_depth","increased_depth","decreased_depth"): stat[k]+=gpstats.get(k,0)
            if gpstats.get("changed",0):
                child[role]=mutated; stat["success"]+=1; operator_counts["mutation_ast_changes"]+=1; ops.append("mutation:"+role_name)
            else:
                stat["unchanged"]+=1; fallback=fallback or bool(gpstats.get("fallback",0))
        child=tuple(child); info,_=pair_identity(child,feature_set,gp,limits)
        changed=tuple(info["hashes"])!=tuple(original_hashes)
        operator_counts["offspring_total"]+=1
        if changed: operator_counts["offspring_changed"]+=1
        if fallback: operator_counts["fallback_offspring"]+=1
        parents=[list(original_hashes)]+donor_hashes
        next_pairs.append(child)
        provenance.append({"parents":parents,"operators":ops or ["reproduction"],"fallback":int(fallback)})
    if len(next_pairs)!=POPULATION: raise RuntimeError("Breeding changed population size")
    return next_pairs,provenance

def register_pair_and_position(db,run_id,generation,position,pair,feature_set,gp,limits,
                               parents,operators,eval_key):
    info,pair_hash=pair_identity(pair,feature_set,gp,limits)
    for role,tree in zip(("S","R"),pair):
        prof=tree_profile(tree,role,feature_set,gp,limits); register_tree(db,run_id,{**prof,"role":role})
        with core.role_scope(feature_set,role,gp): data=tree.data()
        db.execute("INSERT OR IGNORE INTO active_trees VALUES(?,?,?,?)",
                   (run_id,role,prof["hash"],zlib.compress(canon(data).encode("utf-8"),9)))
    db.execute("INSERT OR IGNORE INTO pairs VALUES(?,?,?,?,?,?,?, ?,?)",
        (run_id,pair_hash,info["hashes"][0],info["hashes"][1],info["nodes"][0],info["nodes"][1],
         info["depths"][0],info["depths"][1],generation))
    db.execute("INSERT OR REPLACE INTO positions VALUES(?,?,?,?,?,?,?)",
        (run_id,generation,position,pair_hash,eval_key,canon(list(parents)),canon(list(operators))))
    return info,pair_hash

def load_population(db,run_id,hash_rows,feature_set,gp,limits):
    result=[]
    for hashes in hash_rows:
        pair=(load_active_tree(db,run_id,"S",hashes[0],feature_set,gp,limits),
              load_active_tree(db,run_id,"R",hashes[1],feature_set,gp,limits))
        result.append(pair)
    return result

def build_eval_key(feature_set,gp_seed,pair,contexts,gp,limits,partition):
    info,_=pair_identity(pair,feature_set,gp,limits)
    identity={"feature_context_sha256":contexts[feature_set]["sha256"],"feature_set":feature_set,
              "gp_seed":gp_seed,"tree_hashes_ordered":list(info["hashes"]),"architecture":"Q1p",
              "instance":INSTANCE,"partition":"Train75","simulator_seed":SIMULATOR_SEED,
              "contract":CONTRACT,"source_commit":SOURCE_COMMIT}
    return sha_bytes(canon(identity).encode("utf-8")),identity

def validate_rollout_result(result,eval_key,partition,expected_hashes):
    if result.get("eval_key")!=eval_key: raise RuntimeError("Worker result eval key mismatch")
    if result.get("audit_status")!="PASS": raise RuntimeError("Independent v3 audit failed")
    if tuple(result.get("tree_hashes_ordered",()))!=tuple(expected_hashes): raise RuntimeError("Worker AST order/hash mismatch")
    if int(result.get("orders",-1))!=partition["orders_count"] or int(result.get("items",-1))!=partition["items"]: raise RuntimeError("Rollout incomplete for configured Train75% partition")
    if result.get("orders_sha256")!=partition["partition_orders_sha256"]: raise RuntimeError("Worker scored the wrong Train75 payload")
    score=decimal(result["total_distance_km"])/Decimal(FLEET_COUNT)+decimal(result["total_delay_seconds"])*Decimal(10000)/Decimal(3600)
    reported=decimal(result["J_reported"])
    if abs(score-reported)>Decimal("0.0001") or abs(score-decimal(result["J_recalculated"]))>Decimal("0.0000000001"):
        raise RuntimeError(f"Independent J accounting mismatch: {score}/{reported}/{result['J_recalculated']}")
    if not result.get("initial_locations_sha256"): raise RuntimeError("Initial vehicle-location evidence missing")
    return str(score)

def make_initial_population(feature_set,gp_seed,gp,limits,state):
    rng=random.Random(gp_seed)
    s,s_meta=make_ramped_population(rng,"S",feature_set,gp,limits,state)
    r,r_meta=make_ramped_population(rng,"R",feature_set,gp,limits,state)
    pairs=list(zip(s,r))
    if len(pairs)!=POPULATION: raise RuntimeError("G0 population must contain 100 ordered pairs")
    rows=[]
    for role,trees,metas in (("S",s,s_meta),("R",r,r_meta)):
        for tree,meta in zip(trees,metas):
            rows.append({"feature_set":feature_set,"gp_seed":gp_seed,"role":role,**meta})
    return pairs,rng,rows

def tree_data_scoped(tree,role,feature_set,gp):
    with core.role_scope(feature_set,role,gp): return tree.data()

def task_for_eval(feature_set,gp_seed,pair,contexts,gp,limits,partition):
    key,identity=build_eval_key(feature_set,gp_seed,pair,contexts,gp,limits,partition)
    task={"eval_key":key,"seed_gp":gp_seed,"architecture":"Q1p",
          "trees":[tree_data_scoped(pair[0],"S",feature_set,gp),tree_data_scoped(pair[1],"R",feature_set,gp)],
          "instance":INSTANCE,"partition":"train","feature_set":feature_set,
          "capture_decisions":True}
    info,pair_hash=pair_identity(pair,feature_set,gp,limits)
    return {"key":key,"identity":identity,"task":task,"hashes":list(info["hashes"]),"pair_hash":pair_hash}

def fetch_eval(db,key):
    row=db.execute("SELECT result_z,diagnostics_z FROM evaluations WHERE eval_key=?",(key,)).fetchone()
    if row is None: return None
    result=blob_json(row[0]); diagnostics=blob_json(row[1])
    result["feature_diagnostics"]=diagnostics
    return result

def save_eval_result(db,entry,result,source_kind):
    diagnostics=result.pop("feature_diagnostics",{})
    result_z=db_blob(result); diag_z=db_blob(diagnostics)
    identity=entry["identity"]
    db.execute("INSERT OR IGNORE INTO evaluations(eval_key,context_hash,feature_set,gp_seed,pair_hash,hash_s,hash_r,"
               "result_z,diagnostics_z,source_kind,created_utc) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
               (entry["key"],identity["feature_context_sha256"],identity["feature_set"],identity["gp_seed"],
                entry["pair_hash"],entry["hashes"][0],entry["hashes"][1],result_z,diag_z,source_kind,utc_now()))
    db.execute("INSERT OR IGNORE INTO eval_links VALUES(?,?,?,?)",
               (OUT.name,entry["key"],source_kind,utc_now()))
    result["feature_diagnostics"]=diagnostics

def _pool_probe(index,seed,delay):
    # A simulator-free spawn/ordering check; it never touches GP or simulator RNG.
    time.sleep(float(delay))
    return int(index),random.Random(int(seed)).random()

def check_pool_order(pool,workers):
    jobs=[(i,1000+i,((5-i%5)*0.01)) for i in range(min(8,workers))]
    futures=[pool.submit(_pool_probe,*job) for job in jobs]
    completed=[future.result() for future in futures]
    expected=[(i,random.Random(1000+i).random()) for i in range(len(jobs))]
    ordered=sorted(completed,key=lambda x:x[0])
    if ordered!=expected: raise RuntimeError("Spawn worker completion order affected deterministic task outputs")
    return {"status":"PASS","pool_workers":workers,"probe_tasks":len(jobs),
            "delayed_completion_order":True,"rng_independent_from_parent":True}

def _is_infrastructure_error(exc):
    from concurrent.futures.process import BrokenProcessPool
    return isinstance(exc,(OSError,TimeoutError,BrokenProcessPool,MemoryError))

def run_eval_batch(pool,db,entries,partition,source_kind,progress_state,progress_sampler,
                   ram_monitor,workers,run_wall_start,progress_rows,progress_path,
                   retry_counts=None,preflight=False):
    retry_counts=retry_counts if retry_counts is not None else Counter()
    by_key={x["key"]:x for x in entries}
    result_cache={}; requested=len(entries)
    for key in by_key:
        cached=fetch_eval(db,key)
        if cached is not None: result_cache[key]=cached
    fresh={k:v for k,v in by_key.items() if k not in result_cache}
    progress_state["cache_hits"]=requested-len(fresh)
    if preflight and len(fresh)>MAX_PREFLIGHT_ROLLOUTS:
        raise RuntimeError("Preflight physical rollout budget exceeded")
    pending={}; submitted_at={}; finished_times=[]; started=time.perf_counter()
    for key,entry in fresh.items():
        pending[pool.submit(worker_rollout,entry["task"])]=entry
        submitted_at[key]=time.perf_counter()
    progress_state.update({"stage":source_kind,"config":progress_state.get("config",""),
        "generation":progress_state.get("generation",""),"done":0,"total":len(pending),
        "queue":len(pending),"stage_started":started,"max_task_seconds":0.0})
    retries_this_batch=Counter(); last_emit=0.0; terminal_failures=[]
    while pending:
        done,_=wait(tuple(pending),timeout=1.0,return_when=FIRST_COMPLETED)
        now=time.perf_counter()
        for future in done:
            entry=pending.pop(future); key=entry["key"]
            try:
                result=future.result()
                validate_rollout_result(result,key,partition,entry["hashes"])
                save_eval_result(db,entry,result,source_kind)
                fail_count=db.execute("SELECT COUNT(*) FROM failures WHERE eval_key=?",(key,)).fetchone()[0]
                db.execute("INSERT INTO rollout_calls(eval_key,run_id,stage,generation,attempt,status,elapsed_seconds,worker_pid,created_utc) "
                           "VALUES(?,?,?,?,?,?,?,?,?)",(key,progress_state.get("run_id","preflight"),source_kind,
                            progress_state.get("generation"),int(fail_count)+1,"PASS",float(result.get("elapsed_seconds",0.0)),
                            int(result.get("worker_pid",0)),utc_now()))
                db.commit()
                result_cache[key]=result
                finished_times.append(float(result.get("elapsed_seconds",0.0)))
                progress_state["done"]+=1
            except Exception as exc:
                infra=_is_infrastructure_error(exc)
                attempt=int(db.execute("SELECT COUNT(*) FROM failures WHERE eval_key=?",(key,)).fetchone()[0])
                retries_this_batch[key]=attempt
                db.execute("INSERT INTO failures(eval_key,run_id,generation,attempt,error_type,error_text,created_utc) VALUES(?,?,?,?,?,?,?)",
                    (key,progress_state.get("run_id","preflight"),int(progress_state.get("generation") or -1),
                     attempt+1,type(exc).__name__,str(exc)[:3000],utc_now()))
                db.execute("INSERT INTO rollout_calls(eval_key,run_id,stage,generation,attempt,status,elapsed_seconds,worker_pid,error_type,error_text,created_utc) "
                           "VALUES(?,?,?,?,?,?,?,?,?,?,?)",(key,progress_state.get("run_id","preflight"),source_kind,
                            progress_state.get("generation"),attempt+1,"FAIL",max(0.0,time.perf_counter()-submitted_at.get(key,time.perf_counter())),
                            0,type(exc).__name__,str(exc)[:3000],utc_now()))
                db.commit()
                if infra and not preflight and attempt<MAX_RETRIES:
                    retries_this_batch[key]+=1; retry_counts[key]+=1
                    pending[pool.submit(worker_rollout,entry["task"])]=entry
                    submitted_at[key]=time.perf_counter(); progress_state["queue"]=len(pending)
                    continue
                event(db,source_kind,"rollout_failure",{"eval_key":key,"infrastructure":infra,
                      "error_type":type(exc).__name__,"error":str(exc)[:2000],"retry_count":attempt})
                progress_state["done"]+=1
                terminal_failures.append((key,type(exc).__name__,str(exc)))
                progress_state["queue"]=len(pending)
                continue
            progress_state["queue"]=len(pending)
            progress_state["max_task_seconds"]=max(progress_state["max_task_seconds"],
                float(result.get("elapsed_seconds",0.0)))
        if time.perf_counter()-last_emit>=12.0:
            last_emit=time.perf_counter(); sample=progress_sampler.sample()
            mem=ram_monitor.stats()
            elapsed=time.perf_counter()-run_wall_start
            done_n=int(progress_state["done"]); total_n=int(progress_state["total"])
            speed=done_n/max(1e-9,time.perf_counter()-started)
            remaining=max(0,total_n-done_n)
            eta=remaining/max(speed,1e-9) if done_n else None
            try:
                from multiprocessing import active_children
                alive=sum(1 for p in active_children() if p.is_alive())
            except Exception: alive="NA"
            row={"utc":utc_now(),"elapsed_campaign_seconds":round(elapsed,3),
                 "elapsed_runner_seconds":round(time.perf_counter()-progress_state["runner_started"],3),
                 "stage":source_kind,"feature_set":progress_state.get("config",""),
                 "gp_seed":progress_state.get("gp_seed",""),"generation":progress_state.get("generation",""),
                 "done":done_n,"pending_queue":len(pending),"physical_tasks_total":total_n,
                 "active_futures":sum(f.running() for f in pending),"live_workers":alive,
                 "cache_hits":progress_state.get("cache_hits",0),"rollouts_per_second":round(speed,4),
                 "longest_task_seconds":round(max([float(progress_state["max_task_seconds"])] +
                    [time.perf_counter()-submitted_at.get(pending[f]["key"],now) for f in pending]),3),
                 "eta_seconds":round(eta,1) if eta is not None else "NA",**sample,
                 "peak_process_tree_ram_mb":mem.get("peak_process_tree_ram_mb"),
                 "ram_measurement":mem.get("ram_measurement","unavailable")}
            progress_rows.append(row)
            write_csv(progress_path,progress_rows,list(row))
            print(f"{utc_now()} stage={source_kind} config={row['feature_set']} seed={row['gp_seed']} G={row['generation']} "
                  f"done={done_n}/{total_n} queue={len(pending)} workers={alive} active={row['active_futures']} "
                  f"cache={row['cache_hits']} speed={speed:.3f}/s longest={row['longest_task_seconds']:.1f}s "
                  f"CPU(machine/python)={row['machine_cpu_percent']}/{row['python_tree_cpu_percent']}% "
                  f"RAMpeak={row['peak_process_tree_ram_mb']}MB ETA={row['eta_seconds']}s",flush=True)
    if terminal_failures:
        key,error_type,error_text=terminal_failures[0]
        raise RuntimeError(f"{len(terminal_failures)} rollout(s) failed after all batch tasks were collected; "
                           f"first key {key}: no fitness assigned: {error_type}: {error_text}")
    # Return one immutable audited row per request, including duplicates in a population.
    rows=[]
    for entry in entries:
        result=result_cache.get(entry["key"]) or fetch_eval(db,entry["key"])
        if result is None: raise RuntimeError("Completed rollout result missing from compact cache")
        validate_rollout_result(result,entry["key"],partition,entry["hashes"])
        rows.append(result)
        db.execute("INSERT OR IGNORE INTO eval_links VALUES(?,?,?,?)",
                   (OUT.name,entry["key"],source_kind,utc_now()))
    db.commit()
    cache_hits=requested-len(fresh)
    return rows,len(fresh),cache_hits,retries_this_batch,finished_times,time.perf_counter()-started

def add_population_rows(db,run_id,generation,pairs,provenance,entries,feature_set,gp,limits):
    infos=[]
    for pos,(pair,prov,entry) in enumerate(zip(pairs,provenance,entries)):
        info,pair_hash=register_pair_and_position(db,run_id,generation,pos,pair,feature_set,gp,limits,
            prov.get("parents",[]),prov.get("operators",[]),entry["key"])
        infos.append((info,pair_hash))
    db.commit()
    return infos

def _population_metrics(records,generation,best_so_far):
    values=[float(r["J"]) for r in records]; winner=min(records,key=rank_key)
    if best_so_far is None or rank_key(winner)<rank_key(best_so_far): best_so_far=winner
    signatures={r["result"].get("decision_signature_sha256") for r in records
                if r["result"].get("decision_signature_sha256")}
    row={"feature_set":records[0]["feature_set"] if "feature_set" in records[0] else "",
         "gp_seed":records[0].get("gp_seed",""),"generation":generation,
         "best_J":str(min(r["J"] for r in records)),"best_so_far_J":str(best_so_far["J"]),
         "mean_J":statistics.mean(values),"median_J":statistics.median(values),
         "worst_J":max(values),"std_J":statistics.pstdev(values),
         "valid_individuals":len(records),"unique_pair_asts":len({r["hashes"] for r in records}),
         "unique_fitness":len({r["J"] for r in records}),
         "zero_delay_individuals":sum(decimal(r["result"]["total_delay_seconds"])==0 for r in records),
         "unique_behavior_signatures":len(signatures),
         "winner_hash_s":winner["hashes"][0],"winner_hash_r":winner["hashes"][1],
         "winner_nodes_s":winner["info"]["nodes"][0],"winner_nodes_r":winner["info"]["nodes"][1],
         "winner_depth_s":winner["info"]["depths"][0],"winner_depth_r":winner["info"]["depths"][1],
         "winner_km":winner["result"]["total_distance_km"],
         "winner_delay_seconds":winner["result"]["total_delay_seconds"],
         "winner_late_orders":winner["result"]["late_original_orders"],
         "winner_orders":winner["result"]["orders"],"winner_items":winner["result"]["items"]}
    return row,best_so_far

def _tree_and_feature_rows(feature_set,gp_seed,generation,pairs,records,gp,limits):
    complexity=[]; usage=[]; variability=defaultdict(lambda:{"count":0,"zero":0,"min":None,"max":None,
         "sets_ge2":0,"different":0,"range_sum":0.0,"candidate_rollouts":0})
    per_role={"S":[],"R":[]}
    for pair in pairs:
        for role,tree in zip(("S","R"),pair): per_role[role].append(tree_profile(tree,role,feature_set,gp,limits))
    for role in ("S","R"):
        profiles=per_role[role]; nodes=[p["nodes"] for p in profiles]; depths=[p["depth"] for p in profiles]
        all_features=Counter(); all_ops=Counter()
        for p in profiles: all_features.update(p["features"]); all_ops.update(p["operators"])
        complexity.append({"feature_set":feature_set,"gp_seed":gp_seed,"generation":generation,"scope":role,
            "individuals":len(profiles),"min_depth":min(depths),"mean_depth":statistics.mean(depths),
            "median_depth":statistics.median(depths),"max_depth":max(depths),"min_nodes":min(nodes),
            "mean_nodes":statistics.mean(nodes),"median_nodes":statistics.median(nodes),"max_nodes":max(nodes),
            "terminal_names_used":sum(n in all_features for n in core.schema_for(feature_set,role)),
            "depth_gt5_fraction":sum(d>5 for d in depths)/len(depths),
            "nodes_gt63_fraction":sum(n>63 for n in nodes)/len(nodes),
            "trees_at_depth_cap":sum(d==MAX_DEPTH for d in depths),"trees_at_node_cap":sum(n==MAX_NODES_TREE for n in nodes)})
        for name in core.schema_for(feature_set,role):
            usage.append({"feature_set":feature_set,"gp_seed":gp_seed,"generation":generation,"role":role,
                "kind":"terminal","name":name,"tree_occurrences":all_features[name],
                "trees_with_terminal":sum(name in p["features"] for p in profiles),
                "population_size":len(profiles)})
        for op in gp.PRIMITIVES:
            usage.append({"feature_set":feature_set,"gp_seed":gp_seed,"generation":generation,"role":role,
                "kind":"operator","name":op,"tree_occurrences":all_ops[op],
                "trees_with_terminal":"","population_size":len(profiles)})
    pair_nodes=[a["nodes"]+b["nodes"] for a,b in zip(per_role["S"],per_role["R"])]
    pair_depth=[max(a["depth"],b["depth"]) for a,b in zip(per_role["S"],per_role["R"])]
    identical=sum(a["hash"]==b["hash"] for a,b in zip(per_role["S"],per_role["R"]))
    complexity.append({"feature_set":feature_set,"gp_seed":gp_seed,"generation":generation,"scope":"pair",
        "individuals":len(pairs),"min_depth":min(pair_depth),"mean_depth":statistics.mean(pair_depth),
        "median_depth":statistics.median(pair_depth),"max_depth":max(pair_depth),"min_nodes":min(pair_nodes),
        "mean_nodes":statistics.mean(pair_nodes),"median_nodes":statistics.median(pair_nodes),"max_nodes":max(pair_nodes),
        "terminal_names_used":"","depth_gt5_fraction":sum(d>5 for d in pair_depth)/len(pair_depth),
        "nodes_gt63_fraction":sum(n>63 for n in pair_nodes)/len(pair_nodes),
        "trees_at_depth_cap":"","trees_at_node_cap":"","pairs_identical_ast":identical,
        "pairs_different_ast":len(pairs)-identical})
    for record in records:
        diag=record["result"].get("feature_diagnostics",{})
        for key,value in diag.get("terminal_values",{}).items():
            row=variability[key]; row["count"]+=int(value.get("count",0)); row["zero"]+=int(value.get("zero",0))
            if value.get("min") is not None: row["min"]=value["min"] if row["min"] is None else min(row["min"],value["min"])
            if value.get("max") is not None: row["max"]=value["max"] if row["max"] is None else max(row["max"],value["max"])
        for key,value in diag.get("candidate_sets",{}).items():
            row=variability[key]; row["sets_ge2"]+=int(value.get("sets_ge2",0)); row["different"]+=int(value.get("different",0))
            row["range_sum"]+=float(value.get("range_sum",0.0)); row["candidate_rollouts"]+=1
    variability_rows=[]
    for role in ("S","R"):
        for name in core.schema_for(feature_set,role):
            v=variability[f"{role}.{name}"]; sets=v["sets_ge2"]
            variability_rows.append({"feature_set":feature_set,"gp_seed":gp_seed,"generation":generation,
                "role":role,"terminal":name,"observed_values":v["count"],"zero_fraction":v["zero"]/v["count"] if v["count"] else "NA",
                "minimum":v["min"] if v["min"] is not None else "NA","maximum":v["max"] if v["max"] is not None else "NA",
                "choice_sets_ge2":sets,"sets_discriminated":v["different"],
                "discrimination_fraction":v["different"]/sets if sets else "NA",
                "mean_within_choice_range":v["range_sum"]/sets if sets else "NA"})
    return complexity,usage,variability_rows

def persist_generation(db,run_id,generation,row,operator_counts):
    db.execute("INSERT OR REPLACE INTO generation_stats VALUES(?,?,?)",(run_id,generation,db_blob(row)))
    for op in ("crossover","mutation"):
        db.execute("INSERT OR REPLACE INTO operator_stats VALUES(?,?,?,?)",
            (run_id,generation,op,db_blob(operator_counts.get(op,{}))))
    db.commit()

def collect_population_records(db,entries,pairs,feature_set,gp_seed,gp,limits,first_generation):
    records=[]
    for pair,entry in zip(pairs,entries):
        result=fetch_eval(db,entry["key"])
        if result is None: raise RuntimeError("Missing audited fitness from SQLite")
        rec=individual(pair,feature_set,gp,limits,result,first_generation)
        rec["feature_set"]=feature_set; rec["gp_seed"]=gp_seed
        records.append(rec)
    return records

def make_checkpoint(run_id,feature_set,gp_seed,next_generation,pairs,rng,best,config_hash):
    hashes=[list(pair_identity(pair,feature_set,_E04.gp,_E04.LIMITS)[0]["hashes"]) for pair in pairs]
    best_row=None if best is None else {"hashes":list(best["hashes"]),"J":str(best["J"]),
        "delay":str(best["delay"]),"nodes":best["info"]["total_nodes"],"generation":best["first_generation"]}
    return {"run_id":run_id,"feature_set":feature_set,"gp_seed":gp_seed,
        "next_generation":next_generation,"population_hashes_ordered":hashes,
        "rng_state":jsonable(rng.getstate()),"best_so_far":best_row,
        "config_hash":config_hash,"checkpoint_utc":utc_now()}

def restore_hof(db,checkpoint,feature_set,gp,limits):
    info=checkpoint.get("best_so_far")
    if not info: return None
    hashes=info["hashes"]
    pair=(load_active_tree(db,checkpoint["run_id"],"S",hashes[0],feature_set,gp,limits),
          load_active_tree(db,checkpoint["run_id"],"R",hashes[1],feature_set,gp,limits))
    key,_=build_eval_key(feature_set,checkpoint["gp_seed"],pair,_RUN_CONTEXTS,gp,limits,"train")
    result=fetch_eval(db,key)
    return individual(pair,feature_set,gp,limits,result,int(info.get("generation",0))) if result else None

def save_progress_and_accounting(out,progress_rows,accounting_rows,performance_rows,config_rows):
    if progress_rows:
        write_csv(out/"progress.csv",progress_rows,list(progress_rows[0]))
    if accounting_rows:
        write_csv(out/"accounting.csv",accounting_rows,list(accounting_rows[0]))
    if performance_rows:
        write_csv(out/"performance.csv",performance_rows,list(performance_rows[0]))

def find_file(folder,pattern):
    rows=list(Path(folder).glob(pattern))
    if len(rows)!=1: raise FileNotFoundError(f"Expected one {pattern} in {folder}, found {len(rows)}")
    return rows[0]

def initial_location_hash(e04,partition,data_root):
    folder=data_root/f"instance_{INSTANCE}"
    order_file=find_file(folder,f"{TOTAL_SOURCE_ORDERS}_*.csv"); fleet=find_file(folder,"vehicle_info*.csv")
    factory=data_root/"factory_info.csv"; routes=data_root/"route_info.csv"
    if not factory.is_file() or not routes.is_file(): raise FileNotFoundError("Factory/route matrix data is missing")
    with tempfile.TemporaryDirectory(prefix="gp2t_initial_location_check_") as td:
        op=Path(td)/"train75.csv"; op.write_bytes(partition["payload"])
        problem=e04.runner.read_dpdp_problem(str(factory),str(routes),str(fleet),str(op))
    locations={str(v):str(d["initial_location"]) for v,d in problem["vehicles"].items()}
    return locations,sha_bytes(canon(locations).encode("utf-8"))

def make_config_matrix():
    rows=[]
    for feature_set in FEATURE_SETS:
        for seed in GP_SEEDS:
            rows.append({"round":"A","feature_set":feature_set,"gp_seed":seed,"instance":INSTANCE,
                "partition":"Train75%","orders":TRAIN_ORDER_COUNT,"items":EXPECTED_TRAIN_ITEMS,"population":POPULATION,
                "generations":"G0-G9","population_positions":POPULATION*GENERATIONS,
                "S_terminal_count":len(core.schema_for(feature_set,"S")),
                "R_terminal_count":len(core.schema_for(feature_set,"R")),
                "S_schema":json.dumps(core.schema_for(feature_set,"S"),ensure_ascii=False),
                "R_schema":json.dumps(core.schema_for(feature_set,"R"),ensure_ascii=False),
                "scaling":core.scaling_name(feature_set),"mutation":MUTATION_RATE,"crossover":CROSSOVER_RATE,
                "max_depth_per_tree":MAX_DEPTH,"max_nodes_per_tree":MAX_NODES_TREE,
                "max_nodes_pair":MAX_NODES_PAIR,"tournament":TOURNAMENT,"elite":ELITISM})
    return rows

def _record_initial_population(db,run_id,feature_set,seed,pairs,init_rows,entries,gp,limits):
    by_role={"S":[],"R":[]}
    for row in init_rows: by_role[row["role"]].append(row)
    provenance=[]
    for pos,pair in enumerate(pairs):
        provenance.append({"parents":[],"operators":["ramped_full_or_grow_depth_2_to_6"],
                           "initial_method_S":by_role["S"][pos]["method"],
                           "initial_target_depth_S":by_role["S"][pos]["target_depth"],
                           "initial_method_R":by_role["R"][pos]["method"],
                           "initial_target_depth_R":by_role["R"][pos]["target_depth"],"fallback":0})
    add_population_rows(db,run_id,0,pairs,provenance,entries,feature_set,gp,limits)

def _read_provenance(db,run_id,generation):
    rows=db.execute("SELECT position,parent_hashes,operator_json FROM positions WHERE run_id=? AND generation=? ORDER BY position",
                     (run_id,generation)).fetchall()
    if len(rows)!=POPULATION: raise RuntimeError(f"Population ledger has {len(rows)} positions at {run_id}/G{generation}")
    return [{"parents":json.loads(p),"operators":json.loads(o)} for _,p,o in rows]

def _read_first_generations(db,run_id,pairs,feature_set,gp,limits):
    out=[]
    for pair in pairs:
        _,ph=pair_identity(pair,feature_set,gp,limits)
        row=db.execute("SELECT first_generation FROM pairs WHERE run_id=? AND pair_hash=?",(run_id,ph)).fetchone()
        out.append(int(row[0]) if row else 0)
    return out

def ensure_current_positions(db,run_id,generation,pairs,entries,feature_set,gp,limits):
    # Preserve existing lineage when resuming a partially evaluated generation.
    existing={int(p):(json.loads(par),json.loads(ops)) for p,par,ops in db.execute(
        "SELECT position,parent_hashes,operator_json FROM positions WHERE run_id=? AND generation=?",(run_id,generation))}
    prov=[]
    for pos in range(len(pairs)):
        if pos in existing:
            parents,ops=existing[pos]; prov.append({"parents":parents,"operators":ops,"fallback":0})
        else: prov.append({"parents":[],"operators":["resume_recovery"],"fallback":0})
    add_population_rows(db,run_id,generation,pairs,prov,entries,feature_set,gp,limits)
    return prov

def run_one_configuration(feature_set,gp_seed,db,pool,contexts,partition,progress_state,
                          progress_sampler,ram_monitor,workers,run_wall_start,progress_rows,
                          progress_path,accounting_rows,performance_rows,initial_cache,init_rows,
                          config_hash,runner_started):
    run_id=f"{feature_set}_seed{gp_seed}"
    gp=_E04.gp; limits=_E04.LIMITS; state=_ADAPTER_STATE
    row=db.execute("SELECT status,next_generation FROM runs WHERE run_id=?",(run_id,)).fetchone()
    if row is None:
        db.execute("INSERT INTO runs VALUES(?,?,?,?,?,?,?)",(run_id,feature_set,gp_seed,"RUNNING",0,utc_now(),None)); db.commit()
    cp=checkpoint_for(db,run_id)
    if cp is None:
        pairs,rng,local_init=make_initial_population(feature_set,gp_seed,gp,limits,state)
        init_rows.extend(local_init)
        entries=[task_for_eval(feature_set,gp_seed,p,contexts,gp,limits,"train") for p in pairs]
        _record_initial_population(db,run_id,feature_set,gp_seed,pairs,local_init,entries,gp,limits)
        cp=make_checkpoint(run_id,feature_set,gp_seed,0,pairs,rng,None,config_hash)
        save_run_checkpoint(db,cp)
    else:
        if cp.get("config_hash")!=config_hash or cp.get("feature_set")!=feature_set or int(cp.get("gp_seed"))!=gp_seed:
            raise RuntimeError(f"Checkpoint configuration mismatch for {run_id}")
        pairs=load_population(db,run_id,cp["population_hashes_ordered"],feature_set,gp,limits)
        rng=random.Random(); rng.setstate(tuple_state(cp["rng_state"]))
    best=restore_hof(db,cp,feature_set,gp,limits)
    next_gen=int(cp["next_generation"])
    while next_gen<GENERATIONS:
        generation=next_gen
        entries=[task_for_eval(feature_set,gp_seed,p,contexts,gp,limits,"train") for p in pairs]
        ensure_current_positions(db,run_id,generation,pairs,entries,feature_set,gp,limits)
        progress_state.update({"run_id":run_id,"config":feature_set,"gp_seed":gp_seed,"generation":generation})
        gen_start=time.perf_counter()
        results,new,cache_hits,retries,task_times,eval_wall=run_eval_batch(pool,db,entries,partition,"train",
            progress_state,progress_sampler,ram_monitor,workers,run_wall_start,progress_rows,progress_path)
        first_gens=_read_first_generations(db,run_id,pairs,feature_set,gp,limits)
        records=[]
        for pair,result,first in zip(pairs,results,first_gens):
            rec=individual(pair,feature_set,gp,limits,result,first); rec["feature_set"]=feature_set;rec["gp_seed"]=gp_seed
            records.append(rec)
        gen_winner=min(records,key=rank_key)
        if best is None or rank_key(gen_winner)<rank_key(best): best=gen_winner
        summary,best= _population_metrics(records,generation,best)
        summary["feature_set"]=feature_set;summary["gp_seed"]=gp_seed
        summary["wall_seconds"]=round(time.perf_counter()-gen_start,4)
        summary["evaluation_wall_seconds"]=round(eval_wall,4)
        summary["new_rollouts"]=new;summary["cache_hits"]=cache_hits
        summary["rollout_retries"]=sum(retries.values())
        summary["rollouts_per_second"]=round(new/max(eval_wall,1e-9),5)
        summary["feature_extraction_seconds"]=sum(float(r["result"].get("feature_diagnostics",{}).get("feature_extraction_seconds",0)) for r in records)
        summary["sequencing_candidate_evaluations"]=sum(int(r["result"].get("feature_diagnostics",{}).get("sequencing_evaluations",0)) for r in records)
        summary["routing_finalist_evaluations"]=sum(int(r["result"].get("feature_diagnostics",{}).get("routing_evaluations",0)) for r in records)
        summary["distinct_pair_hashes_in_generation"]=len({r["pair_hash"] for r in records})
        summary["same_S_R_AST_pairs"]=sum(r["hashes"][0]==r["hashes"][1] for r in records)
        persist_generation(db,run_id,generation,summary,{"crossover":{},"mutation":{}})
        db.execute("UPDATE runs SET next_generation=? WHERE run_id=?",(generation+1,run_id));db.commit()
        accounting_rows.append({"run_id":run_id,"stage":"Train","generation":generation,"requests":len(entries),
            "fresh_rollouts":new,"cache_hits":cache_hits,"physical_attempts":new+sum(retries.values()),
            "retry_count":sum(retries.values()),"wall_seconds":round(eval_wall,4),
            "audit_pass":len(results),"failed_results":0})
        performance_rows.append({"run_id":run_id,"stage":"Train","generation":generation,"workers_requested":workers,
            "new_rollouts":new,"cache_hits":cache_hits,"rollouts_per_second":summary["rollouts_per_second"],
            "wall_seconds":round(eval_wall,4),"feature_extraction_seconds":summary["feature_extraction_seconds"],
            "sequencing_candidate_evaluations":summary["sequencing_candidate_evaluations"],
            "routing_finalist_evaluations":summary["routing_finalist_evaluations"],
            "peak_process_tree_ram_mb":ram_monitor.stats().get("peak_process_tree_ram_mb"),
            "ram_measurement":ram_monitor.stats().get("ram_measurement")})
        if generation==GENERATIONS-1:
            cp=make_checkpoint(run_id,feature_set,gp_seed,GENERATIONS,pairs,rng,best,config_hash)
            save_run_checkpoint(db,cp)
            db.execute("UPDATE runs SET status='COMPLETE',next_generation=?,completed_utc=? WHERE run_id=?",
                       (GENERATIONS,utc_now(),run_id));db.commit()
            current_bytes=directory_bytes(OUT)
            if current_bytes>MAX_LOCAL_BYTES:
                event(db,run_id,"storage_budget_checkpoint_stop",{"bytes":current_bytes,"budget":MAX_LOCAL_BYTES,
                      "generation_checkpointed":GENERATIONS,"resume_safe":True})
                print(f"PAUSED at safe checkpoint: run folder {current_bytes} bytes exceeds {MAX_LOCAL_BYTES}.",flush=True)
                raise RuntimeError("Output storage budget exceeded at a safe generation checkpoint")
            break
        operator=blank_operator_stats()
        # Records are kept in the exact rank order used by tournament/elitism.
        next_pairs,prov=breed_pairs(rng,records,feature_set,gp,limits,state,operator)
        next_entries=[task_for_eval(feature_set,gp_seed,p,contexts,gp,limits,"train") for p in next_pairs]
        add_population_rows(db,run_id,generation+1,next_pairs,prov,next_entries,feature_set,gp,limits)
        for op in ("crossover","mutation"):
            db.execute("INSERT OR REPLACE INTO operator_stats VALUES(?,?,?,?)",
                       (run_id,generation+1,op,db_blob(operator[op])))
        db.commit()
        cp=make_checkpoint(run_id,feature_set,gp_seed,generation+1,next_pairs,rng,best,config_hash)
        save_run_checkpoint(db,cp)
        db.execute("UPDATE runs SET next_generation=? WHERE run_id=?",(generation+1,run_id));db.commit()
        pairs=next_pairs;next_gen=generation+1
        save_progress_and_accounting(OUT,progress_rows,accounting_rows,performance_rows,[])
        current_bytes=directory_bytes(OUT)
        if current_bytes>MAX_LOCAL_BYTES:
            event(db,run_id,"storage_budget_checkpoint_stop",{"bytes":current_bytes,"budget":MAX_LOCAL_BYTES,
                  "generation_checkpointed":generation+1,"resume_safe":True})
            print(f"PAUSED at safe checkpoint: run folder {current_bytes} bytes exceeds {MAX_LOCAL_BYTES}; review compact retention before resume.",flush=True)
            raise RuntimeError("Output storage budget exceeded at a safe generation checkpoint")
        print(f"{utc_now()} trained {run_id} G{generation}: best={summary['best_J']} best_so_far={summary['best_so_far_J']} "
              f"new={new} cache={cache_hits}; next G{next_gen} checkpointed",flush=True)
    return {"run_id":run_id,"feature_set":feature_set,"gp_seed":gp_seed,"best":best}

def derive_generation_artifacts(db,gp,limits):
    stats=[]; complexity=[]; usage=[]; variability=[]; operator_rows=[]; best_rows=[]
    run_rows=db.execute("SELECT run_id,feature_set,gp_seed FROM runs ORDER BY feature_set,gp_seed").fetchall()
    for run_id,feature_set,gp_seed in run_rows:
        gens=[int(x[0]) for x in db.execute("SELECT generation FROM generation_stats WHERE run_id=? ORDER BY generation",(run_id,))]
        history_best=None
        for generation in gens:
            position_rows=db.execute("SELECT pair_hash,eval_key FROM positions WHERE run_id=? AND generation=? ORDER BY position",
                                      (run_id,generation)).fetchall()
            if len(position_rows)!=POPULATION: raise RuntimeError(f"Missing population positions: {run_id}/G{generation}")
            pairs=[]; records=[]
            for pair_hash,eval_key in position_rows:
                prow=db.execute("SELECT hash_s,hash_r,first_generation FROM pairs WHERE run_id=? AND pair_hash=?",
                                (run_id,pair_hash)).fetchone()
                s=load_active_tree(db,run_id,"S",prow[0],feature_set,gp,limits)
                r=load_active_tree(db,run_id,"R",prow[1],feature_set,gp,limits); pair=(s,r); pairs.append(pair)
                result=fetch_eval(db,eval_key)
                if result is None: raise RuntimeError(f"Missing compact evaluation {eval_key}")
                rec=individual(pair,feature_set,gp,limits,result,int(prow[2]));rec["feature_set"]=feature_set;rec["gp_seed"]=gp_seed
                records.append(rec)
            row,best= _population_metrics(records,generation,history_best)
            history_best=best
            persisted=db.execute("SELECT row_z FROM generation_stats WHERE run_id=? AND generation=?",(run_id,generation)).fetchone()
            if persisted:
                saved=blob_json(persisted[0]); row.update(saved)
            stats.append(row)
            c,u,v=_tree_and_feature_rows(feature_set,gp_seed,generation,pairs,records,gp,limits)
            complexity.extend(c);usage.extend(u);variability.extend(v)
        for generation,operation,row_z in db.execute("SELECT offspring_generation,operation,row_z FROM operator_stats WHERE run_id=? ORDER BY offspring_generation,operation",(run_id,)):
            data=blob_json(row_z)
            operator_rows.append({"run_id":run_id,"feature_set":feature_set,"gp_seed":gp_seed,
                "offspring_generation":generation,"operation":operation,**data,
                "offspring_changed":data.get("offspring_changed",""),
                "fallback_offspring":data.get("fallback_offspring","")})
        if history_best is not None: best_rows.append((run_id,feature_set,gp_seed,history_best))
    return stats,complexity,usage,variability,operator_rows,best_rows

def champion_from_ledger(db,run_id,feature_set,gp_seed,gp,limits,contexts):
    candidates={}
    for pair_hash,hs,hr,firstgen,eval_key in db.execute(
        "SELECT p.pair_hash,p.hash_s,p.hash_r,p.first_generation,x.eval_key "
        "FROM pairs p JOIN positions x ON x.run_id=p.run_id AND x.pair_hash=p.pair_hash "
        "WHERE p.run_id=? GROUP BY p.pair_hash ORDER BY p.first_generation",(run_id,)):
        pair=(load_active_tree(db,run_id,"S",hs,feature_set,gp,limits),load_active_tree(db,run_id,"R",hr,feature_set,gp,limits))
        result=fetch_eval(db,eval_key)
        if result is None: raise RuntimeError(f"Champion AST has no fitness: {pair_hash}")
        rec=individual(pair,feature_set,gp,limits,result,int(firstgen));rec["feature_set"]=feature_set;rec["gp_seed"]=gp_seed
        candidates[pair_hash]=rec
    if not candidates: raise RuntimeError(f"No historical candidate pairs for {run_id}")
    return min(candidates.values(),key=rank_key),len(candidates)

def lock_feature_sets(best_rows):
    by_feature=defaultdict(list)
    for run_id,feature_set,gp_seed,record in best_rows: by_feature[feature_set].append(record)
    ranked=[]
    for feature_set in FEATURE_SETS[1:]:
        rows=by_feature.get(feature_set,[])
        if len(rows)!=len(GP_SEEDS): raise RuntimeError(f"Feature set {feature_set} lacks both seed champions")
        js=sorted(decimal(x["J"]) for x in rows)
        median=(js[0]+js[1])/Decimal(2)
        maxj=max(js); mean_nodes=statistics.mean(x["info"]["total_nodes"] for x in rows)
        ranked.append({"feature_set":feature_set,"seed_champion_J":{str(x["gp_seed"]):str(x["J"]) for x in rows},
            "median_two_seed_J":str(median),"max_two_seed_J":str(maxj),"mean_total_nodes":mean_nodes})
    ranked.sort(key=lambda x:(Decimal(x["median_two_seed_J"]),Decimal(x["max_two_seed_J"]),
                              x["mean_total_nodes"],x["feature_set"]))
    primary=ranked[0]["feature_set"]
    if primary in ("F6","F7"):
        secondary=next(x["feature_set"] for x in ranked if x["feature_set"]!=primary)
    else:
        secondary=min((x for x in ranked if x["feature_set"] in ("F6","F7")),
                      key=lambda x:(Decimal(x["median_two_seed_J"]),Decimal(x["max_two_seed_J"]),
                                    x["mean_total_nodes"],x["feature_set"]))["feature_set"]
    return {"selection":"Train75 only; no Validation/Test data","rule":"choose best F1-F7 by (median two-seed champion J, max two-seed champion J, mean total nodes, feature-set code); if best is not F6/F7 retain best of F6/F7, otherwise retain best remaining F1-F7",
        "ranked_F1_F7":ranked,"feature_sets_locked_for_round_B":[primary,secondary],
        "locked_utc":utc_now(),"test_accessed":False}

def rebuild_accounting(db,stats,progress_rows,workers,ram_monitor):
    progress=defaultdict(list)
    for p in progress_rows:
        key=(str(p.get("feature_set","")),str(p.get("gp_seed","")),str(p.get("generation","")))
        progress[key].append(p)
    accounting=[];performance=[]
    pf_calls=db.execute("SELECT COUNT(*),SUM(status='FAIL'),SUM(status='PASS') FROM rollout_calls WHERE stage='Preflight'").fetchone()
    pf_pass=int(pf_calls[2] or 0);pf_fail=int(pf_calls[1] or 0);pf_attempts=int(pf_calls[0] or 0)
    prior_preflight_wall=[float(x.get("wall_seconds",0)) for x in _load_csv(OUT/"accounting.csv")
                          if x.get("stage")=="Preflight"]
    accounting.append({"run_id":"preflight","feature_set":"F0-F5","gp_seed":51,"stage":"Preflight","generation":0,
        "requests":6,"new_rollouts":pf_pass,"cache_hits":6-pf_pass,"physical_attempts":pf_attempts,
        "failed_attempts":pf_fail,"retry_count":max(0,pf_attempts-6),"wall_seconds":max(prior_preflight_wall,default=0.0),
        "audit_pass":6,"failed_results":0,
        "superseded_r02_r03_dispatch_upper_bound_not_reused":PRIOR_FAILED_PREFLIGHT_DISPATCH_UPPER_BOUND})
    for s in stats:
        run_id=f"{s['feature_set']}_seed{s['gp_seed']}";gen=int(s["generation"])
        calls=db.execute("SELECT COUNT(*),SUM(status='PASS'),SUM(status='FAIL') FROM rollout_calls WHERE run_id=? AND stage='train' AND generation=?",
                         (run_id,gen)).fetchone()
        attempts=int(calls[0] or 0);passed=int(calls[1] or 0);failed=int(calls[2] or 0)
        wall=float(s.get("evaluation_wall_seconds",s.get("wall_seconds",0)))
        accounting.append({"run_id":run_id,"feature_set":s["feature_set"],"gp_seed":s["gp_seed"],"stage":"Train",
            "generation":gen,"requests":POPULATION,"new_rollouts":passed,"cache_hits":POPULATION-passed,
            "physical_attempts":attempts,"failed_attempts":failed,"retry_count":max(0,attempts-passed),
            "wall_seconds":wall,"audit_pass":POPULATION,"failed_results":0})
        key=(str(s["feature_set"]),str(s["gp_seed"]),str(gen));samples=progress.get(key,[])
        cpu_machine=[float(x["machine_cpu_percent"]) for x in samples if x.get("machine_cpu_percent") not in (None,"NA")]
        cpu_python=[float(x["python_tree_cpu_percent"]) for x in samples if x.get("python_tree_cpu_percent") not in (None,"NA")]
        performance.append({"run_id":run_id,"feature_set":s["feature_set"],"gp_seed":s["gp_seed"],"stage":"Train",
            "generation":gen,"workers_requested":workers,"new_rollouts":passed,"cache_hits":POPULATION-passed,
            "rollouts_per_second":round(passed/max(wall,1e-9),5),"wall_seconds":wall,
            "feature_extraction_seconds":s.get("feature_extraction_seconds",0),
            "sequencing_candidate_evaluations":s.get("sequencing_candidate_evaluations",0),
            "routing_finalist_evaluations":s.get("routing_finalist_evaluations",0),
            "machine_cpu_percent_mean":statistics.mean(cpu_machine) if cpu_machine else "NA",
            "python_tree_cpu_percent_mean":statistics.mean(cpu_python) if cpu_python else "NA",
            "cpu_measurement_note":"Win32 process/system CPU, normalized by logical processors; NA when no sample landed in this generation",
            "peak_process_tree_ram_mb":ram_monitor.stats().get("peak_process_tree_ram_mb"),
            "ram_measurement":ram_monitor.stats().get("ram_measurement")})
    return accounting,performance

def format_tree_record(tree,role,feature_set,gp,limits):
    prof=tree_profile(tree,role,feature_set,gp,limits)
    return {"role":role,"ast":tree_data_scoped(tree,role,feature_set,gp),
        "canonical_ast":prof["canonical"],"expression":tree.text(),"sha256":prof["hash"],
        "node_count":prof["nodes"],"depth":prof["depth"],"terminals":prof["features"],
        "operators":prof["operators"],"terminal_schema":core.schema_for(feature_set,role),
        "feature_units":core.effective_units(feature_set,role)}

def j_string(result):
    return str(decimal(result["total_distance_km"])/Decimal(FLEET_COUNT)+
               decimal(result["total_delay_seconds"])*Decimal(10000)/Decimal(3600))

def rebuild_outputs(out,db,context,contexts,partition,source_hashes,overlay_hash,
                    runner_sha,core_sha,support_sha,protocol_sha,config_hash,
                    progress_rows,accounting_rows,performance_rows,init_rows,
                    preflight_rows,checks,started_utc,run_wall_start,ram_monitor,
                    data_root,source_root):
    gp=_E04.gp;limits=_E04.LIMITS
    all_run_rows=db.execute("SELECT run_id,feature_set,gp_seed,status,next_generation FROM runs ORDER BY feature_set,gp_seed").fetchall()
    if len(all_run_rows)!=16 or any(r[3]!="COMPLETE" or int(r[4])!=GENERATIONS for r in all_run_rows):
        raise RuntimeError("Not all 16 Round A GP configurations completed G0-G9")
    stats,complexity,usage,variability,operators,best_rows=derive_generation_artifacts(db,gp,limits)
    accounting_rows,performance_rows=rebuild_accounting(db,stats,progress_rows,MAX_WORKERS_ACTUAL,ram_monitor)
    champions=[]; winner_asts=[]; unique_pair_counts={}
    for run_id,feature_set,gp_seed,_,_ in all_run_rows:
        champion,unique_count=champion_from_ledger(db,run_id,feature_set,gp_seed,gp,limits,contexts)
        unique_pair_counts[run_id]=unique_count
        row={"run_id":run_id,"feature_set":feature_set,"gp_seed":gp_seed,
             "first_generation":champion["first_generation"],"train_J":str(champion["J"]),
             "total_delay_seconds":champion["result"]["total_delay_seconds"],
             "late_original_orders":champion["result"]["late_original_orders"],
             "distance_km":champion["result"]["total_distance_km"],
             "orders":champion["result"]["orders"],"items":champion["result"]["items"],
             "total_nodes":champion["info"]["total_nodes"],"nodes_s":champion["info"]["nodes"][0],
             "nodes_r":champion["info"]["nodes"][1],"depth_s":champion["info"]["depths"][0],
             "depth_r":champion["info"]["depths"][1],"hash_s":champion["hashes"][0],
             "hash_r":champion["hashes"][1],"pair_hash":champion["pair_hash"],
             "unique_pair_asts_in_history":unique_count,"audit":champion["result"]["audit_status"]}
        champions.append(row)
        winner_asts.append({**row,"sequencing":format_tree_record(champion["genes"][0],"S",feature_set,gp,limits),
                            "routing":format_tree_record(champion["genes"][1],"R",feature_set,gp,limits)})
    champion_by={(r["feature_set"],int(r["gp_seed"])):r for r in champions}
    # Independently select the best feature set for the pre-registered Round B rule.
    selection_rows=[]
    for row in champions:
        selection_rows.append((row["run_id"],row["feature_set"],row["gp_seed"],
            {"gp_seed":row["gp_seed"],"J":Decimal(row["train_J"]),"info":{"total_nodes":row["total_nodes"]}}))
    selection=lock_feature_sets(selection_rows)
    selection["runner_sha256_at_lock"]=runner_sha;selection["feature_core_sha256_at_lock"]=core_sha
    lock_path=out/"selection_lock.json"; lock_raw=json.dumps(selection,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    if lock_path.exists() and lock_path.read_bytes()!=lock_raw.encode("utf-8"):
        old=read_json(lock_path)
        if old.get("feature_sets_locked_for_round_B")!=selection["feature_sets_locked_for_round_B"] or old.get("ranked_F1_F7")!=selection["ranked_F1_F7"]:
            raise RuntimeError("Existing immutable Round B selection lock conflicts with Train75 ledger")
        selection=old
    else: atomic_text(lock_path,lock_raw)
    # Independently verify every linked rollout from compact ledger numbers.
    checks_by_run={}; j_errors=[]; init_hashes=set(); audit_fail=[]
    position_total=0
    for run_id,fset,seed,status,next_gen in all_run_rows:
        rows=db.execute("SELECT x.eval_key FROM positions x WHERE x.run_id=?",(run_id,)).fetchall()
        if len(rows)!=POPULATION*GENERATIONS: raise RuntimeError(f"Position count mismatch: {run_id}/{len(rows)}")
        position_total+=len(rows); counts=Counter()
        for (key,) in rows:
            result=fetch_eval(db,key)
            if result is None: raise RuntimeError(f"Missing result {run_id}/{key}")
            if result.get("audit_status")!="PASS" or int(result.get("orders",-1))!=75 or int(result.get("items",-1))!=141: audit_fail.append((run_id,key))
            if result.get("orders_sha256")!=partition["partition_orders_sha256"]: raise RuntimeError("Train partition hash mismatch in ledger")
            score=decimal(result["total_distance_km"])/Decimal(FLEET_COUNT)+decimal(result["total_delay_seconds"])*Decimal(10000)/Decimal(3600)
            err=abs(score-decimal(result["J_recalculated"]));j_errors.append(err)
            if err>Decimal("0.0000000001"): raise RuntimeError("Independent ledger J recalculation mismatch")
            init_hashes.add(result["initial_locations_sha256"])
            counts[key]+=1
        checks_by_run[run_id]={"positions":len(rows),"generations":len(db.execute("SELECT generation FROM generation_stats WHERE run_id=?",(run_id,)).fetchall()),
                               "unique_eval_keys":len(counts),"duplicate_position_references":len(rows)-len(counts)}
    if position_total!=MAX_TRAIN_POSITIONS or audit_fail: raise RuntimeError(f"Final audit failed: positions={position_total}, failed={len(audit_fail)}")
    if len(init_hashes)!=1: raise RuntimeError(f"Initial location hash varied within Round A: {len(init_hashes)}")
    integrity=db.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity!="ok": raise RuntimeError(f"SQLite integrity_check failed: {integrity}")
    failed_calls=db.execute("SELECT COUNT(*) FROM rollout_calls WHERE status='FAIL'").fetchone()[0]
    physical_calls=db.execute("SELECT COUNT(*) FROM rollout_calls").fetchone()[0]
    physical_pass=db.execute("SELECT COUNT(*) FROM rollout_calls WHERE status='PASS'").fetchone()[0]
    unique_evaluations=db.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0]
    cache_train=sum(int(x.get("cache_hits",0)) for x in accounting_rows if x.get("stage")=="Train")
    cache_pre=sum(int(x.get("cache_hits",0)) for x in accounting_rows if x.get("stage")=="Preflight")
    audit={"status":"PASS","technical_audit":"PASS","research_screening":"Train-only Round A complete; no Test claim",
        "sqlite_integrity":integrity,"configuration_count":len(all_run_rows),"expected_configuration_count":16,
        "population_positions":position_total,"expected_positions":MAX_TRAIN_POSITIONS,
        "per_configuration_position_counts":checks_by_run,"all_rollout_references_audit_pass":True,
        "all_rollouts_complete_orders_items":{"orders":75,"items":141},"max_independent_j_error":str(max(j_errors,default=Decimal(0))),
        "initial_locations_unique_hash_count":len(init_hashes),"initial_locations_hash":next(iter(init_hashes)),
        "physical_rollout_attempts":physical_calls,"physical_successful_rollouts":physical_pass,
        "physical_failed_attempts":failed_calls,"unique_audited_evaluations":unique_evaluations,
        "reported_train_position_cache_hits":cache_train,"preflight_cache_hits":cache_pre,
        "historical_rollout_cache_hits":0,"retry_count":db.execute("SELECT COUNT(*) FROM failures").fetchone()[0],
        "superseded_r02_r03_preflight_dispatch_upper_bound_not_reused":PRIOR_FAILED_PREFLIGHT_DISPATCH_UPPER_BOUND,
        "campaign_physical_attempts_including_superseded_dispatch_upper_bound":physical_calls+PRIOR_FAILED_PREFLIGHT_DISPATCH_UPPER_BOUND,
        "Test25_accessed":False,"full_day100_accessed":False,"other_instances_accessed":False}
    write_json(out/"audit_summary.json",audit)
    # Public/compact analytical tables are all regenerated from SQLite, not in-memory choices.
    stats.sort(key=lambda x:(x["feature_set"],int(x["gp_seed"]),int(x["generation"])))
    complexity.sort(key=lambda x:(x["feature_set"],int(x["gp_seed"]),int(x["generation"]),x["scope"]))
    usage.sort(key=lambda x:(x["feature_set"],int(x["gp_seed"]),int(x["generation"]),x["role"],x["kind"],x["name"]))
    variability.sort(key=lambda x:(x["feature_set"],int(x["gp_seed"]),int(x["generation"]),x["role"],x["terminal"]))
    write_csv(out/"generation_stats.csv",stats,list(stats[0]))
    write_csv(out/"tree_complexity.csv",complexity,["feature_set","gp_seed","generation","scope","individuals",
        "min_depth","mean_depth","median_depth","max_depth","min_nodes","mean_nodes","median_nodes","max_nodes",
        "terminal_names_used","depth_gt5_fraction","nodes_gt63_fraction","trees_at_depth_cap","trees_at_node_cap",
        "pairs_identical_ast","pairs_different_ast"])
    write_csv(out/"feature_usage.csv",usage,["feature_set","gp_seed","generation","role","kind","name",
        "tree_occurrences","trees_with_terminal","population_size"])
    write_csv(out/"candidate_feature_stats.csv",variability,["feature_set","gp_seed","generation","role","terminal",
        "observed_values","zero_fraction","minimum","maximum","choice_sets_ge2","sets_discriminated",
        "discrimination_fraction","mean_within_choice_range"])
    write_csv(out/"genetic_operator_stats.csv",operators,["run_id","feature_set","gp_seed","offspring_generation","operation",
        "requested","success","unchanged","attempts","rejected_depth","rejected_nodes","fallback","same_depth",
        "increased_depth","decreased_depth","role_sequence","role_routing","offspring_changed","fallback_offspring",
        "offspring_total","crossover_ast_changes","mutation_ast_changes"])
    write_csv(out/"config_matrix.csv",make_config_matrix(),list(make_config_matrix()[0]))
    write_csv(out/"initialization.csv",init_rows,["feature_set","gp_seed","role","position","target_depth","method","actual_depth","nodes","hash"])
    write_csv(out/"preflight.csv",preflight_rows,["feature_set","gp_seed","g0_position","tree_hash_s","tree_hash_r","pair_hash",
        "J","km","delay_seconds","late_orders","orders","items","audit","initial_locations_sha256",
        "feature_extraction_seconds","sequencing_evaluations","routing_evaluations","status"])
    write_csv(out/"champions.csv",champions,["run_id","feature_set","gp_seed","first_generation","train_J","total_delay_seconds",
        "late_original_orders","distance_km","orders","items","total_nodes","nodes_s","nodes_r","depth_s","depth_r",
        "hash_s","hash_r","pair_hash","unique_pair_asts_in_history","audit"])
    write_json(out/"winner_asts.json",{"selection_basis":"Train75 only","feature_sets":{
        f:{str(seed):next(x for x in winner_asts if x["feature_set"]==f and int(x["gp_seed"])==seed)
           for seed in GP_SEEDS} for f in FEATURE_SETS}})
    write_json(out/"selection_lock.json",selection)
    # Accounting has per-batch rows plus a single campaign total.
    training_cache_hits=sum(int(x.get("cache_hits",0)) for x in accounting_rows if x.get("stage")=="Train")
    total_row={"run_id":"ALL","stage":"TOTAL","generation":"","requests":MAX_TRAIN_POSITIONS,
        "fresh_rollouts":physical_pass,"cache_hits":training_cache_hits,"physical_attempts":physical_calls,
        "retry_count":failed_calls,"wall_seconds":round(time.perf_counter()-run_wall_start,3),
        "audit_pass":MAX_TRAIN_POSITIONS,"failed_results":failed_calls}
    accounting_rows.append(total_row)
    write_csv(out/"accounting.csv",accounting_rows,list(accounting_rows[0]))
    # Add sampled machine/process CPU summaries to each stage row.
    for row in performance_rows:
        samples=[x for x in progress_rows if x.get("feature_set")==row.get("feature_set") and
                 str(x.get("gp_seed"))==str(row.get("gp_seed")) and str(x.get("generation"))==str(row.get("generation"))]
        for key in ("machine_cpu_percent","python_tree_cpu_percent"):
            vals=[float(x[key]) for x in samples if x.get(key)!="NA"]
            row[key+"_mean"]=statistics.mean(vals) if vals else "NA"
        row["cpu_sampling_note"]="Win32 GetSystemTimes/GetProcessTimes; NA if this batch completed before a 12-second sample"
    # The previous performance CSV is overwritten with stable final schema.
    if performance_rows:
        write_csv(out/"performance.csv",performance_rows,list(performance_rows[0]))
    if progress_rows: write_csv(out/"progress.csv",progress_rows,list(progress_rows[0]))
    write_json(out/"preflight_checks.json",checks)
    runtimes={"started_utc":started_utc,"completed_utc":utc_now(),"wall_seconds":round(time.perf_counter()-run_wall_start,3),
        "runner_active_seconds":round(time.perf_counter()-runner_started,3),"peak_ram":ram_monitor.stats(),
        "workers_requested":MAX_WORKERS_ACTUAL,"logical_processors":os.cpu_count(),
        "cpu_sampling":"Win32 GetSystemTimes/GetProcessTimes; process tree CPU normalized by logical processors",
        "stage_wall_seconds":{"preflight":sum(float(x["wall_seconds"]) for x in accounting_rows if x.get("stage")=="Preflight"),
            "training_batches":sum(float(x["wall_seconds"]) for x in accounting_rows if x.get("stage")=="Train")}}
    write_json(out/"performance_summary.json",runtimes)
    report=build_report(champions,stats,selection,audit,runtimes,contexts,variability,operators)
    atomic_text(out/"analysis_report.md",report)
    manifest={"status":"PASS","experiment":"GP2T_FEATURE_MUT_DEPTH_I9_T75_Round_A",
        "run_id":out.name,"created_utc":started_utc,"completed_utc":utc_now(),
        "source_commit":SOURCE_COMMIT,"source_hashes":source_hashes,"overlay_sha256":overlay_hash,
        "runner_sha256_at_execution":runner_sha,"feature_core_sha256_at_execution":core_sha,
        "e04_support_sha256_at_execution":support_sha,"protocol_sha256":protocol_sha,"config_hash":config_hash,
        "python":sys.version.split()[0],"workers":MAX_WORKERS_ACTUAL,"logical_processors":os.cpu_count(),
        "data_hashes":context["data_hashes"],"train75_hash":partition["partition_orders_sha256"],
        "train_orders":75,"train_items":141,"configuration_count":16,"population_positions":position_total,
        "unique_pair_ast_count_by_run":unique_pair_counts,"physical_rollout_attempts":physical_calls,
        "cache_hit_training_positions":training_cache_hits,"historical_cache_used":False,
        "selection_for_round_B":selection["feature_sets_locked_for_round_B"],
        "test25_accessed":False,"test_or_full_day_rollout":False}
    # Stable final manifest with hashes for the derived files, excluding itself/checksum.
    publicish=["protocol.json","config_matrix.csv","historical_compatibility.csv","preflight.csv","preflight_checks.json",
        "generation_stats.csv","tree_complexity.csv","feature_usage.csv","candidate_feature_stats.csv",
        "genetic_operator_stats.csv","initialization.csv","champions.csv","winner_asts.json","selection_lock.json",
        "accounting.csv","performance.csv","performance_summary.json","audit_summary.json","analysis_report.md"]
    manifest["artifact_sha256"]={name:sha_file(out/name) for name in publicish if (out/name).is_file()}
    write_json(out/"manifest.json",manifest)
    atomic_text(out/"complete.json",json.dumps({"status":"PASS","completed_utc":utc_now(),
        "positions":position_total,"configurations":len(all_run_rows),"audit":"PASS"},ensure_ascii=False,indent=2)+"\n")
    # Complete checksums include all compact report files, never the SQLite WAL/checkpoints/progress.
    checksums=[]
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name not in {"SHA256SUMS","ledger.sqlite","ledger.sqlite-wal","ledger.sqlite-shm"} and not p.name.startswith("checkpoint_"):
            checksums.append(f"{sha_file(p)}  {p.name}")
    atomic_text(out/"SHA256SUMS","\n".join(checksums)+"\n")
    write_json(out/"complete.json",{"status":"PASS","completed_utc":utc_now(),"positions":position_total,
        "configurations":len(all_run_rows),"audit":"PASS","manifest_sha256":sha_file(out/"manifest.json"),
        "selection_lock_sha256":sha_file(out/"selection_lock.json"),"sha256sums_sha256":sha_file(out/"SHA256SUMS")})
    # Complete.json is intentionally not in SHA256SUMS because it contains the checksum file's hash.
    return audit,manifest,selection,runtimes

def finalize_storage_metadata(out):
    local_bytes=directory_bytes(out)
    manifest_path=out/"manifest.json";manifest=read_json(manifest_path)
    manifest["local_output_bytes_including_sqlite_checkpoints_and_progress"]=local_bytes
    manifest["local_output_mib"]=round(local_bytes/(1024*1024),3)
    manifest["local_storage_budget_bytes"]=MAX_LOCAL_BYTES
    manifest["local_storage_budget_status"]="PASS" if local_bytes<=MAX_LOCAL_BYTES else "OVER_BUDGET"
    write_json(manifest_path,manifest)
    sums=[]
    for p in sorted(out.rglob("*")):
        if not p.is_file() or p.name in {"SHA256SUMS","complete.json","ledger.sqlite","ledger.sqlite-wal","ledger.sqlite-shm"}:
            continue
        if p.name.startswith("checkpoint_"): continue
        rel=p.relative_to(out).as_posix()
        sums.append(f"{sha_file(p)}  {rel}")
    atomic_text(out/"SHA256SUMS","\n".join(sums)+"\n")
    complete={"status":"PASS" if local_bytes<=MAX_LOCAL_BYTES else "PASS_STORAGE_OVER_BUDGET",
        "completed_utc":utc_now(),"positions":MAX_TRAIN_POSITIONS,"configurations":16,"audit":"PASS",
        "manifest_sha256":sha_file(manifest_path),"selection_lock_sha256":sha_file(out/"selection_lock.json"),
        "sha256sums_sha256":sha_file(out/"SHA256SUMS"),"local_output_bytes":local_bytes,
        "storage_budget_bytes":MAX_LOCAL_BYTES}
    write_json(out/"complete.json",complete)
    return complete

def _load_csv(path):
    if not Path(path).is_file(): return []
    with Path(path).open("r",encoding="utf-8-sig",newline="") as h: return list(csv.DictReader(h))

def prepare_protocol_and_manifest(source_root,data_root,out):
    global _RUN_CONTEXTS
    source_root=Path(source_root).resolve();data_root=Path(data_root).resolve();out=Path(out).resolve()
    out.mkdir(parents=True,exist_ok=True)
    partition=setup_runtime(source_root,data_root,out)
    # git_head above verifies the offline execution snapshot; no .git directory was supplied.
    src_hashes=source_hashes(source_root)
    overlay_hash=sha_file(e04.OVERLAY_BASE/"dpdp_gp.py")
    runner_sha=sha_file(Path(__file__));core_sha=sha_file(OUT/"gp2t_core.py")
    support_sha=sha_file(OUT/"e04_support.py");test_sha=sha_file(OUT/"test_gp2t_features.py")
    folder=data_root/f"instance_{INSTANCE}"
    order_path=find_file(folder,f"{TOTAL_SOURCE_ORDERS}_*.csv");fleet_path=find_file(folder,"vehicle_info*.csv")
    data_hashes={f"instance{INSTANCE}_orders_csv_sha256":sha_file(order_path),f"instance{INSTANCE}_fleet_csv_sha256":sha_file(fleet_path),
                 "factory_info_csv_sha256":sha_file(data_root/"factory_info.csv"),"route_info_csv_sha256":sha_file(data_root/"route_info.csv")}
    expected={f"instance{INSTANCE}_orders_csv_sha256":EXPECTED_ORDER_FILE_SHA256,
              f"instance{INSTANCE}_fleet_csv_sha256":EXPECTED_FLEET_FILE_SHA256,
              "factory_info_csv_sha256":EXPECTED_FACTORY_FILE_SHA256,"route_info_csv_sha256":EXPECTED_ROUTE_FILE_SHA256}
    if any(data_hashes.get(k)!=v for k,v in expected.items()): raise RuntimeError("Instance17 data hash mismatch")
    if partition["partition_orders_sha256"]!=EXPECTED_TRAIN_PAYLOAD_SHA256: raise RuntimeError("Instance17 Train75% payload hash mismatch")
    if partition["fleet_count"]!=FLEET_COUNT: raise RuntimeError("Instance17 fleet count mismatch")
    locations,locations_sha=initial_location_hash(e04,partition,data_root)
    data_hashes["default_simulator_seed0_initial_locations_sha256"]=locations_sha
    base,contexts=evaluator_contexts(src_hashes,overlay_hash,runner_sha,core_sha,support_sha,partition,data_hashes)
    _RUN_CONTEXTS=contexts
    protocol=registered_protocol(src_hashes,overlay_hash,runner_sha,core_sha,support_sha,partition,data_hashes,contexts)
    protocol.setdefault("runtime",{})
    protocol.setdefault("provenance",{})
    protocol["gp"]["generations"]="G0-G9"
    protocol["scope"]["population_positions"]=MAX_TRAIN_POSITIONS
    protocol["scope"]["compact_validation_only"]=True
    protocol["provenance"]["native_build_manifest_sha256"]=sha_file(OUT/"native_build_manifest.json")
    protocol["provenance"]["native_build_manifest"]=read_json(OUT/"native_build_manifest.json")
    protocol["provenance"]["hold_protocol"]="experimental-fixed-tail-v1; differential and V3 checks recorded in parent report"
    # Do not compare or import instance-9 order memberships into this run.
    protocol["simulator"]["initial_locations_hash_seed0"]=locations_sha
    protocol["simulator"]["initial_locations_hash_canonicalization"]="SHA-256 of compact sorted-key UTF-8 JSON {vehicle_id: factory_id}"
    protocol["runtime"]["python"] = sys.version.split()[0]
    protocol["runtime"]["logical_processors"] = os.cpu_count()
    protocol["runtime"]["worker_count"] = 16
    protocol["provenance"]["experimental_evaluator"] = {'variant': 'NEW10', 'adapter_sha256': {'base_adapter.py': '8e86adb3590e7b098f3054f4f347aa8a7f5fe38f6bbc0db08f36cb0ed44f1a3f', 'next_adapter.py': '4bf0d6508693e6e72408de78f4c79293d5e45d7e8bda9bba6433865400eb0c26', 'streaming_audit.py': 'c3957d02404ea4393150b5ee7129a6c12413482a9ce01ae124cbdf8cd4ab2380', 'fast_forecast.pyx': '086468d146563c8e4324a2cf678d2a18814f022ecd6f0b6193564abd820d9835', 'fast_forecast.cpython-313-x86_64-linux-gnu.so': 'b92798f0312b01b0cda651507ea69c26de8856d8b7bc669fc869ed253632b656'}, 'fresh_ledger': True, 'validation_scope': 'experimental F4 role-specific; prefix/compact FCFS/streaming audit; candidate-level parity not exhaustive'}
    protocol["provenance"]["source_worktree"]="offline execution snapshot; 17 locked file hashes and commit-object SHA verified; no .git checkout"
    protocol["provenance"]["source_worktree_status"]="offline_verified_locked_files_only"
    protocol["provenance"]["prior_run_caches_read"]=False
    protocol["provenance"]["registered_design_sha256"]={}
    design_dir=OUT/"registered_design"
    design_files={"GP_2TREE_MA_TRAN_THIET_KE.json":design_dir/"GP_2TREE_MA_TRAN_THIET_KE.json",
                  "GP_2TREE_THIET_KE_THUC_NGHIEM.md":design_dir/"GP_2TREE_THIET_KE_THUC_NGHIEM.md"}
    for name,path in design_files.items():
        if path.is_file(): protocol["provenance"]["registered_design_sha256"][name]=sha_file(path)
    protocol_sha=validate_protocol_immutable(out,protocol)
    config={"experiment":protocol["experiment"],"protocol_sha256":protocol_sha,
            "source_commit":SOURCE_COMMIT,"source_hashes":src_hashes,"overlay_sha256":overlay_hash,
            "runner_sha256":runner_sha,"core_sha256":core_sha,"support_sha256":support_sha,
            "test_sha256":test_sha,"data_hashes":data_hashes,"feature_context_hashes":contexts,
            "population":POPULATION,"generations":GENERATIONS,"GP_seeds":GP_SEEDS,"feature_sets":FEATURE_SETS,
            "mutation":MUTATION_RATE,"crossover":CROSSOVER_RATE,"max_depth":MAX_DEPTH,
            "max_nodes_per_tree":MAX_NODES_TREE,"max_nodes_pair":MAX_NODES_PAIR}
    config_hash=sha_bytes(canon(config).encode("utf-8"))
    manifest_path=out/"manifest.json"
    manifest={"status":"RUNNING","run_id":out.name,"created_utc":protocol["created_utc"],
        "source_commit":SOURCE_COMMIT,"source_hashes":src_hashes,"overlay_sha256":overlay_hash,
        "runner_sha256_at_execution":runner_sha,"feature_core_sha256_at_execution":core_sha,
        "e04_support_sha256_at_execution":support_sha,"test_sha256":test_sha,"protocol_sha256":protocol_sha,
        "config_hash":config_hash,"data_hashes":data_hashes,"train75_percent_payload_sha256":partition["partition_orders_sha256"],
        "train_original_order_count":TRAIN_ORDER_COUNT,"train_item_count":EXPECTED_TRAIN_ITEMS,
        "initial_locations_sha256":locations_sha,"GP_seeds":list(GP_SEEDS),"feature_sets":list(FEATURE_SETS),
        "population":POPULATION,"generations":"G0-G9","mutation":MUTATION_RATE,
        "crossover":CROSSOVER_RATE,"workers":16,"logical_processors":os.cpu_count(),
        "python":sys.version.split()[0],"prior_cache_used":False,"test25_accessed":False,
        "full_day100_accessed":False,"other_instances_accessed":False,"config":config}
    if manifest_path.exists():
        old=read_json(manifest_path)
        for key in ("config_hash","protocol_sha256","source_commit","source_hashes","data_hashes"):
            if old.get(key)!=manifest.get(key): raise RuntimeError(f"Existing manifest mismatch at {key}; refusing resume")
    else: write_json(manifest_path,manifest)
    # Historical comparison uses manifests only; it does not load old fitness caches or Test results.
    write_json(out/"config.json",config)
    write_csv(out/"config_matrix.csv",make_config_matrix(),list(make_config_matrix()[0]))
    for name,path in design_files.items():
        if path.is_file():
            target=out/"registered_design"/name;target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists(): target.write_bytes(path.read_bytes())
    return partition,src_hashes,overlay_hash,runner_sha,core_sha,support_sha,protocol_sha,config_hash,contexts,data_hashes,locations_sha

def run_preflight(pool,db,partition,contexts,progress_state,progress_sampler,ram_monitor,workers,
                  run_wall_start,progress_rows,progress_path,gp,state,limits):
    # Six deterministic G0 individuals across F0-F5. Their exact audited results
    # are then reused by the same-context G0 population positions.
    assignments=[("F0",0),("F1",1),("F2",2),("F3",3),("F4",4),("F5",5)]
    initials={}; entries=[];meta=[]
    for f,pos in assignments:
        if f not in initials: initials[f],_,_ = make_initial_population(f,51,gp,limits,state)
        pair=initials[f][pos]
        entries.append(task_for_eval(f,51,pair,contexts,gp,limits,"train"))
        info,ph=pair_identity(pair,f,gp,limits);meta.append((f,pos,pair,info,ph))
    if len({x["key"] for x in entries})!=6: raise RuntimeError("Preflight pairs must form six distinct exact rollout keys")
    progress_state.update({"run_id":"preflight","config":"F0-F5","gp_seed":51,"generation":0})
    rows=[];new=0;hits=0;retries_total=Counter();times=[];wall_start=time.perf_counter()
    # Isolate each registered G0 probe: persist its outcome before dispatching the next.
    for index,entry in enumerate(entries,1):
        progress_state.update({"run_id":"preflight","config":entry["task"]["feature_set"],"gp_seed":51,
                               "generation":0,"preflight_probe":index})
        one,n,h,r,t,_=run_eval_batch(pool,db,[entry],partition,"Preflight",progress_state,
            progress_sampler,ram_monitor,workers,run_wall_start,progress_rows,progress_path,preflight=True)
        rows.extend(one);new+=n;hits+=h;retries_total.update(r);times.extend(t)
        if new>MAX_PREFLIGHT_ROLLOUTS or retries_total:
            raise RuntimeError("Preflight physical budget/retry condition failed")
    retries=retries_total
    wall=time.perf_counter()-wall_start
    result_rows=[]; init_hashes=set()
    for (f,pos,pair,info,ph),result in zip(meta,rows):
        diagnostics=result.get("feature_diagnostics",{})
        if result["audit_status"]!="PASS" or int(result["orders"])!=75 or int(result["items"])!=141:
            raise RuntimeError(f"Preflight audit/completion failed for {f} G0[{pos}]")
        init_hashes.add(result["initial_locations_sha256"])
        result_rows.append({"feature_set":f,"gp_seed":51,"g0_position":pos,"tree_hash_s":info["hashes"][0],
            "tree_hash_r":info["hashes"][1],"pair_hash":ph,"J":result["J_recalculated"],
            "km":result["total_distance_km"],"delay_seconds":result["total_delay_seconds"],
            "late_orders":result["late_original_orders"],"orders":result["orders"],"items":result["items"],
            "audit":result["audit_status"],"initial_locations_sha256":result["initial_locations_sha256"],
            "feature_extraction_seconds":diagnostics.get("feature_extraction_seconds",0),
            "sequencing_evaluations":diagnostics.get("sequencing_evaluations",0),
            "routing_evaluations":diagnostics.get("routing_evaluations",0),"status":"PASS"})
    if len(init_hashes)!=1: raise RuntimeError("Initial vehicle positions differed across preflight rollouts")
    row={"run_id":"preflight","stage":"Preflight","generation":"G0","requests":len(entries),
        "fresh_rollouts":new,"cache_hits":hits,"physical_attempts":new,"retry_count":0,"wall_seconds":wall,
        "audit_pass":len(rows),"failed_results":0}
    return result_rows,row,{"status":"PASS","preflight_rollouts":len(rows),"fresh_physical_rollouts":new,"cache_hits":hits,
        "initial_locations_hash":next(iter(init_hashes)),"checks": ["75 orders / 141 items","independent v3 audit",
        "independent scorer J recomputation","strict role AST schema","same initial locations","no unreleased order visible"]}

def build_report(champions,stats,selection,audit,runtimes,contexts,variability,operators):
    by={(r["feature_set"],int(r["gp_seed"])):r for r in champions}
    lines=["# GP hai cây — Vòng A, Train75 instance 9","",
        "## Phạm vi và kiểm định","",
        "Đã huấn luyện đủ 16 cấu hình F0–F7 × GP seed 51–52, Pop100, G0–G9 trên đúng Train75 (75 đơn gốc, 141 item). Không chấm Validation, Test25, replay100 hay instance khác. Chỉ số dưới đây là Train; không hàm ý chất lượng ngoài Train.","",
        f"Audit kỹ thuật: **{audit['status']}**; SQLite `integrity_check={audit['sqlite_integrity']}`; {audit['population_positions']} vị trí cá thể; mỗi rollout được audit v3 và chấm điểm độc lập; số lần thử rollout vật lý {audit['physical_rollout_attempts']} (thành công {audit['physical_successful_rollouts']}, lỗi {audit['physical_failed_attempts']}). J được tính lại từ km và tardiness theo đơn gốc, sai số lớn nhất {audit['max_independent_j_error']}.","",
        "## Kết quả 16 run","",
        "| Feature set | GP seed | Champion G | Train J | Trễ (s) | Đơn trễ | km | Nodes S/R | Depth S/R | Unique cặp AST trong G0–G9 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in champions:
        lines.append(f"| {r['feature_set']} | {r['gp_seed']} | G{r['first_generation']} | {r['train_J']} | {r['total_delay_seconds']} | {r['late_original_orders']} | {r['distance_km']} | {r['nodes_s']}/{r['nodes_r']} | {r['depth_s']}/{r['depth_r']} | {r['unique_pair_asts_in_history']} |")
    lines.extend(["","## So sánh cấu hình đã đăng ký","",
        "Chênh lệch J được tính là cấu hình bên phải trừ cấu hình bên trái; số âm là J Train thấp hơn. Đây là so sánh mô tả của hai seed, không phải ước lượng nhân quả riêng cho một terminal.","",
        "| Contrast | Seed 51 ΔJ | Seed 52 ΔJ | Median ΔJ |", "|---|---:|---:|---:|"])
    contrasts=[("F1−F0","F0","F1"),("F2−F1","F1","F2"),("F3−F1","F1","F3"),
        ("F4−F2","F2","F4"),("F4−F3","F3","F4"),("F5−F4","F4","F5"),
        ("F6−F5","F5","F6"),("F7−F6","F6","F7")]
    for label,left,right in contrasts:
        d51=Decimal(by[(right,51)]["train_J"])-Decimal(by[(left,51)]["train_J"])
        d52=Decimal(by[(right,52)]["train_J"])-Decimal(by[(left,52)]["train_J"])
        median=(d51+d52)/Decimal(2)
        lines.append(f"| {label} | {d51} | {d52} | {median} |")
    lines.extend(["","F0→F1 đổi đơn vị cố định; F2–F5 đổi nhóm terminal; F6 thêm C6–C8; F7 giữ tên terminal F6 nhưng đổi xác suất lấy mẫu theo nhóm. Vì representation, lấy mẫu và quá trình tiến hóa có thể tương tác, các chênh lệch không cô lập nhân quả từng đặc trưng.","",
        "## Độ sâu, kích thước, đa dạng và toán tử","",
        "Xem `generation_stats.csv`, `tree_complexity.csv`, `feature_usage.csv`, `candidate_feature_stats.csv` và `genetic_operator_stats.csv` để tra từng thế hệ. Feature usage đếm lá trong AST; candidate statistics ghi zero/min/max và tỷ lệ tình huống Train có từ hai lựa chọn trở lên mà terminal thay đổi. Một terminal xuất hiện trong cây hoặc phân biệt candidate không chứng minh nó làm giảm J.","",
        "Mutation cố định ở 0.30 cho tất cả run; crossover là 0.80 và hai phép thử Bernoulli độc lập. Không chạy mức mutation nào cao hơn 0.30. `genetic_operator_stats.csv` ghi số lần yêu cầu, thành công, thay AST, tăng/giảm/giữ độ sâu subtree, từ chối do cap và fallback.","",
        "## Hai feature set khóa cho vòng B","",
        f"Theo quy tắc Train-only đăng ký trước, giữ **{selection['feature_sets_locked_for_round_B'][0]}** và **{selection['feature_sets_locked_for_round_B'][1]}**. Thứ hạng F1–F7 và điểm champion của cả hai seed nằm trong `selection_lock.json`. F0 là baseline, không được chọn làm một trong hai set.","",
        "## Preflight recovery accounting","",
        "Superseded r02/r03 dispatched six tasks each; one failure per batch was recorded and ten outcomes were not durably collected. r04 stopped before dispatch. r05 dispatched one task and recorded its R16 diagnostic failure. No invalid result was reused. This run dispatches a fresh audited six-task batch one at a time. Campaign preflight dispatch upper bound is 19; the 16,000 Train75 population positions are unchanged.","",
        "## Tài nguyên và giới hạn","",
        f"Wall time toàn run: {runtimes['wall_seconds']} giây; runner active: {runtimes['runner_active_seconds']} giây; pool tối đa {runtimes['workers_requested']} process trên {runtimes['logical_processors']} logical CPU. Peak RAM: {runtimes['peak_ram'].get('peak_process_tree_ram_mb')} MiB ({runtimes['peak_ram'].get('ram_measurement')}). CPU sampling dùng Win32 GetSystemTimes/GetProcessTimes; các batch ngắn hơn 12 giây có thể không có sample riêng.","",
        "E13 dùng full-day 9+10 và Pop50; E14 là đánh giá vị trí xuất phát. Chúng không phải đối chứng fitness Train75 tương thích. Historical manifest/hash comparison nằm trong `historical_compatibility.csv`; không dùng lịch sử làm cache hoặc warm start.","",
        "Vòng B–E chưa chạy. Chưa chấm Test25 hay ngày vận hành liên tục; không có kết luận về tổng quát hóa hoặc hiệu quả ngoài Train75.",""])
    return "\n".join(lines)

def main():
    global OUT,MAX_WORKERS_ACTUAL
    parser=argparse.ArgumentParser(description="GP2T feature/mutation/depth Round A only")
    parser.add_argument("--source-root",default=None)
    parser.add_argument("--data-root",default=None)
    parser.add_argument("--resume",default=None)
    parser.add_argument("--workers",type=int,default=None)
    args=parser.parse_args()
    run_wall_start=time.perf_counter();runner_started=time.perf_counter();started_utc=utc_now()
    if args.resume:
        OUT=Path(args.resume).resolve()
    else: OUT=Path(__file__).resolve().parent
    root=OUT.parent.parent
    source_root=Path(args.source_root).resolve() if args.source_root else Path(
        os.environ.get("GP_DPDP_SOURCE_ROOT", Path(__file__).resolve().parent)).resolve()
    workspace=Path(os.environ.get("GP_DPDP_WORKSPACE_ROOT", source_root.parents[1])).resolve()
    data_root=Path(args.data_root).resolve() if args.data_root else Path(
        os.environ.get("GP_DPDP_DATA_ROOT", workspace/"datasets"/"huawei-xingtian"/"benchmark")).resolve()
    if not source_root.is_dir() or git_head(source_root)!=SOURCE_COMMIT:
        raise RuntimeError("Pinned clean source worktree 98c9f72 not found; refusing another source")
    workers=4 if args.workers is None else int(args.workers)
    if workers<1 or workers>16: raise ValueError("Round A permits 1..16 workers; mutation remains fixed at 0.30")
    MAX_WORKERS_ACTUAL=workers
    if (OUT/"complete.json").is_file():
        complete=read_json(OUT/"complete.json")
        if complete.get("status")=="PASS": raise RuntimeError("This Round A run is already complete; refusing to retrain")
    # Set the E04 helper's locations explicitly. The dirty project workspace is only read for history/data discovery.
    os.environ["GP2T_ROOT"]=str(root);os.environ["GP2T_SOURCE_ROOT"]=str(source_root)
    os.environ["GP2T_OVERLAY_BASE"]=str(OUT/"source_overlay")
    partition,src_hashes,overlay_hash,runner_sha,core_sha,support_sha,protocol_sha,config_hash,contexts,data_hashes,loc_hash=prepare_protocol_and_manifest(source_root,data_root,OUT)
    # Unit tests are simulator-free. They are repeated and recorded before any rollout.
    checks=test_gp2t_features.run_tests(_E04,_E04.gp,_ADAPTER_STATE)
    checks.append(test_gp2t_features.run_batch_failure_collection_test(sys.modules[__name__]))
    checks.append(test_gp2t_features.run_preflight_wiring_test(sys.modules[__name__],_E04.gp,_ADAPTER_STATE))
    _ADAPTER_STATE.update({"feature_set":"F0","serial_role":"R","active_role":"S","role_queue":[],"job":None})
    if len(checks)<10 or any(x["status"]!="PASS" for x in checks): raise RuntimeError("Feature/schema/GP unit tests failed before training")
    write_json(OUT/"preflight_checks.json",{"unit_tests":checks,"status":"UNIT_TESTS_PASS","rollouts_started":False})
    db=open_db(OUT/"ledger.sqlite")
    meta=db.execute("SELECT value FROM metadata WHERE key='config_hash'").fetchone()
    if meta and meta[0]!=config_hash: raise RuntimeError("SQLite checkpoint/cache context differs from protocol")
    db.execute("INSERT OR REPLACE INTO metadata VALUES('config_hash',?)",(config_hash,))
    db.execute("INSERT OR REPLACE INTO metadata VALUES('protocol_sha256',?)",(protocol_sha,));db.commit()
    prior_progress=_load_csv(OUT/"progress.csv")
    progress_rows=prior_progress;accounting_rows=_load_csv(OUT/"accounting.csv")
    performance_rows=_load_csv(OUT/"performance.csv")
    preflight_rows=_load_csv(OUT/"preflight.csv")
    init_rows=_load_csv(OUT/"initialization.csv")
    progress_path=OUT/"progress.csv";progress_state={"runner_started":runner_started,"cache_hits":0}
    progress_sampler=ProgressSampler();ram_monitor=_E04.WinMonitor();ram_monitor.start()
    progress_state.update({"run_id":"preflight","config":"preflight","gp_seed":"","generation":""})
    pool=None
    try:
        pool=ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context("spawn"),
            initializer=worker_init,initargs=(str(source_root),str(data_root),str(OUT)))
        pool_check=check_pool_order(pool,workers)
        write_json(OUT/"preflight_checks.json",{"unit_tests":checks,"pool_order_test":pool_check,
            "status":"POOL_AND_UNIT_TESTS_PASS","rollouts_started":False})
        fresh_initials={}
        # Verify G0 parity for F0/F1 without rollout; both use the same terminals and RNG path.
        for seed in GP_SEEDS:
            p0,_,_=make_initial_population("F0",seed,_E04.gp,_E04.LIMITS,_ADAPTER_STATE)
            p1,_,_=make_initial_population("F1",seed,_E04.gp,_E04.LIMITS,_ADAPTER_STATE)
            hashes0=[list(pair_identity(p,"F0",_E04.gp,_E04.LIMITS)[0]["hashes"]) for p in p0]
            hashes1=[list(pair_identity(p,"F1",_E04.gp,_E04.LIMITS)[0]["hashes"]) for p in p1]
            if hashes0!=hashes1: raise RuntimeError(f"G0 F0/F1 initialization parity failed for seed {seed}")
        checks.append({"check":"G0 F0/F1 AST parity for seeds51/52","status":"PASS"})
        preflight_started=time.perf_counter()
        pf_rows,pf_account,pf_check=run_preflight(pool,db,partition,contexts,progress_state,progress_sampler,
            ram_monitor,workers,run_wall_start,progress_rows,progress_path,_E04.gp,_ADAPTER_STATE,_E04.LIMITS)
        # Rebuild the registered preflight ledger from any already completed exact keys on resume.
        preflight_rows=pf_rows
        accounting_rows=[x for x in accounting_rows if x.get("stage")!="Preflight"]+[pf_account]
        write_csv(OUT/"preflight.csv",preflight_rows,list(preflight_rows[0]))
        write_json(OUT/"preflight_checks.json",{"unit_tests":checks,"pool_order_test":pool_check,
            "preflight":pf_check,"status":"PREFLIGHT_PASS","rollouts_started":True})
        save_progress_and_accounting(OUT,progress_rows,accounting_rows,performance_rows,[])
        training_started=time.perf_counter()
        config_order=[(f,s) for f in FEATURE_SETS for s in GP_SEEDS]
        results=[]
        for idx,(feature_set,gp_seed) in enumerate(config_order,1):
            progress_state.update({"run_id":f"{feature_set}_seed{gp_seed}","config":feature_set,"gp_seed":gp_seed,"generation":""})
            result=run_one_configuration(feature_set,gp_seed,db,pool,contexts,partition,progress_state,
                progress_sampler,ram_monitor,workers,run_wall_start,progress_rows,progress_path,
                accounting_rows,performance_rows,{},init_rows,config_hash,runner_started)
            results.append(result)
            print(f"{utc_now()} config {idx}/16 complete: {result['run_id']} champion Train J={result['best']['J']}",flush=True)
            save_progress_and_accounting(OUT,progress_rows,accounting_rows,performance_rows,[])
        # Derived artifacts are rebuilt from the SQLite ledger so resume order cannot alter them.
        # Reconstruct initialization proof for all 16 contexts, even when a run resumed mid-way.
        init_rows=[]
        for f,s in config_order:
            _,_,rows=make_initial_population(f,s,_E04.gp,_E04.LIMITS,_ADAPTER_STATE);init_rows.extend(rows)
        audit,manifest,selection,runtimes=rebuild_outputs(OUT,db,
            {"data_hashes":data_hashes,"partition_orders_sha256":partition["partition_orders_sha256"]},
            contexts,partition,src_hashes,overlay_hash,runner_sha,core_sha,support_sha,protocol_sha,config_hash,
            progress_rows,accounting_rows,performance_rows,init_rows,preflight_rows,
            {"unit_tests":checks,"pool_order_test":pool_check,"preflight":pf_check},
            started_utc,run_wall_start,ram_monitor,data_root,source_root)
        # Prune only SQLite's transient journal after all worker handles and cursors are closed.
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        db.execute("VACUUM")
        db.close();db=None
        complete=finalize_storage_metadata(OUT)
        local_bytes=complete["local_output_bytes"]
        print(f"ROUND A COMPLETE audit={audit['status']} outputs={OUT} bytes={local_bytes} ",flush=True)
        print(f"Two feature sets locked for B: {selection['feature_sets_locked_for_round_B']}",flush=True)
    finally:
        if pool is not None: pool.shutdown(wait=True,cancel_futures=False)
        ram_monitor.stop()
        if db is not None:
            try: db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            except Exception: pass
            db.close()

if __name__=="__main__":
    mp.freeze_support()
    main()






