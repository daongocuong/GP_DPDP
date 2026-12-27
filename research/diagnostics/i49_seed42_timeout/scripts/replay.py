"""One isolated Windows process per replay. No ledger access or training imports from run.py."""
import csv
import ctypes
import faulthandler
import io
import itertools
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
import traceback
import _winapi
from collections import Counter
from pathlib import Path
from time import perf_counter as clock

from extract import COPY, ROOT, OUT

DATA = ROOT/"datasets/huawei-xingtian/benchmark"
SOURCE = ROOT/"GP-DPDP/GP-DPDP_F4_FixedM20/dvrpsim"
DEEP = os.environ.get("I49_PROFILE_PAIR")=="1"
RAW = COPY/("pair" if DEEP else "raw")
BUDGET = 90 if DEEP else 300
RAW.mkdir(exist_ok=True)
sys.path.insert(0, str(COPY))


def train_only(e04, data):
    with (data/"instance_49/3000_1.csv").open("rb") as f:
        payload = b"".join(itertools.islice(f, 2251))
    assert runner.sha_bytes(payload) == runner.EXPECTED_TRAIN_PAYLOAD_SHA256
    rows = list(csv.DictReader(io.StringIO(payload.decode("utf-8-sig"))))
    return dict(payload=payload, orders=rows, partition_orders_sha256=runner.sha_bytes(payload))


def memory():
    info = (ctypes.c_size_t * 12)()
    if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(info), 80):
        return round(info[2]/1048576, 2)
    return None


def profile(position, directory):
    global runner
    import round_a_runner as runner
    import orjson
    runner.build_train_partition = train_only
    runner.worker_init(SOURCE, DATA, COPY)
    import speed
    import f4batch
    import fast_forecast
    e = runner._E04
    task = json.loads((OUT/"trees_g0.json").read_text())[position]
    assert task["position"] == position
    for name in ("factory_info","route_info","instance_49/vehicle_info_100"):
        expected = {"factory_info":runner.EXPECTED_FACTORY_FILE_SHA256,
                    "route_info":runner.EXPECTED_ROUTE_FILE_SHA256,
                    "instance_49/vehicle_info_100": runner.EXPECTED_FLEET_FILE_SHA256}
        assert runner.sha_file(DATA/(name+".csv")) == expected[name]
    state = Counter()
    current = {"epoch":-1, "sim":0}
    events = (directory/"events.jsonl").open("wb")
    groups = (directory/"groups.jsonl").open("wb")
    stacks = (directory/"stacks.txt").open("wb")
    start_cpu = time.process_time()
    start = clock()

    def emit(kind, **data):
        wall = clock()-start
        row = dict(current, kind=kind, wall=wall, cpu=time.process_time()-start_cpu,
                   rss_mb=memory(), counters=dict(state), candidate_s=state["examined"]/max(wall,1e-6))
        row.update(data)
        events.write(orjson.dumps(row)+b"\n")
        events.flush()
        groups.flush()

    def timed(obj, name, label):
        original = getattr(obj, name)
        def measure(*args, **kwargs):
            begin = clock()
            try:
                return original(*args, **kwargs)
            finally:
                state[label] += clock()-begin
                state[label+"_calls"] += 1
        setattr(obj, name, measure)

    for obj, name, label in [(e.insertion.Snapshot,"check","check_s"),
                             (e.insertion.Snapshot,"forecast","forecast_s"),
                             (e.insertion.Snapshot,"metrics","metrics_s"),
                             (e.insertion,"predict_fixed_routes","predict_s"),
                             (e,"audit","audit_s"), (e.runner,"verify","verify_s"),
                             (speed,"encode","encode_s"), (speed,"prepare_graph","graph_setup_s")]:
        timed(obj,name,label)
    if DEEP:
        for name in ("compact","account","forecast"):
            timed(fast_forecast,name,"cython_"+name+"_s")
        timed(e.runner.RunModel,"_enforce_decision","enforce_s")
    from dpdp_v3_trace import TraceWriter
    timed(TraceWriter,"decision","trace_write_s")
    observe = e.insertion.Snapshot.observe
    def snapshot(model):
        t = clock()
        result = observe(model)
        state["snapshot_s"] += clock()-t
        return result
    e.insertion.Snapshot.observe = staticmethod(snapshot)
    prepare = speed.prepare_graph

    class Graph:
        def __init__(self, graph, caps):
            self.native = graph
            self.caps = caps

        @property
        def accelerated(self):
            return self.native.accelerated

        def batch(self,*args):
            if DEEP:
                nodes, starts, routes = args[2:5]
                counts = Counter()
                for start_v,route in zip(starts,routes):
                    factories = {nodes[index][0] for index in route}
                    if start_v[0] < 3:
                        factories.add(nodes[start_v[1]][0])
                    counts.update(factories)
                counts.update([nodes[index][0] for index in args[-2:]])
                state["port_excess"] = max(count-self.caps[f] for f,count in counts.items())
            t = clock()
            result = self.native.batch(*args)
            state["batch_s"] += clock()-t
            winners, feasible, lifo, capacity = result[:4]
            state.update(dict(examined=feasible+lifo+capacity, feasible=feasible,
                              rejected=lifo+capacity, lifo=lifo, capacity=capacity,
                              forecast_candidates=feasible, S=feasible, R=len(winners)))
            state["accelerated"] = self.accelerated
            return result

    def graph_factory(snap):
        g, idx = prepare(snap)
        assert isinstance(g,f4batch.Graph)
        caps = [x.resource.capacity for x in snap.view.locations] if DEEP else None
        return Graph(g,caps),idx
    speed.prepare_graph = graph_factory
    source = runner.core.make_candidate_source
    last = [0]
    def candidate_source(*args):
        generate = source(*args)
        def measured(snap,plans,group,admitted,before,stats,**opts):
            start_group = clock()
            previous = state.copy()
            route_lengths = [len(plan.future) for plan in plans.values()]
            emitted = 0
            for candidate in generate(snap,plans,group,admitted,before,stats,**opts):
                emitted += 1
                yield candidate
            state["groups"] += 1
            state["group_s"] += clock()-start_group
            state["no_winner"] += int(not emitted)
            row = {k:state[k]-previous[k] for k in ("examined","feasible","lifo","capacity","R","batch_s",
                                                    "encode_s","metrics_s","forecast_s","group_s","accelerated")}
            row.update(epoch=current["epoch"],sim=snap.now,wall=clock()-start,group=state["groups"],
                       route_max=max(route_lengths),route_mean=sum(route_lengths)/len(route_lengths),
                       squared_stops=sum(x*x for x in route_lengths), no_winner=not emitted)
            if DEEP:
                row["port_excess"] = state["port_excess"]
            groups.write(orjson.dumps(row)+b"\n")
            heartbeat()
        return measured
    runner.core.make_candidate_source = candidate_source

    def heartbeat():
        elapsed = clock()-start
        if elapsed-last[0] >= 10:
            emit("tick")
            last[0] = elapsed

    original_step = e.runner.step_simulation_event
    def step(model, started, limit, simulation_limit):
        heartbeat()
        t = clock()
        try:
            return original_step(model,started,limit,simulation_limit)
        finally:
            state["event_s"] += clock()-t
    e.runner.step_simulation_event = step
    runner.install_worker_adapters()
    callback = e.runner.RunModel.routing_callback
    def decision(model):
        current.update(epoch=current["epoch"]+1,sim=model.env.now)
        frozen = getattr(model,"_frozen",False)
        t = clock()
        raw = callback(model)
        duration = clock()-t
        state["decision_s"] += duration
        stats = model.policy.decisions[-1]
        state["R_score_s"] += stats.get("gp_scoring_seconds",0)
        state["enumeration_s"] += stats.get("candidate_enumeration_seconds",0)
        state["deferred_groups"] += len(stats["deferred"])
        job = runner._ADAPTER_STATE["job"]
        state["feature_inclusive_s"] = job["feature_extraction_seconds"]
        orders = list(model.orders)
        appeared = {o.original_id for o in orders}
        unfinished = {o.original_id for o in orders if not o.is_delivered}
        accepted = {o.original_id for o in orders if o.is_accepted}
        deferred = {x["order"] for x in stats["deferred"]}
        published = raw["vehicles"]
        lengths, loads = [], []
        for v in model.vehicles:
            new = published.get(v.id,{}).get("next_visits")
            if new is None:
                new = [dict(delivery_list=[o.id for o in z.delivery_list]) for z in v.next_visits]
            lengths.append(len(new))
            loads.append(len({model.get_order_by_id(i).original_id for z in new for i in z["delivery_list"]}))
        current.update(appeared=len(appeared), accepted=len(accepted), pending=len(appeared-accepted),
                       deferred=len(deferred), delivered=len(appeared-unfinished),
                       delivered_items=sum(o.is_delivered for o in orders), active_vehicles=sum(x>0 for x in lengths),
                       stops=lengths, orders=loads, route_max=max(lengths),route_mean=statistics.mean(lengths),
                       route_median=statistics.median(lengths),load_sd=statistics.pstdev(loads),
                       hold=frozen)
        emit("decision",decision_s=duration)
        heartbeat()
        return raw
    e.runner.RunModel.routing_callback = decision
    task_data = dict(eval_key=task["eval_key"],seed_gp=42,trees=[task["S"],task["R"]],
                     architecture="Q1p",instance=49,partition="train",feature_set="F4",capture_decisions=True)
    faulthandler.dump_traceback_later(1 if DEEP else 10,repeat=True,file=stacks)
    emit("start",backend=runner._ADAPTER_STATE["native_backend"]["f4batch_sha256"])
    (directory/"start").write_text(f"{start} {os.getpid()}")
    try:
        result = runner.worker_rollout(task_data)
        emit("pass", J=result["J_recalculated"],signature=result["decision_signature_sha256"],
             audit=result["audit_status"])
    except TimeoutError:
        emit("censored")
    except Exception:
        emit("error",error=traceback.format_exc())
        raise
    finally:
        faulthandler.cancel_dump_traceback_later()
        events.close()
        groups.close()
        stacks.close()


def supervise(selected, workers):
    running = {}
    while selected or running:
        while selected and len(running)<workers:
            pos = selected.pop(0)
            directory = RAW/str(pos)
            directory.mkdir()
            log = (directory/"console").open("wb")
            child = subprocess.Popen([sys.executable,"-B",str(Path(__file__).resolve()),"child",str(pos)],cwd=COPY,
                                     stdout=log, stderr=subprocess.STDOUT,
                                     env=dict(os.environ,TEMP=str(directory),TMP=str(directory)))
            running[pos] = [child,directory,log,None,None]
        for pos, job in list(running.items()):
            child, directory, log, start, handle = job
            if start is None and (directory/"start").exists():
                value = (directory/"start").read_text()
                if len(value.split()) == 2:
                    stamp, pid = value.split()
                    job[3] = float(stamp)
                    job[4] = _winapi.OpenProcess(0x100001,False,int(pid))
            if child.poll() is None:
                if start and clock()-start>=BUDGET:
                    if _winapi.WaitForSingleObject(handle,0)==258:
                        _winapi.TerminateProcess(handle,124)
                    child.wait()
                    (directory/"cutoff").write_text(str(clock()-start))
                else:
                    continue
            log.close()
            if handle:
                _winapi.CloseHandle(handle)
            print(pos,child.returncode,flush=True)
            del running[pos]
            if child.returncode and not (directory/"cutoff").exists():
                print((directory/"console").read_text()[-1800:],flush=True)
        time.sleep(.08)


if __name__ == "__main__":
    if sys.argv[1:2]==["child"]:
        pos = int(sys.argv[2])
        profile(pos, RAW/str(pos))
        os._exit(0)
    else:
        selected = json.loads((OUT/"diagnostic_replay/selection.json").read_text())
        order = [selected[i] for i in (0,5,10,1,6,11,2,7,12,3,8,13,4,9,*range(14,27))]
        if DEEP:
            order = [66,12]
        pending = [p for p in order if not (RAW/str(p)).exists()]
        supervise(pending,1 if DEEP else 12)
