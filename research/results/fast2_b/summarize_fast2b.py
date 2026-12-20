"""Summarize a completed FAST2-A control and FAST2-B manual replay."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median


RESULT_FIELDS = (
    "decision_signature_sha256", "initial_locations_sha256", "total_distance_km",
    "total_delay_seconds", "J_recalculated", "audit_status", "audit_decisions",
    "physical_deliveries", "orders", "items",
)
DIAGNOSTIC_FIELDS = (
    "candidate_count", "sequencing_evaluations", "routing_evaluations",
    "terminal_values", "candidate_sets",
)
TRACE_FIELDS = (
    "batch_canonical_trace_sha256", "batch_result_trace_sha256",
    "rank_trace_sha256", "rank_trace_counts",
)


def records(directory):
    return {path.stem: json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(directory.glob("I*.json"))}


def equal(left, right):
    return json.dumps(left, sort_keys=True, separators=(",", ":")) == json.dumps(
        right, sort_keys=True, separators=(",", ":")
    )


def compare(control_dir, fast2b_dir):
    control, fast2b = records(control_dir), records(fast2b_dir)
    rows = []
    for name in sorted(control.keys() | fast2b.keys()):
        left, right = control.get(name, {}), fast2b.get(name, {})
        row = dict(case=name, control_status=left.get("status"), fast2b_status=right.get("status"))
        row["input_match"] = bool(left and right and
                                  left.get("trees") == right.get("trees") and
                                  left.get("partition_sha256") == right.get("partition_sha256"))
        if left.get("status") == right.get("status") == "PASS":
            differences = []
            for label, fields in (("result", RESULT_FIELDS), ("diagnostics", DIAGNOSTIC_FIELDS)):
                for field in fields:
                    if field not in left.get(label, {}) or field not in right.get(label, {}):
                        differences.append(f"{label}.{field}:missing")
                    elif not equal(left[label][field], right[label][field]):
                        differences.append(f"{label}.{field}")
            trace_matches = {}
            for field in TRACE_FIELDS:
                trace_matches[field] = field in left and field in right and equal(left[field], right[field])
                if not trace_matches[field]:
                    differences.append(field)
            audit_pass = (left.get("result", {}).get("audit_status") == "PASS"
                          and right.get("result", {}).get("audit_status") == "PASS")
            if not audit_pass:
                differences.append("independent audit")
            native_r_evaluations = right.get("native_r_evaluations")
            native_r_evaluations_match = native_r_evaluations == right.get(
                "diagnostics", {}
            ).get("routing_evaluations")
            if not native_r_evaluations_match:
                differences.append("native R evaluation count")
            row.update(
                differences=differences,
                trace_matches=trace_matches,
                audit_pass=audit_pass,
                native_r_evaluations=native_r_evaluations,
                native_r_evaluations_match=native_r_evaluations_match,
                native_tree_program_cache_entries=right.get("native_tree_program_cache_entries"),
                control_elapsed_s=left["result"]["elapsed_seconds"],
                fast2b_elapsed_s=right["result"]["elapsed_seconds"],
                rollout_speedup=left["result"]["elapsed_seconds"] / right["result"]["elapsed_seconds"],
                control_wall_s=left["wall_s"],
                fast2b_wall_s=right["wall_s"],
                wall_speedup=left["wall_s"] / right["wall_s"],
                candidate_count=left["diagnostics"]["candidate_count"],
                S_evaluations=left["diagnostics"]["sequencing_evaluations"],
                R_evaluations=left["diagnostics"]["routing_evaluations"],
                J_control=left["result"]["J_recalculated"],
                J_fast2b=right["result"]["J_recalculated"],
            )
            row["semantic_parity"] = row["input_match"] and not differences
            row["status"] = "PASS_MATCH" if row["semantic_parity"] else "MISMATCH"
        else:
            row["status"] = "UNVERIFIED"
            row["semantic_parity"] = None
        rows.append(row)

    completed = [row for row in rows if row["status"] in ("PASS_MATCH", "MISMATCH")]
    pass_rows = [row for row in rows if row["status"] == "PASS_MATCH"]
    rollout_ratios = [row["rollout_speedup"] for row in pass_rows]
    wall_ratios = [row["wall_speedup"] for row in pass_rows]
    per_instance = {}
    for instance in (17, 41, 49, 57):
        matches = [row["rollout_speedup"] for row in pass_rows
                   if row["case"].startswith(f"I{instance}_")]
        per_instance[str(instance)] = median(matches) if matches else None
    rollout_median = median(rollout_ratios) if rollout_ratios else None
    all_cases_completed = len(rows) == 16 and all(row["status"] == "PASS_MATCH" for row in rows)
    summary = dict(
        cases=len(rows),
        status_counts=dict(Counter(row["status"] for row in rows)),
        semantic_parity_all_completed=(bool(completed) and all(
            row["semantic_parity"] for row in completed if row["status"] != "UNVERIFIED"
        )),
        all_16_cases_completed=all_cases_completed,
        median_rollout_speedup=rollout_median,
        median_wall_speedup=median(wall_ratios) if wall_ratios else None,
        median_rollout_speedup_by_instance=per_instance,
        proposed_20_percent_goal_met_on_completed_cases=(
            rollout_median is not None and rollout_median >= 1.25
        ),
        proposed_20_percent_goal_fully_verified=(
            rollout_median is not None and rollout_median >= 1.25 and all_cases_completed
        ),
        cases_detail=rows,
    )
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("fast2b", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    summary = compare(args.control, args.fast2b)
    args.output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in summary.items() if key != "cases_detail"}, indent=2))
    if any(row["status"] == "MISMATCH" for row in summary["cases_detail"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
