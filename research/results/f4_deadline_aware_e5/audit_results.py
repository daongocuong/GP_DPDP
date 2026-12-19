"""Independent integrity checks for the saved E5 result set; no simulator replay."""
import csv
import hashlib
import json
import sys
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parent
E4 = ROOT.parent / "f4_deadline_aware_selection"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def key(row):
    return row["instance"], row["seed"], row["method"]


def decisions(trace):
    return [(event["time"], g["order"], g["group"], g["vehicle"], g["pickup_index"], g["delivery_index"])
            for event in trace["decisions"] for g in event["chosen"]]


def main():
    e5 = read_csv(ROOT / "rollouts.csv")
    old = read_csv(E4 / "rollouts.csv")
    old_e4 = {key(r): r for r in old if r["variant"] == "E4"}
    assert len(e5) == len(old_e4) == 50
    assert len({key(r) for r in e5}) == 50
    e5_by_key = {key(r): r for r in e5}
    assert set(e5_by_key) == set(old_e4)
    assert all(r["audit"] == "PASS" and r["simulator_seed"] == "0" for r in e5)
    fields = ("J", "late", "delay_s", "km")
    identical_metrics = sum(all(D(a[f]) == D(old_e4[k][f]) for f in fields) for k, a in e5_by_key.items())

    e4_traces = {}
    for line in (E4 / "decision_trace.jsonl").open(encoding="utf-8"):
        t = json.loads(line)
        if t["variant"] == "E4":
            e4_traces[key(t)] = t
    e5_traces = {}
    for line in (ROOT / "decision_trace.jsonl").open(encoding="utf-8"):
        t = json.loads(line)
        e5_traces[key(t)] = t
    assert set(e4_traces) == set(e5_traces) == set(e5_by_key)
    identical_decisions = sum(decisions(t) == decisions(e4_traces[k]) for k, t in e5_traces.items())
    identical_champion_evidence = 0
    for k, t in e5_traces.items():
        a = t["result"]
        b = e4_traces[k]["result"]
        for f in ("hash_s", "hash_r", "orders_sha256", "initial_locations_sha256", "simulator_seed", "audit"):
            if a[f] != b[f]:
                raise AssertionError((k, f, a[f], b[f]))
        identical_champion_evidence += 1

    e5_orders = read_csv(ROOT / "order_changes.csv")
    e4_orders = {(r["instance"], r["seed"], r["method"], r["order_id"]): r
                 for r in read_csv(E4 / "order_changes.csv") if r["variant"] == "E4"}
    assert len(e5_orders) == 890 and len(e4_orders) == 890
    order_diffs = sum(D(r["delay_s"]) != D(e4_orders[(r["instance"], r["seed"], r["method"], r["order_id"])]["delay_s"])
                      for r in e5_orders)
    e5_orders_by_run = defaultdict(list)
    e4_orders_by_run = defaultdict(list)
    for r in e5_orders:
        e5_orders_by_run[key(r)].append(r)
    for (instance, seed, method, order_id), r in e4_orders.items():
        e4_orders_by_run[(instance, seed, method)].append(r)
    identical_order_runs = sum(
        {r["order_id"]: D(r["delay_s"]) for r in e5_orders_by_run[k]}
        == {r["order_id"]: D(r["delay_s"]) for r in e4_orders_by_run[k]}
        for k in e5_by_key)
    late_new_e0 = [r for r in e5_orders if r["status"] == "new_late"]
    late_new_e4 = []
    resolved_e4 = []
    for r in e5_orders:
        old_row = e4_orders[(r["instance"], r["seed"], r["method"], r["order_id"])]
        if D(old_row["delay_s"]) == 0 and D(r["delay_s"]) > 0:
            late_new_e4.append(r)
        if D(old_row["delay_s"]) > 0 and D(r["delay_s"]) == 0:
            resolved_e4.append(r)
    assert sum(int(r["late"]) for r in e5) == sum(D(r["delay_s"]) > 0 for r in e5_orders)
    assert sum(D(r["delay_s"]) for r in e5) == sum(D(r["delay_s"]) for r in e5_orders)

    critical = [r for r in e5_orders if r["instance"] == "10" and r["seed"] == "46"
                and r["method"] == "adaptive" and D(r["delay_s"]) > 0]
    protocol_path = ROOT / "protocol.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    protocol.update(
        e4_run_metrics_identical=identical_metrics,
        e4_chosen_decision_sequences_identical=identical_decisions,
        e4_champion_hash_and_input_audits_identical=identical_champion_evidence,
        e4_order_delay_vectors_identical=identical_order_runs,
        e4_order_delay_cells_identical=len(e5_orders) - order_diffs,
        e4_order_delay_cells_total=len(e5_orders),
        e4_order_delay_differences=order_diffs,
        late_new_vs_e0=len(late_new_e0),
        late_new_vs_e4=len(late_new_e4),
        resolved_vs_e4=len(resolved_e4),
        i10_adaptive_seed46_late_orders=[{f: r[f] for f in ("order_id", "deadline_s", "arrival_s", "delay_s", "status")}
                                         for r in critical],
        source_sha256={str(p.relative_to(ROOT)): digest(p) for p in (
            ROOT / "selection.py", ROOT / "replay.py", ROOT / "study.py", ROOT / "audit_results.py", ROOT / "REPORT_TEMPLATE.md", ROOT / "REPORT_TEMPLATE.md",
            ROOT / "native" / "e5batch.cpp", ROOT / "native" / "segments.inc", ROOT / "native" / "setup.py")})
    binaries = list((ROOT / "native").glob("deadline_e5_batch*.pyd"))
    protocol["native_binary_sha256"] = digest(binaries[0]) if binaries else "not-built"
    protocol["e4_rollout_metric_fields"] = list(fields)
    protocol["e4_chosen_decisions_identical"] = identical_decisions == 50
    protocol["e4_order_level_delays_identical"] = order_diffs == 0
    protocol["e4_all_50_outcomes_identical"] = identical_metrics == 50 and identical_decisions == 50 and identical_order_runs == 50 and order_diffs == 0
    protocol_path.write_text(json.dumps(protocol, indent=2), encoding="utf-8")

    sys.path.insert(0, str(ROOT))
    from study import make_report
    summary = read_csv(ROOT / "comparison.csv")
    paired = read_csv(ROOT / "paired_comparison.csv")
    report = make_report(summary, paired, protocol, late_new_e4, resolved_e4)
    (ROOT / "REPORT.md").write_text(report.rstrip() + "\n", encoding="utf-8-sig")
    print("AUDIT PASS", len(e5), "rollouts;", protocol["native_python_s_candidates"],
          "native/Python candidate checks; E4 outcome matches", identical_metrics,
          "decision sequences", identical_decisions, "order-delay cells", len(e5_orders) - order_diffs)


if __name__ == "__main__":
    main()
