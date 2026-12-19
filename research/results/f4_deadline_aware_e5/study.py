"""Run E5 once for each of the 50 frozen F4 r04/Adaptive champions."""
import csv
import hashlib
import json
import os
import statistics
import subprocess
import sys
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUT = Path(os.environ.get("GP_DPDP_RESEARCH_ROOT", r"D:\LA\GP_DPDP\research\results"))
TRAIN = Path(os.environ.get("GP_DPDP_TRAINING_ROOT", r"D:\LA\experiments\training"))
ADAPT = INPUT / "f4_adaptive_multi_scenario"
FAIL = INPUT / "f4_order_failure_analysis"
E4 = ROOT.parent / "f4_deadline_aware_selection"
EVIDENCE = INPUT / "f4_routing_feature_ablation" / "evidence.zip"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def save_csv(path, rows):
    if not rows:
        raise ValueError(f"No rows for {path.name}")
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def run(task):
    pair, method, baseline, old = task
    case = pair["r04_run_id"]
    raw = subprocess.check_output([sys.executable, "-B", str(ROOT / "replay.py"), method, case], text=True)
    trace = json.loads(raw)
    result = trace["result"]
    for key in ("hash_s", "hash_r", "orders_sha256", "initial_locations_sha256", "simulator_seed", "audit"):
        expected = baseline.get(key, 0 if key == "simulator_seed" else None)
        if result[key] != expected:
            raise AssertionError((method, case, key, result[key], expected))
    if result["simulator_seed"] != 0 or result["audit"] != "PASS":
        raise AssertionError((method, case, result["simulator_seed"], result["audit"]))
    meta = dict(instance=pair["instance"], seed=pair["seed"], method=method, variant="E5")
    groups = {}
    for event in trace["decisions"]:
        for group in event["chosen"]:
            for item in group["items"]:
                if item in groups:
                    raise AssertionError((method, case, "duplicate assigned item", item))
                groups[item] = dict(time=event["time"], vehicle=group["vehicle"])
    original = defaultdict(list)
    for item, spec in trace["items"].items():
        vehicle, arrival = trace["delivery"][item]
        if groups[item]["vehicle"] != vehicle:
            raise AssertionError((method, case, "vehicle changed after insertion", item))
        original[spec["order"]].append((item, vehicle, D(arrival), D(groups[item]["time"])))
    if set(original) != set(old):
        raise AssertionError((method, case, "original-order set differs"))
    orders = []
    for order, events in sorted(original.items()):
        deadline = D(trace["deadlines"][order])
        if deadline != D(old[order]["deadline_s"]):
            raise AssertionError((method, case, "deadline changed", order))
        arrival = max(event[2] for event in events)
        delay = max(D(0), arrival - deadline)
        previous = D(old[order]["delay_s"])
        status = ("new_late" if not previous else "persistent") if delay else ("resolved" if previous else "on_time_both")
        orders.append(dict(**meta, order_id=order, deadline_s=str(deadline), arrival_s=str(arrival),
                           delay_s=str(delay), e0_delay_s=str(previous), delta_delay_s=str(delay - previous),
                           status=status, items=json.dumps(events, default=str)))
    late = sum(D(row["delay_s"]) > 0 for row in orders)
    delay_sum = sum(D(row["delay_s"]) for row in orders)
    if late != int(result["late_original_orders"]):
        raise AssertionError((method, case, "late count mismatch", late, result["late_original_orders"]))
    if delay_sum != D(result["delay_seconds"]):
        raise AssertionError((method, case, "delay total mismatch", delay_sum, result["delay_seconds"]))
    if abs(D(result["J"]) - (D(result["distance_score"]) + D(result["delay_score"]))) > D("1e-10"):
        raise AssertionError((method, case, "J formula mismatch"))
    metrics = dict(**meta, J=result["J"], late=late, delay_s=result["delay_seconds"],
                   km=result["distance_km"], seconds=result["elapsed_seconds"],
                   new_late=sum(row["status"] == "new_late" for row in orders),
                   resolved=sum(row["status"] == "resolved" for row in orders),
                   delta_J=str(D(result["J"]) - D(baseline["J"])), audit=result["audit"],
                   simulator_seed=result["simulator_seed"], hash_s=result["hash_s"], hash_r=result["hash_r"],
                   orders_sha256=result["orders_sha256"], initial_locations_sha256=result["initial_locations_sha256"],
                   **trace["parity"])
    for key in ("items", "delivery", "deadlines"):
        del trace[key]
    return metrics, orders, dict(**meta, **trace)


def add_summary(name, variant, rows):
    js = [D(r["J"]) for r in rows]
    deltas = [D(r["delta_J"]) for r in rows]
    return dict(group=name, variant=variant, n=len(rows), mean_J=str(statistics.mean(js)),
                median_J=str(statistics.median(js)), std_J=str(statistics.stdev(js)) if len(js) > 1 else "0",
                worst_J=str(max(js)), late_orders=sum(int(r["late"]) for r in rows),
                total_delay_s=str(sum(D(r["delay_s"]) for r in rows)),
                total_km=str(sum(D(r["km"]) for r in rows)),
                zero_delay=sum(int(r["late"]) == 0 for r in rows),
                J_better_vs_E0=sum(x < 0 for x in deltas), J_worse_vs_E0=sum(x > 0 for x in deltas),
                median_runtime_s=str(statistics.median(float(r["seconds"]) for r in rows)),
                total_runtime_s=str(sum(float(r["seconds"]) for r in rows)))


def main():
    pairs = read_csv(ADAPT / "baseline_pairs_audit.csv")
    if len(pairs) != 25:
        raise AssertionError(f"Expected 25 paired instance/seed records, found {len(pairs)}")
    old_orders = defaultdict(dict)
    for row in read_csv(FAIL / "test_orders.csv"):
        old_orders[row["instance"], row["seed"], row["method"]][row["order_id"]] = row
    saved = {row["run_id"]: row for row in read_json(ADAPT / "r04_test25_extension.json")}
    with zipfile.ZipFile(EVIDENCE) as archive:
        tasks = []
        for pair in pairs:
            case = pair["r04_run_id"]
            for method in ("r04", "adaptive"):
                if method == "adaptive":
                    baseline = read_json(ADAPT / "runs" / pair["adaptive_run_id"] / "test25.json")
                elif pair["reference"] == "R13":
                    baseline = json.loads(archive.read(f"runs/R13/{case}/test25.json"))
                else:
                    baseline = saved[case]
                old = old_orders[pair["instance"], pair["seed"], method]
                if baseline["orders_sha256"] != pair["test_sha256"] or baseline["initial_locations_sha256"] != pair["location_sha256"]:
                    raise AssertionError((case, method, "locked input hashes mismatch"))
                if D(baseline["J"]) != D(pair[f"{method}_test_J"]):
                    raise AssertionError((case, method, "baseline J mismatch"))
                if any(baseline[key] != pair[f"{method}_{key}"] for key in ("hash_s", "hash_r")):
                    raise AssertionError((case, method, "champion AST hash mismatch"))
                if sum(D(r["delay_s"]) for r in old.values()) != D(baseline["delay_seconds"]):
                    raise AssertionError((case, method, "failure-analysis delay baseline mismatch"))
                tasks.append((pair, method, baseline, old))
    if len(tasks) != 50:
        raise AssertionError(f"Expected 50 frozen champions, found {len(tasks)}")
    with ThreadPoolExecutor(max_workers=int(os.environ.get("F4_E5_WORKERS", "6"))) as pool:
        results = list(pool.map(run, tasks))
    if len(results) != 50:
        raise AssertionError(("rollout count", len(results)))
    metrics = [m for m, _, _ in results]
    if any(m["s_candidates_checked"] < 1 or m["s_groups_checked"] < 1 for m in metrics):
        raise AssertionError("Missing native/Python parity evidence on one or more rollouts")
    save_csv(ROOT / "rollouts.csv", metrics)
    save_csv(ROOT / "order_changes.csv", [row for _, orders, _ in results for row in orders])
    with (ROOT / "decision_trace.jsonl").open("w", encoding="utf-8") as f:
        for _, _, trace in results:
            f.write(json.dumps(trace, separators=(",", ":")) + "\n")

    prior = read_csv(E4 / "rollouts.csv")
    if len(prior) != 250 or {v: sum(r["variant"] == v for r in prior) for v in ("E0", "E1", "E2", "E3", "E4")} != {v: 50 for v in ("E0", "E1", "E2", "E3", "E4")}:
        raise AssertionError("Existing E0-E4 results are incomplete")
    all_rows = prior + metrics
    by_variant = {v: [r for r in all_rows if r["variant"] == v] for v in ("E0", "E1", "E2", "E3", "E4", "E5")}
    summary = []
    for variant, rows in by_variant.items():
        summary.append(add_summary("all", variant, rows))
    for method in ("r04", "adaptive"):
        for variant, rows0 in by_variant.items():
            rows = [r for r in rows0 if r["method"] == method]
            summary.append(add_summary(method, variant, rows))
    for method in ("r04", "adaptive"):
        for instance in sorted({r["instance"] for r in metrics}, key=int):
            for variant, rows0 in by_variant.items():
                rows = [r for r in rows0 if r["method"] == method and r["instance"] == instance]
                summary.append(add_summary(f"{method}-I{int(instance):02d}", variant, rows))
    save_csv(ROOT / "comparison.csv", summary)

    lookup = {(r["instance"], r["seed"], r["method"], r["variant"]): r for r in all_rows}
    paired = []
    for group_name, filt in [("all", lambda r: True), ("r04", lambda r: r["method"] == "r04"),
                             ("adaptive", lambda r: r["method"] == "adaptive")]:
        keys = [(r["instance"], r["seed"], r["method"]) for r in metrics if filt(r)]
        for other in ("E0", "E1", "E2", "E3", "E4"):
            rows = [(lookup[(*key, "E5")], lookup[(*key, other)]) for key in keys]
            paired.append(dict(group=group_name, comparison=f"E5_vs_{other}", n=len(rows),
                late_fewer=sum(int(a["late"]) < int(b["late"]) for a, b in rows),
                late_equal=sum(int(a["late"]) == int(b["late"]) for a, b in rows),
                late_more=sum(int(a["late"]) > int(b["late"]) for a, b in rows),
                delay_lower=sum(D(a["delay_s"]) < D(b["delay_s"]) for a, b in rows),
                delay_equal=sum(D(a["delay_s"]) == D(b["delay_s"]) for a, b in rows),
                delay_higher=sum(D(a["delay_s"]) > D(b["delay_s"]) for a, b in rows),
                J_lower=sum(D(a["J"]) < D(b["J"]) for a, b in rows),
                J_equal=sum(D(a["J"]) == D(b["J"]) for a, b in rows),
                J_higher=sum(D(a["J"]) > D(b["J"]) for a, b in rows),
                mean_delta_J=str(statistics.mean(D(a["J"]) - D(b["J"]) for a, b in rows))))
    save_csv(ROOT / "paired_comparison.csv", paired)

    e5_orders = read_csv(ROOT / "order_changes.csv")
    e4_orders = {(r["instance"], r["seed"], r["method"], r["order_id"]): r
                 for r in read_csv(E4 / "order_changes.csv") if r["variant"] == "E4"}
    new_vs_e0 = [r for r in e5_orders if r["status"] == "new_late"]
    newly_late_vs_e4 = []
    resolved_vs_e4 = []
    for row in e5_orders:
        old = e4_orders[row["instance"], row["seed"], row["method"], row["order_id"]]
        if D(old["delay_s"]) == 0 and D(row["delay_s"]) > 0:
            newly_late_vs_e4.append(row)
        if D(old["delay_s"]) > 0 and D(row["delay_s"]) == 0:
            resolved_vs_e4.append(row)
    if new_vs_e0:
        save_csv(ROOT / "new_late_orders.csv", new_vs_e0)
    else:
        (ROOT / "new_late_orders.csv").write_text(
            "instance,seed,method,variant,order_id,deadline_s,arrival_s,delay_s,e0_delay_s,delta_delay_s,status,items\n",
            encoding="utf-8")

    critical = next(r for r in metrics if r["instance"] == "10" and r["seed"] == "46" and r["method"] == "adaptive")
    protocol = dict(base_commit="a4262f0af08ebc4945810632de512e63d9453b67",
        selection_order=["newly_late_orders ascending", "predicted total tardiness seconds ascending", "GP score ascending", "existing deterministic tie-break"],
        rollout_count=len(metrics), audit_pass=sum(1 for m in metrics if m["audit"] == "PASS"),
        simulator_seeds=sorted({int(m["simulator_seed"]) for m in metrics}),
        unique_champion_hash_pairs=len({(r["hash_s"], r["hash_r"]) for r in metrics}),
        native_python_s_candidates=sum(int(m["s_candidates_checked"]) for m in metrics),
        native_python_s_groups=sum(int(m["s_groups_checked"]) for m in metrics),
        s_tardiness_decisive_groups=sum(int(m["s_tardiness_decisive_groups"]) for m in metrics),
        r_finalists_checked=sum(int(m["r_finalists_checked"]) for m in metrics),
        r_tie_groups=sum(int(m["r_tie_groups"]) for m in metrics),
        r_tardiness_decisive_groups=sum(int(m["r_tardiness_decisive_groups"]) for m in metrics),
        r_finalists_rejected_by_tardiness=sum(int(m["r_finalists_rejected_by_tardiness"]) for m in metrics),
        native_python_parity_seconds=sum(float(m["parity_seconds"]) for m in metrics),
        late_new_vs_e0=len(new_vs_e0), late_new_vs_e4=len(newly_late_vs_e4), resolved_vs_e4=len(resolved_vs_e4),
        e5_i10_adaptive_seed46={k: critical[k] for k in ("J", "late", "delay_s", "km", "seconds", "new_late", "resolved", "delta_J")},
        inputs={str(p): sha256(p) for p in (ADAPT / "baseline_pairs_audit.csv", FAIL / "test_orders.csv",
                    E4 / "rollouts.csv", E4 / "order_changes.csv", EVIDENCE)},
        python=sys.version, workers=int(os.environ.get("F4_E5_WORKERS", "6")))
    (ROOT / "protocol.json").write_text(json.dumps(protocol, indent=2), encoding="utf-8")
    (ROOT / "REPORT.md").write_text(make_report(summary, paired, protocol, newly_late_vs_e4, resolved_vs_e4).rstrip() + "\n", encoding="utf-8-sig")
    subprocess.run([sys.executable, "-B", str(ROOT / "audit_results.py")], check=True)
    print("PASS", len(metrics), "E5 rollouts; parity candidates", protocol["native_python_s_candidates"])


def make_report(summary, paired, protocol, new_e4, resolved_e4):
    metrics = []
    for variant in ("E0", "E1", "E2", "E3", "E4", "E5"):
        r = next(x for x in summary if x["group"] == "all" and x["variant"] == variant)
        metrics.append(f"| {variant} | {float(r['mean_J']):,.2f} | {float(r['median_J']):,.2f} | {float(r['std_J']):,.2f} | {float(r['worst_J']):,.2f} | {r['late_orders']} | {float(r['total_delay_s']):,.0f} | {float(r['total_km']):,.1f} | {r['zero_delay']}/50 | {float(r['median_runtime_s']):.3f} | {float(r['total_runtime_s']):.2f} |")
    pairwise = []
    for other in ("E0", "E1", "E2", "E3", "E4"):
        r = next(x for x in paired if x["group"] == "all" and x["comparison"] == f"E5_vs_{other}")
        pairwise.append(f"| E5 vs {other} | {r['late_fewer']}/{r['late_equal']}/{r['late_more']} | {r['delay_lower']}/{r['delay_equal']}/{r['delay_higher']} | {r['J_lower']}/{r['J_equal']}/{r['J_higher']} | {float(r['mean_delta_J']):+,.2f} |")
    critical = protocol.get("i10_adaptive_seed46_late_orders", [])
    late_names = ", ".join(f"{x['order_id']} ({float(x['delay_s']):,.0f} s)" for x in critical) or "none"
    r = protocol["e5_i10_adaptive_seed46"]
    special = f"| {float(r['J']):,.2f} | {r['late']} | {float(r['delay_s']):,.0f} | {float(r['km']):,.1f} | {float(r['seconds']):.3f} | {float(r['delta_J']):+,.2f} | {late_names} |"
    values = {
        "{{SUMMARY_TABLE}}": "\n".join(metrics),
        "{{PAIRED_TABLE}}": "\n".join(pairwise),
        "{{S_DECISIVE}}": str(protocol["s_tardiness_decisive_groups"]),
        "{{R_DECISIVE}}": str(protocol["r_tardiness_decisive_groups"]),
        "{{R_REJECTED}}": str(protocol["r_finalists_rejected_by_tardiness"]),
        "{{DECISION_MATCH}}": str(protocol.get("e4_chosen_decision_sequences_identical", 0)),
        "{{METRIC_MATCH}}": str(protocol.get("e4_run_metrics_identical", 0)),
        "{{ORDER_MATCH}}": str(protocol.get("e4_order_delay_vectors_identical", 0)),
        "{{NEW_LATE_E0}}": str(protocol["late_new_vs_e0"]),
        "{{NEW_LATE_E4}}": str(protocol["late_new_vs_e4"]),
        "{{RESOLVED_E4}}": str(protocol["resolved_vs_e4"]),
        "{{SPECIAL_CASE}}": special,
        "{{AUDIT_PASS}}": str(protocol["audit_pass"]),
        "{{ROLLOUT_COUNT}}": str(protocol["rollout_count"]),
        "{{NATIVE_CANDIDATES}}": f"{protocol['native_python_s_candidates']:,}",
        "{{NATIVE_GROUPS}}": f"{protocol['native_python_s_groups']:,}",
        "{{PARITY_SECONDS}}": f"{protocol['native_python_parity_seconds']:.2f}",
    }
    template = (ROOT / "REPORT_TEMPLATE.md").read_text(encoding="utf-8-sig")
    for marker, value in values.items():
        template = template.replace(marker, value)
    return template


if __name__ == "__main__":
    main()
