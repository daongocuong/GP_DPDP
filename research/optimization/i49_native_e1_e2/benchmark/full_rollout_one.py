"""Run one isolated Train75 FixedM20 tree pair with an E0 or E2-A native build.

This is a replay harness only. It reads the selected prefix of the public order
CSV, never opens the held-out suffix, and never imports the original GP ledger.
"""
from __future__ import annotations

import argparse
import csv
import ctypes
import hashlib
import io
import json
import os
import sys
import time
import traceback
from pathlib import Path


TRAIN = {17: (300, 225), 41: (2000, 1500), 49: (3000, 2250), 57: (4000, 3000)}
FLEET = {17: 20, 41: 50, 49: 100, 57: 100}
TRAIN_ITEMS = {17: 447, 41: 3271, 49: 4796, 57: 6155}


def atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".tmp-{os.getpid()}")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                         encoding="utf-8")
    os.replace(temporary, path)


def peak_working_set_mb() -> float | None:
    if sys.platform != "win32":
        return None

    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
                    ("PrivateUsage", ctypes.c_size_t)]

    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    ok = ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(counters), counters.cb)
    return round(counters.PeakWorkingSetSize / 1048576, 3) if ok else None


def read_train_prefix(e04, data_root: Path, instance: int) -> dict:
    total, count = TRAIN[instance]
    folder = data_root / f"instance_{instance}"
    orders_file, = folder.glob(f"{total}_*.csv")
    with orders_file.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        rows = []
        for row in reader:
            rows.append(row)
            if len(rows) == count:
                break
    if len(rows) != count:
        raise RuntimeError(f"Train prefix has {len(rows)} rows, expected {count}")
    ids = [str(row["order_id"]) for row in rows]
    if len(set(ids)) != count:
        raise RuntimeError("Train prefix contains duplicate original order IDs")
    releases = [e04.seconds(row["creation_time"]) for row in rows]
    if any(a > b for a, b in zip(releases, releases[1:])):
        raise RuntimeError("Physical source prefix is not in stable chronological order")
    fields = list(rows[0])
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    payload = stream.getvalue().encode("utf-8")
    items = sum(sum(int(row[k]) for k in ("q_standard", "q_small", "q_box")) for row in rows)
    fleet_file, = folder.glob("vehicle_info*.csv")
    fleet_rows = e04.dataset_rows(fleet_file, "vehicle")
    if len(fleet_rows) != FLEET[instance]:
        raise RuntimeError(f"Fleet count mismatch for I{instance}: {len(fleet_rows)}")
    return {
        "instance": instance, "partition": "train75_prefix", "orders": rows,
        "order_ids": ids, "orders_count": count, "items": items,
        "source_orders_count": total, "payload": payload, "fields": fields,
        "partition_orders_sha256": hashlib.sha256(payload).hexdigest(),
        "fleet_sha256": hashlib.sha256(fleet_file.read_bytes()).hexdigest(),
        "fleet_count": len(fleet_rows), "creation_time_min_seconds": releases[0],
        "creation_time_max_seconds": releases[-1], "boundary_tie_count": 0,
        "source_order_file": f"instance_{instance}/{orders_file.name}",
        "split_rule": f"physical source prefix first {count} rows; prefix verified chronological; held-out suffix not read",
    }


class MeteredGraph:
    def __init__(self, graph, totals):
        self._graph = graph
        self._totals = totals

    @property
    def accelerated(self):
        return self._graph.accelerated

    @property
    def force_full(self):
        return self._graph.force_full

    @force_full.setter
    def force_full(self, value):
        self._graph.force_full = value

    def batch(self, *args, **kwargs):
        before = int(self._graph.accelerated)
        result = self._graph.batch(*args, **kwargs)
        accelerated = int(self._graph.accelerated) - before
        feasible = int(result[1])
        self._totals["batch_calls"] += 1
        self._totals["feasible_candidates"] += feasible
        self._totals["accelerated_candidates"] += accelerated
        return result

    def __getattr__(self, name):
        return getattr(self._graph, name)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-runtime", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--instance", type=int, choices=TRAIN, required=True)
    parser.add_argument("--position", type=int, required=True)
    parser.add_argument("--trees-json", type=Path, required=True)
    parser.add_argument("--population-csv", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--variant", choices=("E0", "E2A"), required=True)
    args = parser.parse_args()
    started = time.perf_counter()
    cpu_started = time.process_time()
    output_path = args.output.resolve()
    trees_path = args.trees_json.resolve()
    population_path = args.population_csv.resolve()
    source_root = args.source_root.resolve()
    data_root = args.data_root.resolve()
    row = {"status": "RUNNING", "variant": args.variant, "instance": args.instance,
           "position": args.position, "pid": os.getpid(), "started_unix": time.time()}
    atomic_json(output_path, row)
    try:
        runtime = args.build_runtime.resolve()
        os.chdir(runtime)
        sys.path.insert(0, str(runtime))
        row["stage"] = "importing_runtime"
        atomic_json(output_path, row)
        import round_a_runner as runner
        import e04_support as e04
        import extra_guard

        total, train_count = TRAIN[args.instance]
        runner.INSTANCE = args.instance
        runner.TRAIN_ORDER_COUNT = train_count
        runner.TOTAL_SOURCE_ORDERS = total
        runner.EXPECTED_TRAIN_ITEMS = TRAIN_ITEMS[args.instance]
        runner.FLEET_COUNT = FLEET[args.instance]
        runner.DISTANCE_DIVISOR = FLEET[args.instance]
        runner.build_train_partition = lambda mod, root: read_train_prefix(mod, Path(root), args.instance)

        # setup_runtime first installs the regular adapter. Reinstall it after
        # replacing only the event-loop wall check, so the GP and simulator
        # behavior remain the pinned implementation with an unbounded wall cap.
        setup_runtime = runner.setup_runtime
        def setup_without_wall_cap(source_root, data_root, out):
            partition = setup_runtime(source_root, data_root, out)
            original_step = e04.runner.step_simulation_event
            def unbounded_step(model, process_start, _wall_seconds, simulation_horizon):
                return original_step(model, process_start, float("inf"), simulation_horizon)
            e04.runner.step_simulation_event = unbounded_step
            runner.install_worker_adapters()
            return partition
        runner.setup_runtime = setup_without_wall_cap
        # The experiment guard also installs a per-decision deadline. Disable
        # that wrapper so a long Graph.batch is not turned into a timeout.
        extra_guard.bind = lambda _runner: None
        row["stage"] = "initializing_worker"
        atomic_json(output_path, row)
        runner.worker_init(source_root, data_root, runtime)

        import speed
        path_totals = {"batch_calls": 0, "feasible_candidates": 0, "accelerated_candidates": 0}
        prepare_graph = speed.prepare_graph
        def metered_prepare_graph(snapshot):
            graph, index = prepare_graph(snapshot)
            return MeteredGraph(graph, path_totals), index
        speed.prepare_graph = metered_prepare_graph
        row["stage"] = "running_rollout"
        atomic_json(output_path, row)

        with population_path.open("r", newline="", encoding="utf-8") as stream:
            population = list(csv.DictReader(stream))
        member = next(r for r in population if int(r["position"]) == args.position)
        trees = json.loads(trees_path.read_text(encoding="utf-8"))[args.position]
        if int(trees.get("position", -1)) != args.position or trees.get("pair_hash") != member["pair_hash"]:
            raise RuntimeError("Population tree JSON and G0 CSV do not identify the same ordered pair")
        pair_hash = member["pair_hash"]
        eval_key = hashlib.sha256(f"I{args.instance}:F4:seed42:G0:p{args.position}:{pair_hash}".encode()).hexdigest()
        task = {"eval_key": eval_key, "seed_gp": 42, "architecture": "Q1p",
                "trees": [trees["S"], trees["R"]], "instance": args.instance,
                "partition": "train", "feature_set": "F4", "capture_decisions": True}

        model_holder = {}
        original_model = e04.runner.RunModel
        def capture_model(*positional, **keywords):
            model = original_model(*positional, **keywords)
            model_holder["model"] = model
            return model
        e04.runner.RunModel = capture_model
        try:
            result = runner.worker_rollout(task)
        finally:
            e04.runner.RunModel = original_model
        if "model" not in model_holder:
            raise RuntimeError("RunModel instance was not captured")
        result.update({
            "status": "PASS", "variant": args.variant, "instance": args.instance,
            "position": args.position, "pair_hash": pair_hash, "eval_key": eval_key,
            "simulated_finish_seconds": float(model_holder["model"].env.now),
            "process_cpu_seconds": time.process_time() - cpu_started,
            "parent_wall_seconds": time.perf_counter() - started,
            "peak_working_set_mb": peak_working_set_mb(),
            "graph_batch_calls": path_totals["batch_calls"],
            "feasible_candidate_forecasts": path_totals["feasible_candidates"],
            "accelerated_candidate_forecasts": path_totals["accelerated_candidates"],
            "general_candidate_forecasts": path_totals["feasible_candidates"] - path_totals["accelerated_candidates"],
            "segment_ratio": (path_totals["accelerated_candidates"] / path_totals["feasible_candidates"]
                              if path_totals["feasible_candidates"] else None),
            "partition_orders_sha256": runner._TRAIN_PARTITION["partition_orders_sha256"],
            "workers": 1, "benchmark_worker_pool_limit": 16,
        })
        diagnostics = result.get("feature_diagnostics", {})
        result["seq_evaluations"] = int(diagnostics.get("sequencing_evaluations", result.get("seq_evaluations", 0)))
        result["routing_evaluations"] = int(diagnostics.get("routing_evaluations", result.get("routing_evaluations", 0)))
        atomic_json(output_path, result)
        return 0
    except BaseException as exc:
        row.update({"status": "INCOMPLETE", "error_type": type(exc).__name__, "error": str(exc),
                    "traceback": traceback.format_exc(), "parent_wall_seconds": time.perf_counter() - started,
                    "process_cpu_seconds": time.process_time() - cpu_started,
                    "peak_working_set_mb": peak_working_set_mb()})
        atomic_json(output_path, row)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
