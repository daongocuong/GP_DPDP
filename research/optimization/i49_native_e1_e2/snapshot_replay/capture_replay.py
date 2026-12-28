"""Capture exact Graph.batch inputs from isolated I49 Train75 rollouts.

This process imports the pinned run copy and never opens its training ledger.
Each requested batch input and baseline output is written immediately as gzip
JSON so an interrupted long replay keeps its completed captures.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import itertools
import json
import os
import sys
import traceback
from pathlib import Path


def train_only(_e04, data_root: Path, runner):
    path = data_root / "instance_49" / "3000_1.csv"
    with path.open("rb") as stream:
        payload = b"".join(itertools.islice(stream, 2251))
    if runner.sha_bytes(payload) != runner.EXPECTED_TRAIN_PAYLOAD_SHA256:
        raise RuntimeError("Train75 source payload hash mismatch")
    rows = list(csv.DictReader(io.StringIO(payload.decode("utf-8-sig"))))
    return {"payload": payload, "orders": rows,
            "partition_orders_sha256": runner.sha_bytes(payload)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--trees-json", type=Path, required=True)
    parser.add_argument("--position", type=int, required=True)
    parser.add_argument("--groups", required=True,
                        help="comma separated one-based decision group numbers")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    targets = {int(value) for value in args.groups.split(",") if value.strip()}
    if not targets or min(targets) < 1:
        raise ValueError("groups must contain positive one-based group numbers")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "groups_requested.json").write_text(
        json.dumps(sorted(targets), indent=2) + "\n", encoding="utf-8")

    sys.path.insert(0, str(args.runtime_root.resolve()))
    import round_a_runner as runner
    runner.build_train_partition = lambda e04, data: train_only(e04, data, runner)
    runner.worker_init(args.source_root, args.data_root, args.runtime_root)
    import speed
    import f4batch

    tree_rows = json.loads(args.trees_json.read_text(encoding="utf-8"))
    task_tree = next(row for row in tree_rows if row["position"] == args.position)
    state = {"groups": 0, "captured": [], "active": None}
    output = args.output_dir
    prepare_graph = speed.prepare_graph

    class CapturedGraph:
        def __init__(self, graph):
            self.native = graph
            self.native.capture_candidates = True

        @property
        def accelerated(self):
            return self.native.accelerated

        def batch(self, *batch_args):
            context = state["active"]
            result = self.native.batch(*batch_args)
            group_number = context["group_number"] if context else None
            if group_number in targets:
                row = {
                    "schema": "gpdp-i49-graph-batch-v1",
                    "position": args.position,
                    "eval_key": task_tree["eval_key"],
                    "group_number": group_number,
                    "simulation_time": float(batch_args[0]),
                    "capacity": float(batch_args[1]),
                    "graph_batch_args": batch_args,
                    "group_context": context,
                    "graph_config_file": f"graph_config_position_{args.position:02d}.json.gz",
                    "tree_S": task_tree["S"],
                    "tree_R": task_tree["R"],
                    "baseline_result": result,
                    "baseline_candidate_records": self.native.candidate_records,
                    "baseline_accelerated_cumulative": self.native.accelerated,
                    "backend": runner._ADAPTER_STATE["native_backend"],
                }
                path = output / f"position_{args.position:02d}_group_{group_number:04d}.json.gz"
                with gzip.open(path, "wt", encoding="utf-8", compresslevel=6) as stream:
                    json.dump(row, stream, separators=(",", ":"), allow_nan=False)
                state["captured"].append(group_number)
                (output / "capture_progress.json").write_text(
                    json.dumps({"position": args.position, "groups_seen": state["groups"],
                                "captured": state["captured"]}, indent=2) + "\n",
                    encoding="utf-8")
                print(f"captured position={args.position} group={group_number} "
                      f"candidates={len(self.native.candidate_records)} "
                      f"accelerated={self.native.accelerated}", flush=True)
                if group_number == max(targets):
                    (output / "capture_summary.json").write_text(
                        json.dumps({"position": args.position,
                                    "groups_seen": group_number,
                                    "captured": sorted(state["captured"]),
                                    "missing": sorted(targets - set(state["captured"]))},
                                   indent=2) + "\n", encoding="utf-8")
                    os._exit(0)
            return result

    def graph_factory(snapshot):
        graph, index = prepare_graph(snapshot)
        if not isinstance(graph, f4batch.Graph):
            raise TypeError("Expected pinned native f4batch.Graph")
        locations = list(snapshot.view.locations)
        location_ids = [location.id for location in locations]
        private = snapshot.view.private_data
        matrix = lambda key: [0.0 if a == b else private[key][a, b]
                              for a in location_ids for b in location_ids]
        config = {
            "factory_ids": location_ids,
            "caps": [location.resource.capacity for location in locations],
            "travel": matrix("travel_times"),
            "dist": matrix("distances"),
        }
        config_path = output / f"graph_config_position_{args.position:02d}.json.gz"
        with gzip.open(config_path, "wt", encoding="utf-8", compresslevel=6) as stream:
            json.dump(config, stream, separators=(",", ":"), allow_nan=False)
        return CapturedGraph(graph), index

    speed.prepare_graph = graph_factory
    original_source = runner.core.make_candidate_source

    def tracked_source(*source_args, **source_kwargs):
        generate = original_source(*source_args, **source_kwargs)

        def tracked(snapshot, plans, group, admitted, before, stats, **options):
            group_number = state["groups"] + 1
            context = {
                "group_number": group_number,
                "simulation_time": float(snapshot.now),
                "group_order": group.order,
                "pickup_factory": group.pickup,
                "delivery_factory": group.delivery,
                "item_ids": list(group.items),
                "due_time": float(group.due),
                "admitted_items": sorted(admitted),
                "before_distance": float(before["distance"]),
                "before_waiting": float(before["waiting"]),
                "before_latest": before["latest"],
                "route_lengths": [len(plan.future) for plan in plans.values()],
            }
            state["active"] = context
            try:
                yield from generate(snapshot, plans, group, admitted, before, stats, **options)
            finally:
                state["active"] = None
                state["groups"] = group_number
        return tracked

    runner.core.make_candidate_source = tracked_source
    runner.install_worker_adapters()
    task_data = {
        "eval_key": task_tree["eval_key"], "seed_gp": 42,
        "trees": [task_tree["S"], task_tree["R"]], "architecture": "Q1p",
        "instance": 49, "partition": "train", "feature_set": "F4",
        "capture_decisions": True,
    }
    try:
        runner.worker_rollout(task_data)
    except BaseException:
        (output / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        raise
    missing = sorted(targets - set(state["captured"]))
    result = {"position": args.position, "groups_seen": state["groups"],
              "captured": sorted(state["captured"]), "missing": missing}
    (output / "capture_summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if missing:
        raise RuntimeError(f"Requested groups not captured: {missing}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
