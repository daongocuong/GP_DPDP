"""Summarize saved FAST2-A phase profiles for the I49/I57 FAST2-C baseline."""
import csv
import json
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "research" / "results" / "fast2_a"
INSTANCES = (49, 57)
CASES = ("G1_P87", "G0_P3")


def profile_rows():
    with (SOURCE / "profiling.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    return [row for row in rows if row["run"] == "prefix_current_control"]


def cprofile_value(rows, case, filename, function):
    selected = [row for row in rows if row["case"] == case and
                row["file"] == filename and row["function"] == function]
    if not selected:
        raise ValueError(f"Missing cProfile row {case}: {filename}:{function}")
    return {
        "calls": sum(int(row["total_calls"]) for row in selected),
        "self_s": sum(float(row["self_s"]) for row in selected),
        "inclusive_s": sum(float(row["inclusive_s"]) for row in selected),
    }


def main():
    rows = profile_rows()
    records = []
    for instance in INSTANCES:
        for ordinal, case in enumerate(CASES):
            name = f"I{instance}_{CASES[0]}_{ordinal}_{case}"
            native_path = SOURCE / "prefix_current_native" / f"{name}.json"
            native = json.loads(native_path.read_text(encoding="utf-8"))
            phases = native["native_profile"]
            row = dict(
                instance=instance,
                case=case,
                profile_status=native["status"],
                profile_decisions=native.get("decisions"),
                native_s_candidates=int(phases.get("feasible_candidates", 0)),
                r_evaluations=cprofile_value(rows, name, "gp2t_core.py", "__call__")["calls"],
                feasibility_pickup_s=phases.get("candidate_pickup_feasibility_s", 0.0),
                feasibility_delivery_s=phases.get("candidate_delivery_feasibility_s", 0.0),
                native_s_eval_s=phases.get("native_s_eval_s", 0.0),
                s_forecast_and_feature_s=phases.get("segment_forecast_and_features_s", 0.0),
                s_fallback_feature_s=phases.get("fallback_features_s", 0.0),
                native_batch_s=phases.get("native_batch_s", 0.0),
                python_native_call_s=phases.get("python_native_call_s", 0.0),
                python_s_input_encode=cprofile_value(rows, name, "speed.py", "encode"),
                python_r_ranker=cprofile_value(rows, name, "gp2t_core.py", "__call__"),
                python_r_feature_scale=cprofile_value(rows, name, "gp2t_core.py", "scale_features"),
                tie_key=cprofile_value(rows, name, "dpdp_insertion.py", "tie_key"),
                rank_trace_wrapper=cprofile_value(rows, name, "replay.py", "ranked"),
            )
            records.append(row)

    summary = {}
    for instance in INSTANCES:
        subset = [row for row in records if row["instance"] == instance]
        summary[str(instance)] = {
            "cases": len(subset),
            "median_python_r_ranker_s": median(row["python_r_ranker"]["inclusive_s"] for row in subset),
            "median_python_r_feature_scale_s": median(row["python_r_feature_scale"]["inclusive_s"] for row in subset),
            "median_native_s_eval_s": median(row["native_s_eval_s"] for row in subset),
            "median_feasibility_s": median(row["feasibility_pickup_s"] + row["feasibility_delivery_s"]
                                            for row in subset),
            "median_s_input_encode_s": median(row["python_s_input_encode"]["inclusive_s"] for row in subset),
            "median_tie_key_s": median(row["tie_key"]["inclusive_s"] for row in subset),
        }
    payload = {
        "source": "research/results/fast2_a/prefix_current_native + profiling.csv",
        "scope": "I49/I57 x G1_P87/G0_P3; instrumented prefix profiles, not full-run timings",
        "profile_runs": records,
        "instance_medians": summary,
    }
    output = Path(__file__).with_name("profile_fast2c_baseline.json")
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "instance_medians": summary}, indent=2))


if __name__ == "__main__":
    main()
