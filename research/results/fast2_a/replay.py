"""Replay pinned NEW10 fixtures in Windows spawn workers. No GP training or fitness reads."""
import argparse

from concurrent.futures import ProcessPoolExecutor
import cProfile
import csv
import hashlib
import pickle
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time
import traceback

WORKERS = 16
INSTANCES = (57, 49, 41, 17)
CASES = ("G1_P87", "G0_P3", "G0_P97", "G0_P7")
BINARY_HASHES = {
    "fast_forecast": "cfe5e0b90b219b35bac185b361bd110c4ae44a4f4194160fbe8403e4ec2db3ff",
    "f4batch": "fcc353c106f45084cb952790fb9ffd4546a1425c655da35bf756de1696c6dc02",
}


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical_batch_args(args):
    """Replace rollout-local order indexes with their referenced order values."""
    values = list(args)
    order_rows = values[5]
    values[2] = [
        (location, deliveries, pickups, tuple(order_rows[index] for index in order_ids))
        for location, deliveries, pickups, order_ids in values[2]
    ]
    values[5] = tuple(sorted(order_rows))
    return tuple(values)


def canonical_batch_bytes(args, result):
    """Serialize semantic values without pickle's object-alias memoization."""
    return json.dumps(
        (canonical_batch_args(args), result), sort_keys=True,
        separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")


def prepare_main(bench, stage, instance, wall_limit=600):
    sys.path.insert(0, str(stage))
    import round_a_runner as runner
    import native_manifest

    native_manifest.verify()
    if wall_limit != 600:
        if not hasattr(runner, "ROLLOUT_WALL_SECONDS"):
            raise RuntimeError("Staged evaluator lacks a profiling-only wall limit")
        runner.ROLLOUT_WALL_SECONDS = float(wall_limit)
    data = bench.parent / "data"
    with (bench / "workload_train75.csv").open(encoding="utf-8-sig") as stream:
        row = next(row for row in csv.DictReader(stream) if int(row["instance"]) == instance)
    runner.INSTANCE = instance
    runner.TOTAL_SOURCE_ORDERS = int(row["orders_full"])
    runner.TRAIN_ORDER_COUNT = int(row["orders_train75"])
    runner.EXPECTED_TRAIN_ITEMS = int(row["items_train75"])
    runner.FLEET_COUNT = runner.DISTANCE_DIVISOR = int(row["vehicles"])
    runner.EXPECTED_TEST_ORDERS = runner.TOTAL_SOURCE_ORDERS - runner.TRAIN_ORDER_COUNT
    runner.EXPECTED_TRAIN_PAYLOAD_SHA256 = row["train_payload_sha256"]
    order_file, = (data / f"instance_{instance}").glob(f"{runner.TOTAL_SOURCE_ORDERS}_*.csv")
    with order_file.open(encoding="utf-8-sig", newline="") as stream:
        runner.EXPECTED_TOTAL_ITEMS = sum(
            sum(int(item[column]) for column in ("q_standard", "q_small", "q_box"))
            for item in csv.DictReader(stream)
        )
    runner.EXPECTED_TEST_ITEMS = runner.EXPECTED_TOTAL_ITEMS - runner.EXPECTED_TRAIN_ITEMS
    for name, digest in (("factory_info.csv", runner.EXPECTED_FACTORY_FILE_SHA256),
                         ("route_info.csv", runner.EXPECTED_ROUTE_FILE_SHA256)):
        if sha(data / name) != digest:
            raise ValueError(f"Unexpected {name}")
    runner.worker_init(bench.parent / "source", data, stage)
    import fast_forecast
    return runner, runner._TRAIN_PARTITION, runner.read_json(bench / "pilot_F4.json"), fast_forecast


class ProfilePrefix(Exception):
    pass


def lane(config, instance, cases, submitted, lane_id):
    from static_inputs import StaticInputs
    bench = Path(config["bundle"])
    sys.path.insert(0, str(bench))
    mode = config["mode"]
    latest = mode.startswith("main-")
    native = latest or mode in ("batch", "fast2-a")
    policy_overlay = mode == "main-fast2c" or (mode == "main-fast2-a" and config["profile"])
    if policy_overlay:
        os.environ["GP2T_FAST2C_POLICY_OVERLAY"] = "1"
    else:
        os.environ.pop("GP2T_FAST2C_POLICY_OVERLAY", None)
    started = time.perf_counter()
    stage = Path(config["main_stage"]) if latest else bench
    if latest:
        a, part, pilot, forecast = prepare_main(bench, stage, instance, config["wall_limit"])
    else:
        import measure
        a, part, pilot, forecast = measure.prepare(
            instance, "speed" if native else "new10", bench.parent / "source", bench.parent / "data"
        )
    import next_adapter
    modules = [forecast]
    cache = StaticInputs()
    if mode in ("static-new10", "fast2-a", "main-fast2-a", "main-fast2c"):
        import dpdp_problemdata
        cache.install(dpdp_problemdata)
    if native:
        import speed
        modules.append(speed.f4batch)
        if mode in ("fast2-a", "main-fast2-a", "main-fast2c"):
            speed.prepare_graph = cache.graph_factory(speed.prepare_graph)
        prepare_graph = speed.prepare_graph
        batch_digest = None
        graph_observations = []
        batch_frames = []
        batch_canonical_digest = hashlib.sha256()
        batch_result_digest = hashlib.sha256()
        profile_backend = config["native_profile"]
        if profile_backend:
            sys.path.insert(0, profile_backend)
            import f4batch_profile
            speed.f4batch = f4batch_profile
    fast2c_native = None
    if mode == "main-fast2c":
        import fast2c_native
        fast2c_native.install(a._E04)
        modules.append(fast2c_native.f4rbatch)

    if native:
        class ObservedGraph:
            def __init__(self, graph):
                self.graph = graph
                self.raw = getattr(graph, "graph", graph)
                self.start = dict(self.raw.profile) if profile_backend else {}
                self.binding_s = 0.0
                graph_observations.append(self)

            @property
            def accelerated(self):
                return self.graph.accelerated

            def batch(self, *args):
                before = time.perf_counter()
                result = self.graph.batch(*args)
                self.binding_s += time.perf_counter() - before
                if config["parity_trace"]:
                    result_bytes = pickle.dumps(result, protocol=4)
                    canonical_bytes = canonical_batch_bytes(args, result)
                    batch_digest.update(pickle.dumps((args, result), protocol=4))
                    batch_canonical_digest.update(canonical_bytes)
                    batch_result_digest.update(result_bytes)
                    batch_frames.append((
                        hashlib.sha256(pickle.dumps(args, protocol=4)).hexdigest(),
                        hashlib.sha256(result_bytes).hexdigest(),
                        hashlib.sha256(canonical_bytes).hexdigest(),
                    ))
                    capture_index = config["capture_batch_index"]
                    if capture_index is not None and len(batch_frames) - 1 == capture_index:
                        capture_path = output / f"{prefix.name}_batch{capture_index}.pkl"
                        with capture_path.open("wb") as stream:
                            pickle.dump((args, result), stream, protocol=4)
                return result

        def traced_graph(snapshot):
            graph, index = prepare_graph(snapshot)
            return ObservedGraph(graph), index

        if config["parity_trace"] or profile_backend:
            speed.prepare_graph = traced_graph
    binaries = {module.__name__: dict(path=module.__file__, sha256=sha(module.__file__))
                for module in modules}
    if not latest and any(info["sha256"] != BINARY_HASHES[name] for name, info in binaries.items()):
        raise ValueError(f"Unexpected native binaries: {binaries}")
    if native and profile_backend:
        binaries["f4batch_profile"] = dict(path=f4batch_profile.__file__, sha256=sha(f4batch_profile.__file__))
    setup = time.perf_counter() - started
    output = Path(config["out"])
    audit = a._E04.audit
    for ordinal, case_id in enumerate(cases):
        case = next(case for case in pilot["cases"] if case["id"] == case_id)
        trees = tuple(a._E04.gp.parse_node(tree) for tree in case["trees"])
        hashes = list(a.core.pair_info(trees, "F4", a._E04.gp, a._E04.LIMITS)["hashes"])
        reference = case["reference_I17_train75"]
        if hashes != [reference["S_sha256"], reference["R_sha256"]]:
            raise ValueError("Saved tree hash mismatch")
        suffix = f"_lane{lane_id:02}" if config["warm_repeat"] else ""
        prefix = output / f"I{instance}_{cases[0]}_{ordinal}_{case_id}{suffix}"
        next_adapter.COUNTS.clear()
        if native:
            graph_observations.clear()
            speed.last_fast_count = 0
        data = dict(instance=instance, case=case_id, ordinal=ordinal, mode=mode,
                    setup_s=setup, dispatch_wait_s=started - submitted, pid=os.getpid(),
                    trees=hashes, binaries=binaries, timeout_s=config["wall_limit"],
                    evaluator={name: sha(stage / name) for name in
                               ("round_a_runner.py", "gp2t_core.py", "dpdp_insertion.py",
                                "next_adapter.py", "speed.py")},
                    partition_sha256=part["partition_orders_sha256"], status="RUNNING")
        experiment_flags = {
            phase: os.environ.get(f"GP2T_FAST2D_{phase}") == "1"
            for phase in ("ENCODING", "FEASIBILITY", "S")
        }
        if any(experiment_flags.values()):
            data["fast2d_flags"] = experiment_flags
        if (stage / "fast2c_native.py").is_file():
            data["evaluator"]["fast2c_native.py"] = sha(stage / "fast2c_native.py")
        if hasattr(a._E04.insertion, "fast2c_profile_snapshot"):
            insertion_path = Path(a._E04.insertion.__file__).resolve()
            data["evaluator"]["runtime_dpdp_insertion.py"] = sha(insertion_path)
            data["runtime_dpdp_insertion_path"] = str(insertion_path)
        path = prefix.with_suffix(".json")
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        if fast2c_native is not None:
            fast2c_native.reset_stats()
        insertion_profile_reset = getattr(a._E04.insertion, "fast2c_profile_reset", None)
        if callable(insertion_profile_reset):
            insertion_profile_reset(selection_profile_enabled=bool(config["profile"]))
        set_phase_profile = getattr(a._E04.insertion, "set_phase_profile", None)
        if callable(set_phase_profile):
            set_phase_profile(True, reset=True)

        def timed_audit(*args, **kwargs):
            audit_started = time.perf_counter()
            try:
                return audit(*args, **kwargs)
            finally:
                data["audit_s"] = time.perf_counter() - audit_started

        a._E04.audit = timed_audit
        policy = a._E04.insertion.InsertionPolicy
        original_decide = policy.decide
        decisions = 0
        stopped_at_prefix = False

        def bounded_decide(self, model):
            nonlocal decisions, stopped_at_prefix
            if decisions == config["profile_decisions"]:
                stopped_at_prefix = True
                raise ProfilePrefix
            result = original_decide(self, model)
            decisions += 1
            return result

        if config["profile_decisions"]:
            policy.decide = bounded_decide
        rank_digest = hashlib.sha256()
        batch_digest = hashlib.sha256()
        rank_counts = {}
        rank_phase = {"r_score_path_wall_seconds": 0.0, "r_score_calls": 0,
                      "protected_divisions": 0, "saturations": 0}
        ranker = a._E04.gp.TreeRanker
        rank_call = ranker.__call__

        def record_rank(self, features, score):
            rank_counts[self.role] = rank_counts.get(self.role, 0) + 1
            rank_digest.update(pickle.dumps((self.role, tuple(sorted(features.items())), score), protocol=4))

        def ranked(self, features, vehicle_num=None):
            started_rank = time.perf_counter()
            div_before = self.stats["protected_divisions"]
            sat_before = self.stats["saturations"]
            score = rank_call(self, features, vehicle_num)
            if self.role == "R":
                rank_phase["r_score_path_wall_seconds"] += time.perf_counter() - started_rank
                rank_phase["r_score_calls"] += 1
                rank_phase["protected_divisions"] += self.stats["protected_divisions"] - div_before
                rank_phase["saturations"] += self.stats["saturations"] - sat_before
            if config["parity_trace"]:
                record_rank(self, features, score)
            return score

        ranker.__call__ = ranked
        rank_many = None
        if fast2c_native is not None:
            rank_many = ranker.rank_many

            def ranked_many(self, feature_rows, vehicle_num=None):
                started_rank = time.perf_counter()
                div_before = self.stats["protected_divisions"]
                sat_before = self.stats["saturations"]
                scores = rank_many(self, feature_rows, vehicle_num)
                if self.role == "R":
                    rank_phase["r_score_path_wall_seconds"] += time.perf_counter() - started_rank
                    rank_phase["r_score_calls"] += len(feature_rows)
                    rank_phase["protected_divisions"] += self.stats["protected_divisions"] - div_before
                    rank_phase["saturations"] += self.stats["saturations"] - sat_before
                if config["parity_trace"]:
                    for features, score in zip(feature_rows, scores):
                        record_rank(self, features, score)
                return scores

            ranker.rank_many = ranked_many
        profiler = cProfile.Profile() if config["profile"] else None
        before, cpu = time.perf_counter(), time.process_time()
        try:
            task = dict(trees=case["trees"], feature_set="F4", seed_gp=42,
                        eval_key=f"{instance}-{case_id}")
            if profiler:
                profiler.enable()
            result = a.worker_rollout(task)
            elapsed = result["elapsed_seconds"]
            diagnostics = result.pop("feature_diagnostics")
            data.update(result=result, diagnostics=diagnostics,
                        status="PASS" if elapsed <= config["wall_limit"] else "TIMEOUT")
            if native:
                data["segment_candidates"] = speed.last_fast_count
        except Exception as error:
            if stopped_at_prefix:
                data.update(status="PROFILE_PREFIX", decisions=decisions)
            else:
                timed_out = isinstance(error, TimeoutError) or "F4_GUARD_600" in str(error)
                data.update(status="TIMEOUT" if timed_out else "ERROR",
                            error=traceback.format_exc())
        finally:
            if profiler:
                profiler.disable()
                profiler.dump_stats(str(prefix.with_suffix(".prof")))
            data.update(wall_s=time.perf_counter() - before, cpu_s=time.process_time() - cpu,
                        adapter_counts=dict(next_adapter.COUNTS), graph_builds=cache.graph_builds,
                        static_table_entries=len(cache.tables))
            a._E04.audit = audit
            policy.decide = original_decide
            ranker.__call__ = rank_call
            if rank_many is not None:
                ranker.rank_many = rank_many
            if native and profile_backend:
                totals = {}
                for observed in graph_observations:
                    for key, value in observed.raw.profile.items():
                        totals[key] = totals.get(key, 0) + value - observed.start.get(key, 0)
                totals["python_native_call_s"] = sum(graph.binding_s for graph in graph_observations)
                data["native_profile"] = totals
            if config["parity_trace"]:
                data["rank_trace_sha256"] = rank_digest.hexdigest()
                data["rank_trace_counts"] = rank_counts
                if native:
                    data["batch_trace_sha256"] = batch_digest.hexdigest()
                    if config["parity_trace"]:
                        data["batch_canonical_trace_sha256"] = batch_canonical_digest.hexdigest()
                        data["batch_result_trace_sha256"] = batch_result_digest.hexdigest()
                    if config["trace_frames"]:
                        data["batch_frames"] = batch_frames
            data["phase_profile"] = dict(
                rank_phase=rank_phase,
                insertion=(a._E04.insertion.phase_profile_snapshot()
                           if hasattr(a._E04.insertion, "phase_profile_snapshot") else
                           a._E04.insertion.fast2c_profile_snapshot()
                           if hasattr(a._E04.insertion, "fast2c_profile_snapshot") else {}),
                feature_diagnostics=data.get("diagnostics") or a.last_phase_profile(),
                fast2c=(fast2c_native.snapshot() if fast2c_native is not None else None),
            )
            path.write_text(json.dumps(data, indent=2), encoding="utf-8")
            print(path.name, data["status"], round(data["wall_s"], 3), flush=True)
        if data["status"] == "ERROR":
            raise RuntimeError(data["error"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True, help="Pinned release work/bench")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mode", choices=("new10", "static-new10", "batch", "fast2-a",
                                           "main-new10", "main-fast2-a", "main-fast2c"), required=True)
    parser.add_argument("--main-stage", type=Path)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--profile", action="store_true")
    parser.add_argument("--native-profile", type=Path)
    parser.add_argument("--profile-decisions", type=int, default=0)
    parser.add_argument("--profile-wall-limit", type=int, default=600)
    parser.add_argument("--parity-trace", action=argparse.BooleanOptionalAction,
                        help="Hash the complete native batch and Python ranker streams")
    parser.add_argument("--trace-frames", action="store_true",
                        help="Save per-batch argument and result hashes")
    parser.add_argument("--capture-batch-index", type=int)
    parser.add_argument("--priority", action="store_true")
    parser.add_argument("--single-rollout", action="store_true")
    parser.add_argument("--instances", nargs="+", type=int)
    parser.add_argument("--cases", nargs="+")
    parser.add_argument("--warm-repeat", action="store_true",
                        help="Repeat both I17 tree pairs sequentially in each of 16 workers")
    args = parser.parse_args()
    if args.mode.startswith("main-") and not args.main_stage:
        parser.error("--main-stage is required for the current evaluator")
    if args.profile_wall_limit != 600 and (
        args.profile_wall_limit < 600 or not args.profile or not args.mode.startswith("main-")
    ):
        parser.error("A longer wall limit requires --profile and a current staged evaluator")
    args.out.mkdir(parents=True, exist_ok=False)
    trace = args.parity_trace
    if trace is None:
        trace = args.mode.startswith("main-") and (args.single_rollout or args.warm_repeat)
    config = dict(bundle=str(args.bundle.resolve()), out=str(args.out.resolve()),
                  mode=args.mode, profile=args.profile, parity_trace=trace,
                  trace_frames=args.trace_frames,
                  capture_batch_index=args.capture_batch_index,
                  profile_decisions=args.profile_decisions,
                  wall_limit=args.profile_wall_limit,
                  native_profile=str(args.native_profile.resolve()) if args.native_profile else None,
                  main_stage=str(args.main_stage.resolve()) if args.main_stage else None,
                  warm_repeat=args.warm_repeat)
    instances = tuple(args.instances) if args.instances else INSTANCES
    cases = tuple(args.cases) if args.cases else CASES
    jobs = [(i, (name, cases[(j + 1) % len(cases)]))
            for j, name in enumerate(cases) for i in instances]
    if args.smoke:
        jobs = [(17, ("G0_P7", "G0_P5"))]
    if args.profile_decisions:
        profile_cases = cases if args.cases else ("G1_P87", "G0_P3")
        jobs = [(instance, (case_id,)) for instance in instances for case_id in profile_cases]
    if args.priority:
        jobs = [(57, ("G1_P87",))]
    if args.warm_repeat:
        jobs = [(17, ("G0_P7", "G0_P5"))] * WORKERS
    if args.single_rollout:
        jobs = [(instance, cases[:1]) for instance, cases in jobs]
    if args.profile or len(jobs) == 1:
        run_pool(config, jobs)
    else:
        sample_pool(config, jobs)


def run_pool(config, jobs):
    with ProcessPoolExecutor(max_workers=WORKERS, mp_context=multiprocessing.get_context("spawn"),
                             max_tasks_per_child=1) as pool:
        futures = [pool.submit(lane, config, instance, cases, time.perf_counter(), lane_id)
                   for lane_id, (instance, cases) in enumerate(jobs)]
        for future in futures:
            future.result()


def sample_pool(config, jobs):
    from threading import Event, Thread
    import psutil

    stop = Event()
    parent = psutil.Process()
    start = time.perf_counter()

    def sample():
        with (Path(config["out"]) / "cpu.jsonl").open("x", encoding="utf-8") as output:
            psutil.cpu_percent()
            while not stop.wait(1):
                workers = {}
                for worker in parent.children():
                    try:
                        times = worker.cpu_times()
                        workers[worker.pid] = times.user + times.system
                    except psutil.NoSuchProcess:
                        pass
                output.write(json.dumps(dict(wall_s=time.perf_counter() - start,
                                             system_cpu_pct=psutil.cpu_percent(),
                                             worker_cpu_s=workers)) + "\n")
                output.flush()

    monitor = Thread(target=sample)
    monitor.start()
    try:
        run_pool(config, jobs)
    finally:
        stop.set()
        monitor.join()

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
