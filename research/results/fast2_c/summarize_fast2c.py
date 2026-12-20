"""Compare FAST2-A and FAST2-C replays, traces, audits, and phase counters."""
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


def compare(control_dir, fast2c_dir, profile_summary):
    control, fast2c = records(control_dir), records(fast2c_dir)
    rows = []
    for name in sorted(control.keys() | fast2c.keys()):
        left, right = control.get(name, {}), fast2c.get(name, {})
        row = dict(case=name, control_status=left.get("status"), fast2c_status=right.get("status"))
        row["input_match"] = bool(left and right and left.get("trees") == right.get("trees") and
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
            audit_pass = (left.get("result", {}).get("audit_status") == "PASS" and
                          right.get("result", {}).get("audit_status") == "PASS")
            if not audit_pass:
                differences.append("independent audit")
            control_phase = left.get("phase_profile", {})
            fast2c_phase = right.get("phase_profile", {})
            fast2c_profile = right.get("phase_profile", {}).get("fast2c") or {}
            insertion_profile = right.get("phase_profile", {}).get("insertion") or {}
            native_r = fast2c_profile.get("native_r_evaluations")
            native_r_matches = native_r == right.get("diagnostics", {}).get("routing_evaluations")
            if not native_r_matches:
                differences.append("native R evaluation count")
            rank_counts_match = right.get("rank_trace_counts", {}).get("R") == native_r
            if not rank_counts_match:
                differences.append("R rank trace count")
            numeric_counters_match = (
                control_phase.get("rank_phase", {}).get("protected_divisions") ==
                fast2c_profile.get("protected_divisions") and
                control_phase.get("rank_phase", {}).get("saturations") ==
                fast2c_profile.get("saturations")
            )
            if not numeric_counters_match:
                differences.append("R numeric-policy counters")
            batch_rows = insertion_profile.get("batch_candidates")
            batch_rows_match = batch_rows == native_r
            no_batch_fallback = insertion_profile.get("batch_fallback_groups") == 0
            if not batch_rows_match or not no_batch_fallback:
                differences.append("R batch policy coverage")
            left_diag = control_phase.get("feature_diagnostics") or left.get("diagnostics", {})
            right_diag = fast2c_phase.get("feature_diagnostics") or right.get("diagnostics", {})
            row.update(
                differences=differences,
                trace_matches=trace_matches,
                audit_pass=audit_pass,
                native_r_evaluations=native_r,
                native_r_evaluations_match=native_r_matches,
                rank_counts_match=rank_counts_match,
                numeric_counters_match=numeric_counters_match,
                control_protected_divisions=control_phase.get("rank_phase", {}).get(
                    "protected_divisions"),
                fast2c_protected_divisions=fast2c_profile.get("protected_divisions"),
                control_saturations=control_phase.get("rank_phase", {}).get("saturations"),
                fast2c_saturations=fast2c_profile.get("saturations"),
                batch_rows=batch_rows,
                batch_rows_match=batch_rows_match,
                batch_fallback_groups=insertion_profile.get("batch_fallback_groups"),
                no_batch_fallback=no_batch_fallback,
                rank_batch_calls=fast2c_profile.get("rank_batch_calls"),
                program_builds=fast2c_profile.get("program_builds"),
                program_bind_reuses=fast2c_profile.get("program_bind_reuses"),
                native_tree_program_cache_entries=fast2c_profile.get("native_tree_program_cache_entries"),
                control_elapsed_s=left["result"]["elapsed_seconds"],
                fast2c_elapsed_s=right["result"]["elapsed_seconds"],
                rollout_speedup=left["result"]["elapsed_seconds"] / right["result"]["elapsed_seconds"],
                runtime_reduction_pct=100.0 * (
                    1.0 - right["result"]["elapsed_seconds"] /
                    left["result"]["elapsed_seconds"]
                ),
                control_wall_s=left["wall_s"],
                fast2c_wall_s=right["wall_s"],
                wall_speedup=left["wall_s"] / right["wall_s"],
                candidate_count=left["diagnostics"]["candidate_count"],
                S_evaluations=left["diagnostics"]["sequencing_evaluations"],
                R_evaluations=left["diagnostics"]["routing_evaluations"],
                J_control=left["result"]["J_recalculated"],
                J_fast2c=right["result"]["J_recalculated"],
                control_r_score_path_s=control_phase.get("rank_phase", {}).get(
                    "r_score_path_wall_seconds"),
                fast2c_r_score_path_s=fast2c_phase.get("rank_phase", {}).get(
                    "r_score_path_wall_seconds"),
                fast2c_array_pack_s=fast2c_profile.get("array_pack_seconds"),
                fast2c_native_r_eval_s=fast2c_profile.get("native_eval_seconds"),
                fast2c_cpp_binding_s=fast2c_profile.get("cpp_binding_seconds"),
                control_r_feature_projection_s=left_diag.get("r_feature_projection_seconds"),
                fast2c_r_feature_projection_s=right_diag.get("r_feature_projection_seconds"),
                control_r_feature_scale_s=left_diag.get("r_feature_scale_seconds"),
                fast2c_r_feature_scale_s=right_diag.get("r_feature_scale_seconds"),
                control_s_input_marshal_s=left_diag.get("s_input_marshal_seconds"),
                fast2c_s_input_marshal_s=right_diag.get("s_input_marshal_seconds"),
                control_rank_selection_s=control_phase.get("insertion", {}).get(
                    "ranking_selection_seconds"),
                fast2c_rank_selection_s=insertion_profile.get("ranking_selection_seconds"),
            )
            row["semantic_parity"] = row["input_match"] and not differences
            row["status"] = "PASS_MATCH" if row["semantic_parity"] else "MISMATCH"
        else:
            row.update(status="UNVERIFIED", semantic_parity=None)
        rows.append(row)

    passed = [row for row in rows if row["status"] == "PASS_MATCH"]
    rollout_ratios = [row["rollout_speedup"] for row in passed]
    reductions = [row["runtime_reduction_pct"] for row in passed]
    wall_ratios = [row["wall_speedup"] for row in passed]
    by_instance = {}
    for instance in (17, 41, 49, 57):
        values = [row["rollout_speedup"] for row in passed if row["case"].startswith(f"I{instance}_")]
        by_instance[str(instance)] = median(values) if values else None
    return dict(
        cases=len(rows),
        status_counts=dict(Counter(row["status"] for row in rows)),
        expected_cases=16,
        all_16_cases_completed=(len(rows) == 16 and all(row["status"] == "PASS_MATCH" for row in rows)),
        semantic_parity_all_completed=(len(passed) > 0 and len(passed) == len(rows)),
        median_rollout_speedup=median(rollout_ratios) if rollout_ratios else None,
        median_runtime_reduction_pct=median(reductions) if reductions else None,
        proposed_20_percent_goal_met_on_completed_cases=(
            bool(reductions) and median(reductions) >= 20.0
        ),
        proposed_20_percent_goal_fully_verified=(
            len(rows) == 16 and len(passed) == 16 and median(reductions) >= 20.0
        ),
        median_wall_speedup=median(wall_ratios) if wall_ratios else None,
        median_rollout_speedup_by_instance=by_instance,
        profile_summary=profile_summary,
        cases_detail=rows,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("fast2c", type=Path)
    parser.add_argument("profile_summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    profile = json.loads(args.profile_summary.read_text(encoding="utf-8"))
    summary = compare(args.control, args.fast2c, profile)
    args.output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in summary.items() if key != "cases_detail"}, indent=2))
    if any(row["status"] == "MISMATCH" for row in summary["cases_detail"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
