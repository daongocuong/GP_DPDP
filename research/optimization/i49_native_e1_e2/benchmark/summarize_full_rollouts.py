"""Pair E0/E2-A full rollouts, calculate speedup and workload estimates."""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from pathlib import Path


POPULATION_WEIGHTS = {"A": 0.60, "B": 0.23, "C": 0.17}


def load(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def p95(values: list[float]) -> float | None:
    if not values:
        return None
    values = sorted(values)
    if len(values) == 1:
        return values[0]
    rank = 0.95 * (len(values) - 1)
    low = math.floor(rank)
    high = math.ceil(rank)
    return values[low] + (values[high] - values[low]) * (rank - low)


def stats(values: list[float]) -> dict:
    return {"n": len(values), "median": statistics.median(values) if values else None,
            "mean": statistics.fmean(values) if values else None, "p95": p95(values),
            "min": min(values) if values else None, "max": max(values) if values else None,
            "sum": sum(values) if values else None}


def exact_parity(e0: dict, e2: dict) -> dict:
    keys = ("orders", "items", "simulated_finish_seconds", "total_distance_km",
            "total_delay_seconds", "late_original_orders", "J_reported", "J_recalculated",
            "audit_status", "audit_decisions", "physical_deliveries", "decision_signature_sha256")
    fields = {key: e0.get(key) == e2.get(key) for key in keys}
    return {"exact": all(fields.values()), "fields": fields}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-root", type=Path, required=True)
    parser.add_argument("--population-csv", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    pop = {int(row["position"]): row for row in csv.DictReader(args.population_csv.open("r", newline="", encoding="utf-8"))}
    rows = []
    for instance, count in ((17, 5), (41, 10), (49, 10), (57, 10)):
        positions = (12, 41, 86, 87, 0) if instance == 17 else (12, 38, 41, 42, 86, 17, 54, 87, 28, 0)
        for position in positions:
            key = f"I{instance}_p{position:02d}"
            e0 = load(args.results_root / "E0" / "results" / f"{key}.json")
            e2 = load(args.results_root / "E2A" / "results" / f"{key}.json")
            group = pop[position]["group"]
            if not e0 or not e2 or e0.get("status") != "PASS" or e2.get("status") != "PASS":
                rows.append({"instance": instance, "position": position, "group": group,
                             "status": "INCOMPLETE", "E0_runtime_s": None, "E2A_runtime_s": None,
                             "speedup": None, "parity": "INCOMPLETE"})
                continue
            parity = exact_parity(e0, e2)
            e0_time = float(e0["elapsed_seconds"])
            e2_time = float(e2["elapsed_seconds"])
            fd0 = e0.get("feature_diagnostics", {})
            fd2 = e2.get("feature_diagnostics", {})
            row = {
                "instance": instance, "position": position, "group": group,
                "status": "PASS" if parity["exact"] and e0["audit_status"] == e2["audit_status"] == "PASS" else "FAIL",
                "E0_runtime_s": e0_time, "E2A_runtime_s": e2_time,
                "E0_parent_wall_s": e0.get("parent_wall_seconds"), "E2A_parent_wall_s": e2.get("parent_wall_seconds"),
                "speedup": e0_time / e2_time,
                "E0_simulated_finish_s": e0.get("simulated_finish_seconds"),
                "E2A_simulated_finish_s": e2.get("simulated_finish_seconds"),
                "E0_J": e0.get("J_reported"), "E2A_J": e2.get("J_reported"),
                "E0_distance_km": e0.get("total_distance_km"), "E2A_distance_km": e2.get("total_distance_km"),
                "E0_tardiness_s": e0.get("total_delay_seconds"), "E2A_tardiness_s": e2.get("total_delay_seconds"),
                "decision_signature_equal": parity["fields"]["decision_signature_sha256"],
                "semantic_parity": parity["exact"], "E0_audit": e0.get("audit_status"),
                "E2A_audit": e2.get("audit_status"),
                "E0_candidates": fd0.get("sequencing_evaluations", e0.get("seq_evaluations")),
                "E2A_candidates": fd2.get("sequencing_evaluations", e2.get("seq_evaluations")),
                "E0_candidate_per_second": (fd0.get("sequencing_evaluations", 0) / e0_time if e0_time else None),
                "E2A_candidate_per_second": (fd2.get("sequencing_evaluations", 0) / e2_time if e2_time else None),
                "E0_segment_ratio": e0.get("segment_ratio"), "E2A_segment_ratio": e2.get("segment_ratio"),
                "E0_general_forecasts": e0.get("general_candidate_forecasts"),
                "E2A_general_forecasts": e2.get("general_candidate_forecasts"),
                "E0_cpu_s": e0.get("process_cpu_seconds"), "E2A_cpu_s": e2.get("process_cpu_seconds"),
                "E0_peak_ram_mb": e0.get("peak_working_set_mb"), "E2A_peak_ram_mb": e2.get("peak_working_set_mb"),
                "parity_fields": json.dumps(parity["fields"], separators=(",", ":")),
            }
            rows.append(row)

    fields = list(dict.fromkeys(key for row in rows for key in row))
    with (args.output_dir / "full_rollout_results.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    completed = [row for row in rows if row.get("status") == "PASS"]
    incompletes = [row for row in rows if row.get("status") == "INCOMPLETE"]
    failures = [row for row in rows if row.get("status") == "FAIL"]
    summary = {"schema": "gpdp-e2a-full-rollout-summary-v1", "requested_rollouts_per_variant": 35,
               "completed_pairs": len(completed), "incomplete_pairs": len(incompletes), "failed_pairs": len(failures),
               "overall": {}, "by_instance": {}, "training_estimates": {},
               "pool": {}}
    for instance in (17, 41, 49, 57):
        chunk = [r for r in completed if r["instance"] == instance]
        summary["by_instance"][str(instance)] = {
            "E0_runtime_s": stats([r["E0_runtime_s"] for r in chunk]),
            "E2A_runtime_s": stats([r["E2A_runtime_s"] for r in chunk]),
            "speedup": stats([r["speedup"] for r in chunk]),
            "E0_segment_ratio_mean": statistics.fmean(r["E0_segment_ratio"] for r in chunk) if chunk else None,
            "E2A_segment_ratio_mean": statistics.fmean(r["E2A_segment_ratio"] for r in chunk) if chunk else None,
            "E0_cpu_s_sum": sum((r["E0_cpu_s"] or 0) for r in chunk),
            "E2A_cpu_s_sum": sum((r["E2A_cpu_s"] or 0) for r in chunk),
            "E0_peak_ram_mb_max": max((r["E0_peak_ram_mb"] or 0) for r in chunk) if chunk else None,
            "E2A_peak_ram_mb_max": max((r["E2A_peak_ram_mb"] or 0) for r in chunk) if chunk else None,
        }
    summary["overall"] = {
        "E0_runtime_s": stats([r["E0_runtime_s"] for r in completed]),
        "E2A_runtime_s": stats([r["E2A_runtime_s"] for r in completed]),
        "per_rollout_speedup": stats([r["speedup"] for r in completed]),
        "weighted_speedup_ratio_of_runtime_sums": (
            sum(r["E0_runtime_s"] for r in completed) / sum(r["E2A_runtime_s"] for r in completed)
            if completed and sum(r["E2A_runtime_s"] for r in completed) else None),
        "all_candidate_exact_parity": all(r.get("semantic_parity", False) for r in completed),
    }
    for variant in ("E0", "E2A"):
        progress = load(args.results_root / variant / "progress.json") or {}
        candidate_count = sum((r.get(f"{variant}_candidates") or 0) for r in completed)
        wall = progress.get("wall_seconds")
        summary["pool"][variant] = {
            "parallel_workers": progress.get("worker_limit", 16),
            "phase_wall_seconds": wall,
            "candidate_evaluations": candidate_count,
            "candidate_throughput_per_wall_second": candidate_count / wall if wall else None,
            "sum_worker_cpu_seconds": sum((r.get(f"{variant}_cpu_s") or 0) for r in completed),
            "maximum_single_worker_peak_ram_mb": max((r.get(f"{variant}_peak_ram_mb") or 0) for r in completed) if completed else None,
            "progress_pass": progress.get("completed_pass"),
            "progress_incomplete": progress.get("incomplete"),
        }

    for instance in (41, 49, 57):
        chunk = [r for r in completed if r["instance"] == instance]
        e0_mean = statistics.fmean(r["E0_runtime_s"] for r in chunk) if chunk else None
        e2_mean = statistics.fmean(r["E2A_runtime_s"] for r in chunk) if chunk else None
        group_means = {}
        for group in ("A", "B", "C"):
            group_rows = [r for r in chunk if r["group"] == group]
            if group_rows:
                group_means[group] = statistics.fmean(r["E2A_runtime_s"] for r in group_rows)
        weighted = sum(POPULATION_WEIGHTS[group] * group_means[group]
                       for group in group_means if group in POPULATION_WEIGHTS)
        if group_means and set(group_means) == {"A", "B", "C"}:
            estimate_s = weighted * 1000.0 / 16.0
            estimate_note = "A/B/C category-weighted G0 sample mean; 60/23/17 mix; 1,000 evaluations; 16-way ideal scheduling"
        else:
            estimate_s = e2_mean * 1000.0 / 16.0 if e2_mean is not None else None
            estimate_note = "unweighted completed sample mean; 1,000 evaluations; 16-way ideal scheduling"
        sample_range = None
        if chunk:
            sample_range = {"min_based_hours": min(r["E2A_runtime_s"] for r in chunk) * 1000 / 16 / 3600,
                            "max_based_hours": max(r["E2A_runtime_s"] for r in chunk) * 1000 / 16 / 3600}
        summary["training_estimates"][str(instance)] = {
            "E0_unweighted_ideal_16worker_hours": e0_mean * 1000 / 16 / 3600 if e0_mean is not None else None,
            "E2A_unweighted_ideal_16worker_hours": e2_mean * 1000 / 16 / 3600 if e2_mean is not None else None,
            "E2A_weighted_16worker_hours": estimate_s / 3600 if estimate_s is not None else None,
            "E2A_sample_min_max_based_hours": sample_range,
            "formula_note": estimate_note,
            "uncertainty": "targeted 10-tree cross-instance replay, not a random G0/G1 population; ideal scaling assumes 16 available cores and no cache/elite savings",
        }

    report = ["# E2-A full rollout validation", "",
              f"Status: **{'PASS' if not incompletes and not failures and len(completed) == 35 else 'INCOMPLETE'}**; "
              f"{len(completed)}/35 paired rollouts complete, {len(failures)} parity failures, {len(incompletes)} incomplete.", "",
              "All runtime comparisons use each rollout's simulator/evaluator elapsed seconds. The separate parent wall time includes worker setup and audit. Worker processes ran in variant phases with a 16-process cap. No wall-clock rollout timeout was installed; the simulator's 365-day event horizon remains as in the established harness.", "",
              "## By instance", "", "| Instance | Complete | E0 median s | E0 mean s | E0 P95 s | E0 max s | E2-A median s | E2-A mean s | E2-A P95 s | E2-A max s | Median speedup |", "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for instance in (17, 41, 49, 57):
        s = summary["by_instance"][str(instance)]
        report.append(f"| I{instance} | {s['E2A_runtime_s']['n']} | {s['E0_runtime_s']['median']} | {s['E0_runtime_s']['mean']} | {s['E0_runtime_s']['p95']} | {s['E0_runtime_s']['max']} | {s['E2A_runtime_s']['median']} | {s['E2A_runtime_s']['mean']} | {s['E2A_runtime_s']['p95']} | {s['E2A_runtime_s']['max']} | {s['speedup']['median']}x |")
    report.extend(["", "## Per-rollout results", "", "See `full_rollout_results.csv` and the per-run JSON records in `E0/results/` and `E2A/results/`. `INCOMPLETE` rows are left explicit and are not counted as speedups.", "",
                   "## Training time estimate", "", "One seed, 100 individuals across 10 evaluated generations is estimated as 1,000 rollouts. The report includes an unweighted estimate and an A/B/C-weighted E2-A estimate using the I49 G0 category proportions (60/23/17), under ideal 16-way scheduling. This sample is deliberately enriched for slow trees, and its cross-instance classification is inherited from I49, so the range is a sensitivity interval, not a confidence interval.", ""])
    for instance, estimate in summary["training_estimates"].items():
        report.append(f"- I{instance}: E0 unweighted {estimate['E0_unweighted_ideal_16worker_hours']} h; E2-A unweighted {estimate['E2A_unweighted_ideal_16worker_hours']} h; weighted E2-A {estimate['E2A_weighted_16worker_hours']} h. {estimate['formula_note']}.")
    report.extend(["", "## 16-worker throughput and resources", ""])
    for variant in ("E0", "E2A"):
        pool = summary["pool"][variant]
        report.append(f"- {variant}: {pool['parallel_workers']} worker cap; phase wall {pool['phase_wall_seconds']} s; candidate throughput {pool['candidate_throughput_per_wall_second']} per wall second; summed worker CPU {pool['sum_worker_cpu_seconds']} s; maximum per-process peak working set {pool['maximum_single_worker_peak_ram_mb']} MB.")
    report.extend(["", "## Parity scope", "", "A completed pair is parity PASS only when order/item counts, simulated completion time, distance, tardiness, late-order count, J, audit counts/status, and the full decision-signature SHA-256 match exactly. Whole-rollout parity is not inferred for incomplete pairs.", ""])
    (args.output_dir / "full_rollout_report.md").write_text("\n".join(report), encoding="utf-8")
    (args.output_dir / "full_rollout_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"completed_pairs": len(completed), "incomplete_pairs": len(incompletes),
                      "failed_pairs": len(failures), "weighted_speedup": summary["overall"]["weighted_speedup_ratio_of_runtime_sums"]},
                     separators=(",", ":")))
    return 0 if not incompletes and not failures and len(completed) == 35 else 2


if __name__ == "__main__":
    raise SystemExit(main())
