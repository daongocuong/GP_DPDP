"""Evaluate generated, deterministic graph cases with one isolated capture build."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


COMMON = ("delta_distance_km", "delta_tardiness_seconds", "delta_waiting_seconds",
          "new_order_slack_seconds", "min_residual_capacity", "new_order_tardiness_slots",
          "delta_late_order_count", "max_admitted_tardiness_slots")
S_NAMES = ("old_push_slots", "buffer_loss_slots", "max_old_push_slots", "min_old_slack_slots",
           "mean_old_positive_slack_slots", "tight_old_fraction", "old_late_order_count",
           "max_old_tardiness_slots")
R_NAMES = ("remaining_work_slots", "finish_extension_slots", "committed_remaining_slots",
           "route_remaining_distance_km", "route_stop_count", "assigned_unfinished_order_count",
           "current_load_fraction", "new_pickup_load_fraction")
S_SCHEMA = COMMON[:5] + S_NAMES
R_SCHEMA = COMMON[:5] + R_NAMES


def postfix(tree, schema):
    if "const" in tree:
        return [(-1, float(tree["const"]))]
    if "feature" in tree:
        return [(schema.index(tree["feature"]), 0.0)]
    out = []
    for child in tree["args"]:
        out.extend(postfix(child, schema))
    out.append(({"+": -2, "-": -3, "*": -4, "/": -5}[tree["op"]], 0.0))
    return out


def evaluate(tree_code, raw, capacity, schema):
    values = list(raw)
    scaled_counts = {"delta_late_order_count", "old_late_order_count", "added_stop_count",
                     "route_stop_count", "assigned_unfinished_order_count"}
    for index, name in enumerate(schema):
        if name in ("delta_distance_km", "route_remaining_distance_km"):
            values[index] /= 10.0
        elif name in ("delta_tardiness_seconds", "delta_waiting_seconds", "new_order_slack_seconds"):
            values[index] /= 600.0
        elif name == "min_residual_capacity":
            values[index] /= capacity
        elif name in scaled_counts:
            values[index] /= 10.0
    stack = []
    for op, value in tree_code:
        if op >= 0:
            item = values[op]
        elif op == -1:
            item = value
        else:
            right = stack.pop()
            left = stack.pop()
            if op == -2:
                item = left + right
            elif op == -3:
                item = left - right
            elif op == -4:
                item = left * right
            else:
                item = left if abs(right) <= 1e-9 else left / right
        if abs(item) > 1e12:
            item = 1e12 if item > 0 else -1e12
        stack.append(item)
    return stack[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native-dir", type=Path, required=True)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--trees", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--variant", required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.native_dir.resolve()))
    import f4batch

    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    trees = json.loads(args.trees.read_text(encoding="utf-8"))
    output = []
    for case in cases:
        index = int(case["tree_position"])
        tree_pair = trees[index]
        code_s = postfix(tree_pair["S"], S_SCHEMA)
        code_r = postfix(tree_pair["R"], R_SCHEMA)
        graph = f4batch.Graph(case["caps"], case["travel"], case["dist"])
        graph.capture_candidates = True
        args_without_code = case["graph_batch_args"]
        result = graph.batch(*args_without_code[:6], code_s, *args_without_code[6:])
        winners, feasible, lifo, capacity, lows, highs, zeros, divisions, saturations = result
        captured = graph.candidate_records
        s_score_exact = all(record[5] == evaluate(code_s, record[4], case["vehicle_capacity"], S_SCHEMA)
                            for record in captured)
        r_rows = []
        for winner in winners:
            vehicle, pickup, delivery, raw, tail, distance, stops, newload, count = winner[:9]
            base_tail = case["baseline_route_tail_seconds"][vehicle]
            committed = case["committed_remaining_seconds"][vehicle]
            r_raw = list(raw[:5]) + [tail / 600.0, (tail - base_tail) / 600.0,
                                      committed / 600.0, distance, float(stops), 1.0,
                                      0.0, newload / case["vehicle_capacity"]]
            r_rows.append({"vehicle": vehicle, "pickup_index": pickup, "delivery_index": delivery,
                           "raw_r": r_raw, "score_r": evaluate(code_r, r_raw, case["vehicle_capacity"], R_SCHEMA)})
        ranked = sorted(r_rows, key=lambda row: (row["score_r"], row["vehicle"],
                                                   row["pickup_index"], row["delivery_index"]))
        output.append({
            "case_id": case["case_id"], "variant": args.variant,
            "candidate_records": captured,
            "result": [winners, feasible, lifo, capacity, lows, highs, zeros, divisions, saturations],
            "accelerated_candidates": graph.accelerated,
            "S_score_self_check": s_score_exact,
            "r_candidate_scores": r_rows,
            "r_ranked_candidates": ranked,
            "selected_insertion": ({k: ranked[0][k] for k in ("vehicle", "pickup_index", "delivery_index")}
                                   if ranked else None),
        })
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
