"""Run one saved F4/G0 tree pair with the release F4_BLOCKING build."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
import time
import traceback
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
PRIOR_BENCHMARK = ROOT / "research/optimization/i49_native_e1_e2/benchmark"
sys.path.insert(0, str(PRIOR_BENCHMARK))
import full_rollout_one as common


def atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".tmp-{os.getpid()}")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False,
                                    allow_nan=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def tree_sha256(tree: dict) -> str:
    payload = json.dumps(tree, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class TimedGraph:
    """Release-build wrapper measuring only Graph.batch wall time and path counts."""

    def __init__(self, graph, totals: dict, progress_path: Path, position: int):
        self._graph = graph
        self._totals = totals
        self._progress_path = progress_path
        self._position = position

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
        accelerated_before = int(self._graph.accelerated)
        started = time.perf_counter()
        result = self._graph.batch(*args, **kwargs)
        seconds = time.perf_counter() - started
        feasible, lifo, capacity = (int(result[1]), int(result[2]), int(result[3]))
        accelerated = int(self._graph.accelerated) - accelerated_before
        self._totals["graph_batch_calls"] += 1
        self._totals["native_time_seconds"] += seconds
        self._totals["feasible_candidates"] += feasible
        self._totals["lifo_rejected"] += lifo
        self._totals["capacity_rejected"] += capacity
        self._totals["examined_candidates"] += feasible + lifo + capacity
        self._totals["accelerated_candidates"] += accelerated
        self._totals["last_batch_seconds"] = seconds
        self._totals["last_simulation_time_seconds"] = float(args[0]) if args else None
        now = time.monotonic()
        if now - self._totals["last_progress_monotonic"] >= 10.0:
            self._totals["last_progress_monotonic"] = now
            atomic_json(self._progress_path, {
                "status": "RUNNING", "position": self._position,
                "pid": os.getpid(), "completed_batches": self._totals["graph_batch_calls"],
                "last_simulation_time_seconds": self._totals["last_simulation_time_seconds"],
                "native_time_seconds": self._totals["native_time_seconds"],
                "feasible_candidates": self._totals["feasible_candidates"],
                "examined_candidates": self._totals["examined_candidates"],
                "accelerated_candidates": self._totals["accelerated_candidates"],
                "last_batch_seconds": seconds,
                "elapsed_process_seconds": time.perf_counter() - self._totals["process_start"],
                "process_cpu_seconds": time.process_time() - self._totals["process_cpu_start"],
                "peak_working_set_mb": common.peak_working_set_mb(),
                "updated_unix": time.time(),
            })
        return result

    def __getattr__(self, name):
        return getattr(self._graph, name)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-runtime", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--instance", type=int, choices=tuple(common.TRAIN), default=49)
    parser.add_argument("--position", type=int, required=True)
    parser.add_argument("--expected-train75-hash")
    parser.add_argument("--trees-json", type=Path, required=True)
    parser.add_argument("--population-csv", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--progress", type=Path, required=True)
    args = parser.parse_args()
    runtime = args.build_runtime.resolve()
    source_root = args.source_root.resolve()
    data_root = args.data_root.resolve()
    trees_path = args.trees_json.resolve()
    population_path = args.population_csv.resolve()
    output_path = args.output.resolve()
    progress_path = args.progress.resolve()
    instance = args.instance
    process_start = time.perf_counter()
    process_cpu_start = time.process_time()
    row = {"status": "RUNNING", "variant": "F4_BLOCKING", "instance": instance,
           "position": args.position, "pid": os.getpid(), "started_unix": time.time(),
           "completed_batches": 0, "fitness_assigned": False}
    atomic_json(output_path, row)
    atomic_json(progress_path, row)
    totals = {"graph_batch_calls": 0, "native_time_seconds": 0.0,
              "feasible_candidates": 0, "lifo_rejected": 0,
              "capacity_rejected": 0, "examined_candidates": 0,
              "accelerated_candidates": 0, "last_batch_seconds": None,
              "last_simulation_time_seconds": None,
              "last_progress_monotonic": time.monotonic(),
              "process_start": process_start, "process_cpu_start": process_cpu_start}
    try:
        if runtime != Path(__file__).resolve().parents[4] / "dvrpsim":
            raise RuntimeError("release runtime must be the isolated branch dvrpsim directory")
        os.chdir(runtime)
        sys.path.insert(0, str(runtime))
        import round_a_runner as runner
        import e04_support as e04
        import extra_guard

        total_source_orders, train_orders = common.TRAIN[instance]
        runner.INSTANCE = instance
        runner.TRAIN_ORDER_COUNT = train_orders
        runner.TOTAL_SOURCE_ORDERS = total_source_orders
        runner.EXPECTED_TRAIN_ITEMS = common.TRAIN_ITEMS[instance]
        runner.FLEET_COUNT = common.FLEET[instance]
        runner.DISTANCE_DIVISOR = common.FLEET[instance]
        runner.build_train_partition = (
            lambda module, root: common.read_train_prefix(module, Path(root), instance)
        )

        # The external supervisor enforces the 7,200 s rollout timeout. The
        # pinned simulator's local step wall cap is disabled for this replay.
        setup_runtime = runner.setup_runtime

        def setup_without_wall_cap(pinned_source, benchmark_data, output_root):
            partition = setup_runtime(pinned_source, benchmark_data, output_root)
            original_step = e04.runner.step_simulation_event

            def unbounded_step(model, process_start_time, _wall_seconds, simulation_horizon):
                return original_step(model, process_start_time, float("inf"), simulation_horizon)

            e04.runner.step_simulation_event = unbounded_step
            runner.install_worker_adapters()
            return partition

        runner.setup_runtime = setup_without_wall_cap
        extra_guard.bind = lambda _runner: None
        runner.worker_init(source_root, data_root, runtime)
        actual_partition = runner._TRAIN_PARTITION
        expected_partition = (train_orders, common.TRAIN_ITEMS[instance], common.FLEET[instance])
        if (actual_partition["orders_count"], actual_partition["items"],
                actual_partition["fleet_count"]) != expected_partition:
            raise RuntimeError(
                f"I{instance} Train75 partition mismatch: got "
                f"{actual_partition['orders_count']} orders/{actual_partition['items']} items/"
                f"{actual_partition['fleet_count']} vehicles, expected "
                f"{expected_partition[0]}/{expected_partition[1]}/{expected_partition[2]}"
            )
        expected_hash = args.expected_train75_hash
        if expected_hash is None and instance == 49:
            expected_hash = "4e44efad92718d080146e4464695c8b5999f3905b82911e8c4e633ba0d0baefc"
        if expected_hash and actual_partition["partition_orders_sha256"] != expected_hash:
            raise RuntimeError(f"I{instance} Train75 source prefix hash mismatch")

        import speed
        prepare_graph = speed.prepare_graph

        def timed_prepare_graph(snapshot):
            graph, index = prepare_graph(snapshot)
            return TimedGraph(graph, totals, progress_path, args.position), index

        speed.prepare_graph = timed_prepare_graph

        with population_path.open("r", encoding="utf-8-sig", newline="") as stream:
            population = {int(member["position"]): member for member in csv.DictReader(stream)}
        with trees_path.open("r", encoding="utf-8-sig") as stream:
            trees = json.load(stream)
        member = population[args.position]
        tree = trees[args.position]
        if tree.get("position") != args.position or tree.get("pair_hash") != member["pair_hash"]:
            raise RuntimeError("saved position and ordered pair hash do not match")
        if tree.get("eval_key") != member["eval_key"]:
            raise RuntimeError("saved original eval_key does not match G0 population row")
        expected_tree_hashes = [tree_sha256(tree["S"]), tree_sha256(tree["R"])]
        replay_eval_key = hashlib.sha256(
            f"I{instance}:F4:seed42:G0:p{args.position}:{member['pair_hash']}".encode("utf-8")
        ).hexdigest()
        task = {"eval_key": replay_eval_key, "seed_gp": 42, "architecture": "Q1p",
                "trees": [tree["S"], tree["R"]], "instance": instance,
                "partition": "train", "feature_set": "F4", "capture_decisions": True}

        model_holder = {}
        original_model = e04.runner.RunModel

        def capture_model(*positional, **keywords):
            model = original_model(*positional, **keywords)
            model_holder["model"] = model
            return model

        e04.runner.RunModel = capture_model
        rollout_wall_start = time.perf_counter()
        rollout_cpu_start = time.process_time()
        try:
            result = runner.worker_rollout(task)
        finally:
            e04.runner.RunModel = original_model
        rollout_wall_seconds = time.perf_counter() - rollout_wall_start
        rollout_cpu_seconds = time.process_time() - rollout_cpu_start
        if "model" not in model_holder:
            raise RuntimeError("RunModel instance was not captured")
        if result.get("audit_status") != "PASS":
            raise RuntimeError("rollout did not pass the independent audit")
        if (int(result.get("orders", -1)), int(result.get("items", -1)),
                int(result.get("instance", -1)), int(result.get("simulator_seed", -1))) != (
                train_orders, common.TRAIN_ITEMS[instance], instance, 0):
            raise RuntimeError(
                f"completed rollout did not evaluate exact I{instance} Train75 with simulator seed 0"
            )
        if result.get("tree_hashes_ordered") != expected_tree_hashes:
            raise RuntimeError("evaluated S/R tree hashes differ from the saved priority case")

        diagnostics = result.get("feature_diagnostics", {})
        candidate_count = int(diagnostics.get("candidate_count", result.get("seq_evaluations", 0)))
        feasible = totals["feasible_candidates"]
        completed = {
            **result,
            "status": "PASS", "variant": "F4_BLOCKING", "instance": instance,
            "position": args.position,
            "original_eval_key": member["eval_key"], "eval_key": replay_eval_key,
            "pair_hash": member["pair_hash"], "tree_hashes_ordered": expected_tree_hashes,
            "runtime_seconds": float(result.get("elapsed_seconds", rollout_wall_seconds)),
            "rollout_wall_seconds": rollout_wall_seconds,
            "process_wall_seconds": time.perf_counter() - process_start,
            "rollout_cpu_seconds": rollout_cpu_seconds,
            "process_cpu_seconds": time.process_time() - process_cpu_start,
            "peak_working_set_mb": common.peak_working_set_mb(),
            "graph_batch_calls": totals["graph_batch_calls"],
            "native_time_seconds": totals["native_time_seconds"],
            "candidate_count": candidate_count,
            "sequencing_evaluations": int(diagnostics.get("sequencing_evaluations", 0)),
            "examined_candidates": totals["examined_candidates"],
            "feasible_candidates": feasible,
            "lifo_rejected": totals["lifo_rejected"],
            "capacity_rejected": totals["capacity_rejected"],
            "accelerated_candidates": totals["accelerated_candidates"],
            "general_candidates": feasible - totals["accelerated_candidates"],
            "accelerated_ratio": (totals["accelerated_candidates"] / feasible if feasible else None),
            "simulated_finish_seconds": float(model_holder["model"].env.now),
            "partition_orders_sha256": runner._TRAIN_PARTITION["partition_orders_sha256"],
            "workers": 1, "benchmark_worker_pool_limit": 12,
            "fitness_assigned": True,
        }
        atomic_json(output_path, completed)
        atomic_json(progress_path, {"status": "PASS", "position": args.position,
                                    "completed_batches": totals["graph_batch_calls"],
                                    "candidate_count": candidate_count,
                                    "native_time_seconds": totals["native_time_seconds"],
                                    "process_cpu_seconds": completed["process_cpu_seconds"],
                                    "rollout_cpu_seconds": completed["rollout_cpu_seconds"],
                                    "peak_working_set_mb": completed["peak_working_set_mb"],
                                    "finished_unix": time.time()})
        print(json.dumps({"status": "PASS", "position": args.position,
                          "runtime_seconds": completed["runtime_seconds"],
                          "graph_batch_calls": completed["graph_batch_calls"],
                          "candidate_count": candidate_count,
                          "accelerated_ratio": completed["accelerated_ratio"],
                          "audit_status": completed["audit_status"]}, separators=(",", ":")), flush=True)
        return 0
    except BaseException as exc:
        row.update({"status": "INCOMPLETE", "fitness_assigned": False,
                    "error_type": type(exc).__name__, "error": str(exc),
                    "traceback": traceback.format_exc(),
                    "completed_batches": totals["graph_batch_calls"],
                    "native_time_seconds": totals["native_time_seconds"],
                    "examined_candidates": totals["examined_candidates"],
                    "feasible_candidates": totals["feasible_candidates"],
                    "accelerated_candidates": totals["accelerated_candidates"],
                    "process_wall_seconds": time.perf_counter() - process_start,
                    "process_cpu_seconds": time.process_time() - process_cpu_start,
                    "peak_working_set_mb": common.peak_working_set_mb(),
                    "finished_unix": time.time()})
        atomic_json(output_path, row)
        atomic_json(progress_path, row)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
