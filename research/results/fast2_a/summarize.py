"""Compare completed replay records and export cProfile timings without machine paths."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
from statistics import median
import pstats


RESULT_FIELDS = (
    "decision_signature_sha256", "initial_locations_sha256", "total_distance_km",
    "total_delay_seconds", "J_recalculated", "audit_status", "audit_decisions",
    "physical_deliveries", "orders", "items",
)
DIAGNOSTICS = (
    "candidate_count", "sequencing_evaluations", "routing_evaluations",
    "terminal_values", "candidate_sets",
)
PROFILE_FILES = {
    "next_adapter.py", "base_adapter.py", "dpdp_insertion.py", "gp2t_core.py",
    "dpdp_v3_trace.py", "dpdp_v3_independent_audit.py", "streaming_audit.py",
    "speed.py", "replay.py", "dpdp_problemdata.py", "static_inputs.py",
}


def records(directory):
    return {path.stem: json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(directory.glob("I*.json"))}


def same(left, right):
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def compare(baseline, experiment):
    left, right = records(baseline), records(experiment)
    rows = []
    for case in sorted(left.keys() | right.keys()):
        a, b = left.get(case, {}), right.get(case, {})
        base, trial = a.get("status"), b.get("status")
        row = dict(case=case, baseline=base, experiment=trial)
        diffs = []
        for field in ("wall_s", "cpu_s", "dispatch_wait_s", "audit_s", "graph_builds"):
            if field in a:
                row[f"baseline_{field}"] = a[field]
            if field in b:
                row[f"experiment_{field}"] = b[field]
        if base == trial == "PASS":
            for group, fields in (("result", RESULT_FIELDS), ("diagnostics", DIAGNOSTICS)):
                diffs.extend(f"{group}.{key}" for key in fields
                             if key not in a[group] or key not in b[group]
                             or not same(a[group][key], b[group][key]))
            if a["result"]["audit_status"] != "PASS":
                diffs.append("independent audit")
            row["baseline_s"] = a["result"]["elapsed_seconds"]
            row["experiment_s"] = b["result"]["elapsed_seconds"]
            row["ratio"] = row["baseline_s"] / row["experiment_s"]
        if base == trial == "PASS":
            for field in ("batch_trace_sha256", "rank_trace_sha256", "rank_trace_counts"):
                if field in a and field in b and not same(a[field], b[field]):
                    diffs.append(field)
        elif base == trial == "PROFILE_PREFIX":
            for field in ("rank_trace_sha256", "rank_trace_counts"):
                if field in a and field in b and not same(a[field], b[field]):
                    diffs.append(field)
        if a and b and (a["trees"], a["partition_sha256"]) != (b["trees"], b["partition_sha256"]):
            diffs.append("input identity")
        row["full_trace_compared"] = base == trial == "PASS" and all(
            field in a and field in b for field in ("batch_trace_sha256", "rank_trace_sha256")
        )
        row["differences"] = diffs
        row["evidence"] = (
            "MISMATCH" if diffs else "COMPLETED_MATCH" if base == trial == "PASS"
            else "PREFIX_MATCH" if base == trial == "PROFILE_PREFIX"
            and "rank_trace_sha256" in a and "rank_trace_sha256" in b else "UNVERIFIED"
        )
        rows.append(row)
    return dict(baseline=baseline.name, experiment=experiment.name,
                counts=dict(Counter(row["evidence"] for row in rows)), cases=rows)


def benchmark_summary(directory):
    rows = list(records(directory).values())
    done = [row for row in rows if row["status"] in ("PASS", "TIMEOUT") and "wall_s" in row]
    samples_file = directory / "cpu.jsonl"
    samples = []
    if samples_file.exists():
        with samples_file.open(encoding="utf-8") as stream:
            samples = [json.loads(line) for line in stream if line.endswith("\n")]
    utilization = []
    for previous, current in zip(samples, samples[1:]):
        previous_cpu, current_cpu = previous["worker_cpu_s"], current["worker_cpu_s"]
        shared = previous_cpu.keys() & current_cpu.keys()
        seconds = sum(current_cpu[pid] - previous_cpu[pid] for pid in shared)
        utilization.append(100 * seconds / (16 * (current["wall_s"] - previous["wall_s"])))
    return dict(counts=dict(Counter(row["status"] for row in rows)),
                observed_workers=len({row["pid"] for row in rows}),
                pass_wall_median_s=median([row["wall_s"] for row in done if row["status"] == "PASS"])
                if any(row["status"] == "PASS" for row in done) else None,
                dispatch_wait_median_s=median([row["dispatch_wait_s"] for row in rows]) if rows else None,
                wall_minus_cpu_median_s=median([row["wall_s"] - row["cpu_s"] for row in done])
                if done else None,
                median_host_cpu_pct=median([row["system_cpu_pct"] for row in samples])
                if samples else None,
                median_worker_capacity_pct=median(utilization) if utilization else None)


def write_profiles(root, output):
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("run", "case", "file", "line", "function", "primitive_calls",
                         "total_calls", "self_s", "inclusive_s"))
        for profile in sorted(root.glob("prefix*/*.prof")):
            stats = pstats.Stats(str(profile))
            for (file, line, name), (primitive, calls, own, total, _) in sorted(stats.stats.items()):
                source = Path(file).name
                if source in PROFILE_FILES or "f4batch" in name or "fast_forecast" in name:
                    writer.writerow((profile.parent.name, profile.stem, source, line, name,
                                     primitive, calls, own, total))


def reconcile_semantic_batch_parity(parity, root):
    evidence_path = root / "semantic_batch_parity.json"
    if not evidence_path.exists():
        return
    evidence = {f"I{row['instance']}_G0_P7_0_G0_P7": row
                for row in json.loads(evidence_path.read_text(encoding="utf-8"))}
    for comparison in parity:
        if (comparison["baseline"], comparison["experiment"]) != (
            "benchmark_clean-main-new10", "benchmark_traced-main-fast2-a"
        ):
            continue
        for row in comparison["cases"]:
            semantic = evidence.get(row["case"])
            if semantic is None:
                continue
            row["raw_batch_trace_match"] = "batch_trace_sha256" not in row["differences"]
            row["semantic_batch_trace"] = {
                key: semantic[key] for key in (
                    "raw_argument_differences", "batch_result_differences",
                    "canonical_batch_differences", "canonical_batch_stream_match",
                    "batch_result_stream_match", "rank_trace_match", "semantic_parity",
                )
            }
            if semantic["semantic_parity"]:
                row["differences"] = [value for value in row["differences"]
                                       if value != "batch_trace_sha256"]
            elif "semantic batch trace" not in row["differences"]:
                row["differences"].append("semantic batch trace")
            row["evidence"] = (
                "MISMATCH" if row["differences"] else
                "COMPLETED_MATCH" if row["baseline"] == row["experiment"] == "PASS"
                else row["evidence"]
            )
        comparison["counts"] = dict(Counter(row["evidence"] for row in comparison["cases"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    pairs = (
        ("smoke_batch", "smoke_fast2a"),
        ("smoke_new10", "smoke_static-new10"),
        ("smoke_main-new10", "smoke_main-fast2-a"),
        ("benchmark_main-new10", "benchmark_main-fast2-a"),
        ("benchmark_clean-main-new10", "benchmark_main-fast2-a"),
        ("benchmark_clean-main-new10", "benchmark_traced-main-fast2-a"),
        ("warm_main-new10", "warm_main-fast2-a"),
        ("prefix_batch", "prefix_fast2-a"),
        ("prefix_new10", "prefix_static-new10"),
        ("prefix_current_control", "prefix_current_native"),
    )
    parity = [compare(args.root / baseline, args.root / experiment)
              for baseline, experiment in pairs
              if (args.root / baseline).exists() and (args.root / experiment).exists()]
    reconcile_semantic_batch_parity(parity, args.root)
    (args.root / "parity.json").write_text(json.dumps(parity, indent=2) + "\n", encoding="utf-8")
    write_profiles(args.root, args.root / "profiling.csv")
    runs = {path.name: benchmark_summary(path) for path in sorted(args.root.iterdir())
            if path.is_dir() and path.name.startswith(("benchmark_", "warm_"))}
    (args.root / "benchmark_summary.json").write_text(json.dumps(runs, indent=2) + "\n", encoding="utf-8")
    keys = ("instance", "case", "ordinal", "mode", "status", "pid", "setup_s", "dispatch_wait_s",
            "wall_s", "cpu_s", "audit_s", "graph_builds", "segment_candidates", "candidate_count",
            "sequencing_evaluations", "routing_evaluations", "elapsed_seconds", "audit_status",
            "total_distance_km", "total_delay_seconds", "J_recalculated", "decision_signature_sha256")
    with (args.root / "benchmark.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("run", *keys))
        writer.writeheader()
        for name in runs:
            for row in records(args.root / name).values():
                flattened = {**row, **row.get("result", {}), **row.get("diagnostics", {})}
                writer.writerow(dict(run=name, **{key: flattened.get(key) for key in keys}))
    if any(result["counts"].get("MISMATCH") for result in parity):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
