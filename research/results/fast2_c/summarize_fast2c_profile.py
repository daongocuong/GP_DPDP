"""Collect per-phase counters from an I49/I57 FAST2-A prefix profile run."""
import argparse
import json
from pathlib import Path
from statistics import median


INSTANCES = (49, 57)
CASES = ("G1_P87", "G0_P3", "G0_P97", "G0_P7")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile_dir", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fast2c-profile-dir", type=Path)
    args = parser.parse_args()
    files = {path.stem: json.loads(path.read_text(encoding="utf-8"))
             for path in args.profile_dir.glob("I*.json")}
    records = []
    for instance in INSTANCES:
        for case in CASES:
            name = f"I{instance}_{case}_0_{case}"
            if name not in files:
                raise ValueError(f"Missing prefix profile: {name}")
            data = files[name]
            if data.get("status") != "PROFILE_PREFIX":
                raise ValueError(f"Expected PROFILE_PREFIX for {name}: {data.get('status')}")
            phase = data.get("phase_profile", {})
            features = phase.get("feature_diagnostics", {})
            native = data.get("native_profile", {})
            records.append(dict(
                case=name,
                decisions=data.get("decisions"),
                candidate_count=features.get("candidate_count"),
                S_evaluations=features.get("sequencing_evaluations"),
                R_evaluations=features.get("routing_evaluations"),
                feasibility_pickup_s=native.get("candidate_pickup_feasibility_s", 0.0),
                feasibility_delivery_s=native.get("candidate_delivery_feasibility_s", 0.0),
                S_input_marshal_s=features.get("s_input_marshal_seconds", 0.0),
                native_S_batch_wall_s=features.get("native_s_batch_call_seconds", 0.0),
                native_S_eval_s=native.get("native_s_eval_s", 0.0),
                S_forecast_and_feature_s=native.get("segment_forecast_and_features_s", 0.0),
                S_fallback_feature_s=native.get("fallback_features_s", 0.0),
                R_feature_projection_s=features.get("r_feature_projection_seconds", 0.0),
                R_feature_scale_s=features.get("r_feature_scale_seconds", 0.0),
                Python_R_score_path_s=phase.get("rank_phase", {}).get("r_score_path_wall_seconds", 0.0),
                Python_R_score_calls=phase.get("rank_phase", {}).get("r_score_calls", 0),
                ranking_selection_s=phase.get("insertion", {}).get("ranking_selection_seconds", 0.0),
                ranking_candidates=phase.get("insertion", {}).get("ranking_candidates", 0),
                native_profile=native,
            ))

    fast2c_records = []
    if args.fast2c_profile_dir is not None:
        c_files = {path.stem: json.loads(path.read_text(encoding="utf-8"))
                   for path in args.fast2c_profile_dir.glob("I*.json")}
        a_by_case = {row["case"]: row for row in records}
        for instance in INSTANCES:
            for case in CASES:
                name = f"I{instance}_{case}_0_{case}"
                if name not in c_files:
                    raise ValueError(f"Missing FAST2-C prefix profile: {name}")
                data = c_files[name]
                if data.get("status") != "PROFILE_PREFIX":
                    raise ValueError(f"Expected FAST2-C PROFILE_PREFIX for {name}")
                phase = data.get("phase_profile", {})
                features = phase.get("feature_diagnostics", {})
                native_r = phase.get("fast2c") or {}
                policy = phase.get("insertion") or {}
                control = a_by_case[name]
                expected_r = int(control["R_evaluations"] or 0)
                if (features.get("candidate_count") != control["candidate_count"] or
                        features.get("sequencing_evaluations") != control["S_evaluations"] or
                        features.get("routing_evaluations") != expected_r or
                        phase.get("rank_phase", {}).get("r_score_calls") != expected_r or
                        native_r.get("native_r_evaluations") != expected_r or
                        native_r.get("rank_batch_rows") != expected_r or
                        policy.get("batch_candidates") != expected_r or
                        policy.get("batch_fallback_groups") != 0 or
                        policy.get("batch_calls", 0) <= 0):
                    raise ValueError(f"FAST2-C profile path/count parity failed for {name}")
                fast2c_records.append(dict(
                    case=name,
                    decisions=data.get("decisions"),
                    candidate_count=features.get("candidate_count"),
                    S_evaluations=features.get("sequencing_evaluations"),
                    R_evaluations=features.get("routing_evaluations"),
                    R_feature_projection_s=features.get("r_feature_projection_seconds", 0.0),
                    R_feature_scale_s=features.get("r_feature_scale_seconds", 0.0),
                    fast2c_R_score_path_s=phase.get("rank_phase", {}).get(
                        "r_score_path_wall_seconds", 0.0),
                    array_pack_s=native_r.get("array_pack_seconds", 0.0),
                    native_R_eval_s=native_r.get("native_eval_seconds", 0.0),
                    cpp_binding_s=native_r.get("cpp_binding_seconds", 0.0),
                    ranking_selection_s=policy.get("ranking_selection_seconds", 0.0),
                    ranking_candidates=policy.get("ranking_candidates", 0),
                    rank_batch_calls=native_r.get("rank_batch_calls", 0),
                    rank_batch_rows=native_r.get("rank_batch_rows", 0),
                    program_builds=native_r.get("program_builds", 0),
                    program_bind_reuses=native_r.get("program_bind_reuses", 0),
                    batch_fallback_groups=policy.get("batch_fallback_groups", 0),
                    batch_fallback_reasons=policy.get("batch_fallback_reasons", {}),
                    native_tree_program_cache_entries=native_r.get(
                        "native_tree_program_cache_entries", 0),
                    native_profile=data.get("native_profile", {}),
                ))

    medians = {}
    fast2c_medians = {}
    for instance in INSTANCES:
        subset = [row for row in records if row["case"].startswith(f"I{instance}_")]
        medians[str(instance)] = {
            key: median(float(row[key]) for row in subset)
            for key in (
                "feasibility_pickup_s", "feasibility_delivery_s", "S_input_marshal_s",
                "native_S_eval_s", "S_forecast_and_feature_s", "S_fallback_feature_s",
                "R_feature_projection_s", "R_feature_scale_s", "Python_R_score_path_s",
                "ranking_selection_s",
            )
        }
        c_subset = [row for row in fast2c_records if row["case"].startswith(f"I{instance}_")]
        if c_subset:
            fast2c_medians[str(instance)] = {
                key: median(float(row[key]) for row in c_subset)
                for key in (
                    "fast2c_R_score_path_s", "array_pack_s", "native_R_eval_s",
                    "cpp_binding_s", "ranking_selection_s",
                )
            }
            fast2c_medians[str(instance)]["Python_to_FAST2C_R_path_speedup"] = (
                medians[str(instance)]["Python_R_score_path_s"] /
                fast2c_medians[str(instance)]["fast2c_R_score_path_s"]
                if fast2c_medians[str(instance)]["fast2c_R_score_path_s"] else None
            )
    result = {
        "status": "PROFILE_COMPLETE",
        "scope": "I49/I57 x four saved pairs; 20 completed decisions per profile case",
        "records": records,
        "instance_medians": medians,
        "fast2c_records": fast2c_records,
        "fast2c_instance_medians": fast2c_medians,
        "FAST2C_profile_parity": (
            "PASS_COUNTS_NO_FALLBACK" if args.fast2c_profile_dir is not None else "NOT_RUN"
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "cases": len(records),
                      "instance_medians": medians,
                      "fast2c_instance_medians": fast2c_medians,
                      "FAST2C_profile_parity": result["FAST2C_profile_parity"]}, indent=2))


if __name__ == "__main__":
    main()
