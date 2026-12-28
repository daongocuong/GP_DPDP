"""Fixed-seed E0/E2-A Graph.batch differential matrix for port-independence edges."""
from __future__ import annotations

import argparse
import csv
import gzip
import heapq
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path


def case_build(case_id, seed, n, m, caps, p_factory, d_factory, route_len,
               route_mode, now=3000.0, active_modes=None):
    rng = random.Random(seed)
    active_modes = active_modes or {}
    travel = []
    dist = []
    for i in range(m):
        for j in range(m):
            value = 0 if i == j else 60 * (1 + rng.randrange(1, 5))
            travel.append(float(value))
            dist.append(float(value / 60.0))
    nodes = []
    starts = []
    routes = []
    route_locs_by_vehicle = []
    origins = []
    for vehicle in range(n):
        origin = int(route_mode.get("origin", 0)) if isinstance(route_mode, dict) else 0
        if route_mode == "random":
            origin = rng.randrange(m)
        mode = active_modes.get(vehicle, 3)
        current_index = -1
        current_loc = None
        if mode in (1, 2):
            current_loc = int(active_modes.get(f"loc{vehicle}", p_factory))
            current_index = len(nodes)
            nodes.append((current_loc, 0.0, 0.0, []))
            arrival = now - (1600.0 if mode == 1 else 200.0)
            service_start = now - 900.0 if mode == 1 else 0.0
            origin = current_loc
            starts.append((mode, current_index, arrival, service_start, now,
                           origin, 0.0, 0.0, 0.0, 0))
        else:
            locked = 1 if mode == 4 else 0
            starts.append((mode, -1, 0.0, 0.0, now, origin, 0.0, 0.0, 0.0, locked))
        if route_mode == "random":
            locs = [rng.randrange(m) for _ in range(route_len + rng.randrange(0, 5))]
        elif route_mode == "same_factory":
            locs = [p_factory] * (route_len // 2) + [d_factory] * (route_len - route_len // 2)
        elif route_mode == "repeated":
            between = (p_factory + 2) % m
            pattern = [p_factory, between, d_factory, between]
            locs = (pattern * ((route_len + 3) // 4))[:route_len]
        elif route_mode == "contended":
            locs = [int(route_mode.get("first", 0))] if isinstance(route_mode, dict) else [0]
            locs.extend([p_factory, d_factory] * ((route_len + 1) // 2))
            locs = locs[:route_len]
        else:
            locs = [p_factory, (p_factory + 2) % m, d_factory, (d_factory + 2) % m]
            locs = (locs * ((route_len + 3) // 4))[:route_len]
        route = []
        for loc in locs:
            route.append(len(nodes))
            nodes.append((int(loc), 0.0, 0.0, []))
        routes.append(route)
        route_locs_by_vehicle.append(locs)
        origins.append(origin)

    pk = len(nodes)
    nodes.append((p_factory, 0.0, 1.0, []))
    dl = len(nodes)
    nodes.append((d_factory, 1.0, 0.0, [0]))

    # Match f4batch's FIFO event keys and per-factory first-min port selection.
    ports = [[now] * int(caps[factory]) for factory in range(m)]
    queue = []
    serial = 0
    waiting = 0.0
    vehicle_leaves = [[] for _ in range(n)]

    def enqueue(vehicle, index, arrival):
        nonlocal serial
        serial += 1
        heapq.heappush(queue, (max(now, arrival), arrival, serial, vehicle, index))

    for vehicle in range(n):
        mode = starts[vehicle][0]
        if mode == 1:
            _, idx, arrival, service_start, _, _, *_ = starts[vehicle]
            factory = nodes[idx][0]
            waiting += service_start - arrival
            choices = ports[factory]
            available = next((i for i, leave in enumerate(choices) if leave == now), None)
            if available is None:
                raise ValueError("synthetic active service count exceeds port capacity")
            leave = service_start + 1800.0
            choices[available] = leave
            vehicle_leaves[vehicle].append((arrival, service_start, leave))
            if routes[vehicle]:
                next_loc = nodes[routes[vehicle][0]][0]
                enqueue(vehicle, 0, leave + travel[factory * m + next_loc])
    for vehicle in range(n):
        mode, current, arrival, _start, depart, _origin, *_ = starts[vehicle]
        if mode == 2:
            enqueue(vehicle, -1, arrival)
        elif mode > 2 and routes[vehicle]:
            loc = origins[vehicle]
            next_loc = nodes[routes[vehicle][0]][0]
            enqueue(vehicle, 0, depart + travel[loc * m + next_loc])

    while queue:
        _, arrival, _, vehicle, index = heapq.heappop(queue)
        mode = starts[vehicle][0]
        if index == -1:
            node_index = starts[vehicle][1]
            next_index = 0
        else:
            node_index = routes[vehicle][index]
            next_index = index + 1
        factory = nodes[node_index][0]
        available_index = min(range(len(ports[factory])), key=lambda i: ports[factory][i])
        service_start = max(arrival, ports[factory][available_index])
        waiting += service_start - arrival
        leave = service_start + 1800.0
        ports[factory][available_index] = leave
        vehicle_leaves[vehicle].append((arrival, service_start, leave))
        if next_index < len(routes[vehicle]):
            next_loc = nodes[routes[vehicle][next_index]][0]
            enqueue(vehicle, next_index, leave + travel[factory * m + next_loc])

    before_distance = 0.0
    for vehicle, route in enumerate(routes):
        loc = origins[vehicle]
        for node_index in route:
            next_loc = nodes[node_index][0]
            before_distance += dist[loc * m + next_loc]
            loc = next_loc
    route_tail = []
    committed = []
    for vehicle in range(n):
        leaves = vehicle_leaves[vehicle]
        route_tail.append(max(0.0, leaves[-1][2] - now) if leaves else 0.0)
        mode = starts[vehicle][0]
        if mode in (1, 2):
            committed.append(max(0.0, leaves[0][2] - now))
        elif mode == 4 and leaves:
            committed.append(max(0.0, leaves[0][2] - now))
        else:
            committed.append(0.0)
    graph_args = [now, 10.0, nodes, starts, routes, [[10000000.0, -1.0, -1.0, 0.0]],
                  before_distance, waiting, pk, dl]
    return {
        "case_id": case_id, "seed": seed, "caps": caps, "travel": travel, "dist": dist,
        "vehicle_capacity": 10.0, "graph_batch_args": graph_args,
        "baseline_route_tail_seconds": route_tail,
        "committed_remaining_seconds": committed,
        "metadata": {"vehicles": n, "ports_pickup": caps[p_factory], "ports_delivery": caps[d_factory],
                     "pickup_factory": p_factory, "delivery_factory": d_factory,
                     "same_factory": p_factory == d_factory, "baseline_wait_seconds": waiting,
                     "base_distance": before_distance, "route_lengths": [len(x) for x in routes]},
    }


def build_cases():
    cases = []
    cases.append(case_build("repeated_visits_distinct_count", 101, 2, 3, [2, 2, 3], 0, 1, 24,
                            "repeated"))
    cases.append(case_build("vehicles_less_than_ports", 102, 2, 3, [3, 3, 3], 0, 1, 24,
                            "repeated"))
    cases.append(case_build("vehicles_equal_ports", 103, 2, 3, [2, 2, 3], 0, 1, 24,
                            "repeated"))
    cases.append(case_build("vehicles_more_than_ports", 104, 3, 3, [2, 2, 3], 0, 1, 24,
                            "repeated"))
    cases.append(case_build("simultaneous_arrivals", 105, 2, 3, [1, 2, 2], 1, 2, 24,
                            "normal"))
    active = {0: 1, 1: 2, "loc0": 0, "loc1": 0}
    cases.append(case_build("active_service_and_waiting_vehicle", 106, 2, 3, [1, 2, 2], 1, 2, 25,
                            "repeated", active_modes=active))
    cases.append(case_build("insertion_changes_factory_order", 107, 2, 4, [2, 2, 2, 2], 0, 1, 28,
                            "repeated"))
    cases.append(case_build("cross_vehicle_real_port_contention", 108, 3, 3, [1, 2, 2], 1, 2, 26,
                            "contended"))
    cases.append(case_build("same_factory_pickup_delivery_guard", 109, 2, 3, [2, 2, 2], 1, 1, 24,
                            "same_factory"))
    cases.append(case_build("short_route_guard", 110, 2, 3, [2, 2, 2], 0, 1, 23,
                            "repeated"))
    rng = random.Random(20261228)
    for index in range(64):
        m = rng.randint(3, 5)
        n = rng.randint(1, 4)
        caps = [rng.randint(1, 4) for _ in range(m)]
        modes = {}
        active_counts = {}
        for vehicle in range(n):
            mode = rng.choices((1, 2, 3, 4), weights=(1, 2, 6, 1))[0]
            modes[vehicle] = mode
            if mode in (1, 2):
                loc = rng.randrange(m)
                modes[f"loc{vehicle}"] = loc
                if mode == 1:
                    active_counts[loc] = active_counts.get(loc, 0) + 1
        for loc, count in active_counts.items():
            caps[loc] = max(caps[loc], count)
        p = rng.randrange(m)
        d = rng.randrange(m)
        seed = 4000 + index
        case = case_build(f"random_{index:02d}", seed, n, m, caps, p, d,
                          rng.randint(24, 31), "random", active_modes=modes)
        case["tree_position"] = (0, 12, 17, 28, 38, 41, 42, 54, 86, 87)[index % 10]
        cases.append(case)
    for index, case in enumerate(cases[:10]):
        case["tree_position"] = (12, 38, 41, 42, 86, 17, 54, 87, 28, 0)[index]
    return cases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--e0-native-dir", type=Path, required=True)
    parser.add_argument("--e2a-native-dir", type=Path, required=True)
    parser.add_argument("--trees-json", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    cases = build_cases()
    cases_path = args.output_dir / "differential_cases.json"
    cases_path.write_text(json.dumps(cases, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    worker = Path(__file__).with_name("native_diff_worker.py")
    outputs = {}
    with tempfile.TemporaryDirectory(prefix="e2a_native_diff_") as temp_name:
        temp = Path(temp_name)
        for variant, native_dir in (("E0", args.e0_native_dir), ("E2A", args.e2a_native_dir)):
            path = temp / f"{variant}.json"
            command = [sys.executable, "-B", str(worker), "--native-dir", str(native_dir),
                       "--cases", str(cases_path), "--trees", str(args.trees_json),
                       "--output", str(path), "--variant", variant]
            subprocess.run(command, check=True)
            outputs[variant] = json.loads(path.read_text(encoding="utf-8"))
        for variant in ("E0", "E2A"):
            destination = args.output_dir / f"native_results_{variant}.json.gz"
            with gzip.open(destination, "wt", encoding="utf-8") as stream:
                json.dump(outputs[variant], stream, separators=(",", ":"), allow_nan=False)

    e0 = {row["case_id"]: row for row in outputs["E0"]}
    e2 = {row["case_id"]: row for row in outputs["E2A"]}
    rows = []
    for case in cases:
        left, right = e0[case["case_id"]], e2[case["case_id"]]
        records0, records2 = left["candidate_records"], right["candidate_records"]
        candidates_exact = len(records0) == len(records2) and all(
            a[:3] == b[:3] and a[4:] == b[4:] for a, b in zip(records0, records2))
        result_exact = left["result"] == right["result"]
        r_exact = left["r_candidate_scores"] == right["r_candidate_scores"]
        rank_exact = left["r_ranked_candidates"] == right["r_ranked_candidates"]
        insertion_exact = left["selected_insertion"] == right["selected_insertion"]
        s_score_exact = left["S_score_self_check"] and right["S_score_self_check"]
        recovered = right["accelerated_candidates"] - left["accelerated_candidates"]
        passed = candidates_exact and result_exact and r_exact and rank_exact and insertion_exact and s_score_exact
        if not passed and not (args.output_dir / "first_mismatch.json").exists():
            (args.output_dir / "first_mismatch.json").write_text(json.dumps(
                {"case": case, "E0": left, "E2A": right}, indent=2, allow_nan=False) + "\n",
                encoding="utf-8")
        rows.append({"case_id": case["case_id"], **case["metadata"],
                     "E0_candidates": len(records0), "E2A_candidates": len(records2),
                     "E0_accelerated": left["accelerated_candidates"],
                     "E2A_accelerated": right["accelerated_candidates"],
                     "accelerated_restored": recovered,
                     "S_score_self_check": s_score_exact,
                     "candidate_features_S_exact": candidates_exact,
                     "group_result_exact": result_exact, "R_scores_exact": r_exact,
                     "R_ranking_exact": rank_exact, "selected_insertion_exact": insertion_exact,
                     "selected_insertion": json.dumps(right["selected_insertion"], separators=(",", ":")),
                     "status": "PASS" if passed else "FAIL"})
    fields = list(rows[0])
    with (args.output_dir / "differential_summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summary = {"schema": "gpdp-e2a-differential-validation-v1", "fixed_random_seed": 20261228,
               "total_cases": len(rows), "passed": sum(row["status"] == "PASS" for row in rows),
               "failed": sum(row["status"] != "PASS" for row in rows),
               "accelerated_candidates_restored": sum(max(0, int(row["accelerated_restored"])) for row in rows),
               "cases": rows}
    (args.output_dir / "differential_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("total_cases", "passed", "failed",
                                               "accelerated_candidates_restored")}, separators=(",", ":")))
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
