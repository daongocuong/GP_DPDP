"""Summarize native and Python measurements from full FAST2-C rollouts."""
import argparse
import json
from pathlib import Path
import pstats


def summarize(directory):
    rows = []
    for path in sorted(directory.glob("I*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["status"] == "RUNNING":
            continue
        functions = []
        profile = path.with_suffix(".prof")
        if profile.is_file():
            for (file, _, name), (_, calls, own, inclusive, _) in pstats.Stats(str(profile)).stats.items():
                filename = Path(file).name
                if filename in {"speed.py", "next_adapter.py", "gp2t_core.py"}:
                    functions.append(dict(file=filename, name=name, calls=calls,
                                          own_s=own, inclusive_s=inclusive))
        phases = data.get("native_profile", {})
        breakdown = {}
        if "segment_distance_s" in phases:
            def phase(key):
                return phases.get(key, 0.0)

            breakdown = {
                "capacity_lifo": phase("candidate_pickup_feasibility_s")
                + phase("candidate_delivery_feasibility_s") - phase("segment_prefix_advance_s"),
                "full_fcfs": phase("base_fcfs_s") + phase("full_fcfs_s"),
                "incremental_fcfs_attempt": phase("incremental_fcfs_attempt_s"),
                "segment_forecast_and_prefix": phase("segment_forecast_and_features_s")
                + phase("segment_prefix_advance_s")
                - phase("segment_distance_s") - phase("segment_slack_tardiness_s"),
                "distance": phase("segment_distance_s") + phase("fallback_distance_s"),
                "slack_tardiness": phase("segment_slack_tardiness_s") + phase("fallback_slack_tardiness_s"),
                "tree_evaluation": phase("native_s_eval_s"),
                "fallback_route_reconstruction": phase("fallback_trial_generation_s"),
            }
            total = phase("native_batch_s")
            breakdown["residual_including_enumeration_and_bookkeeping"] = total - sum(breakdown.values())
            breakdown = {
                key: {"seconds": value, "native_batch_pct": 100 * value / total if total else None}
                for key, value in breakdown.items()
            }
        rows.append(dict(
            instance=data["instance"], case=data["case"], status=data["status"],
            full_rollout=data["status"] == "PASS", wall_s=data.get("wall_s"),
            binaries=data.get("binaries"), phase_profile=data.get("phase_profile"),
            native_profile=phases,
            exclusive_estimates=breakdown,
            sampled_fcfs_reusable_event_fraction=(
                phases.get("checkpoint_sample_reusable_events", 0) /
                phases["checkpoint_sample_baseline_events"]
                if phases.get("checkpoint_sample_baseline_events") else None
            ),
            S_binding_estimate_s=phases["python_native_call_s"] - phases["native_batch_s"]
            if {"python_native_call_s", "native_batch_s"} <= phases.keys() else None,
            python_functions=sorted(functions, key=lambda row: row["own_s"], reverse=True),
        ))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(summarize(args.directory), indent=2) + "\n", encoding="utf-8")
