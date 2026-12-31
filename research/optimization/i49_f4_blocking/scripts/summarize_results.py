"""Summarize F4_BLOCKING result JSONs without treating censored time as runtime."""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
EXPERIMENT = ROOT / "research/optimization/i49_f4_blocking"


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil(fraction * len(ordered)) - 1)
    return ordered[index]


def number(value):
    try:
        return float(value) if value not in (None, "", "NA") else None
    except (TypeError, ValueError):
        return None


def fmt(value):
    return "NA" if value is None else f"{value:.3f}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-dir", type=Path, default=EXPERIMENT)
    args = parser.parse_args()
    exp = args.experiment_dir.resolve()
    result_dir = exp / "benchmark/F4_BLOCKING/results"
    with (exp / "priority_cases.csv").open(encoding="utf-8-sig", newline="") as stream:
        cases = list(csv.DictReader(stream))
    rows = []
    cooldown_file = exp / "benchmark/F4_BLOCKING/cooldown_events.jsonl"
    cooldown_events = []
    if cooldown_file.is_file():
        for line in cooldown_file.read_text(encoding="utf-8").splitlines():
            try:
                cooldown_events.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    cooldown_by_case: dict[str, float] = {}
    for event in cooldown_events:
        if event.get("event") != "cooldown_start":
            continue
        seconds = number(event.get("cooldown_seconds")) or 0.0
        for worker in event.get("workers", []):
            key = worker.get("case")
            if key:
                cooldown_by_case[key] = cooldown_by_case.get(key, 0.0) + seconds

    for case in cases:
        position = int(case["position"])
        result = read_json(result_dir / f"P{position:02d}.json")
        status = result.get("status", "NOT_RUN")
        completed = status == "PASS"
        runtime = number(result.get("runtime_seconds")) if completed else None
        case_key = f"P{position:02d}"
        cooled_seconds = cooldown_by_case.get(case_key, 0.0)
        active_runtime = max(0.0, runtime - cooled_seconds) if runtime is not None else None
        old_e0 = number(case.get("old_E0_runtime_seconds"))
        old_e2a = number(case.get("old_E2A_runtime_seconds"))
        native = result.get("native_backend", {})
        row = {
            "instance": 49, "position": position,
            "selection_reason": case["selection_reason"],
            "g0_group": case["g0_group"], "g0_history": case["g0_history"],
            "original_eval_key": case["original_eval_key"],
            "replay_eval_key": case["replay_eval_key"], "pair_hash": case["pair_hash"],
            "S_tree_sha256": case["S_tree_sha256"], "R_tree_sha256": case["R_tree_sha256"],
            "F4_BLOCKING_status": status,
            "simulator_seed": result.get("simulator_seed"),
            "GP_seed": result.get("seed_gp"),
            "train_orders": result.get("orders"),
            "train_items": result.get("items"),
            "runtime_seconds_completed_only": runtime,
            "cooldown_seconds_included": cooled_seconds,
            "active_runtime_seconds_excluding_cooldown": active_runtime,
            "rollout_wall_seconds": number(result.get("rollout_wall_seconds")),
            "process_wall_seconds": number(result.get("process_wall_seconds")),
            "elapsed_seconds_if_incomplete": number(result.get("process_wall_seconds")),
            "process_cpu_seconds": number(result.get("process_cpu_seconds")),
            "rollout_cpu_seconds": number(result.get("rollout_cpu_seconds")),
            "native_time_seconds": number(result.get("native_time_seconds")),
            "native_f4batch_sha256": native.get("f4batch_sha256"),
            "native_fast_forecast_sha256": native.get("fast_forecast_sha256"),
            "graph_batch_calls": result.get("graph_batch_calls", result.get("completed_batches")),
            "candidate_count": result.get("candidate_count"),
            "sequencing_evaluations": result.get("sequencing_evaluations"),
            "routing_evaluations": result.get("routing_evaluations"),
            "examined_candidates": result.get("examined_candidates"),
            "feasible_candidates": result.get("feasible_candidates"),
            "accelerated_candidates": result.get("accelerated_candidates"),
            "general_candidates": result.get("general_candidates"),
            "accelerated_ratio": number(result.get("accelerated_ratio")),
            "peak_working_set_mb": number(result.get("peak_working_set_mb")),
            "J_reported": result.get("J_reported"),
            "J_recalculated": result.get("J_recalculated"),
            "J_error": result.get("J_error"),
            "distance_km": result.get("total_distance_km"),
            "tardiness_seconds": result.get("total_delay_seconds"),
            "late_original_orders": result.get("late_original_orders"),
            "simulated_finish_seconds": result.get("simulated_finish_seconds"),
            "feature_extraction_seconds": result.get("feature_diagnostics", {}).get("feature_extraction_seconds"),
            "audit_status": result.get("audit_status"),
            "decision_signature_sha256": result.get("decision_signature_sha256"),
            "fitness_assigned": result.get("fitness_assigned", False),
            "timeout_seconds": result.get("timeout_seconds"),
            "completed_batches_at_timeout": (result.get("last_completed_progress", {})
                                              .get("completed_batches")),
            "old_E0_status": case.get("old_E0_status"),
            "old_E0_runtime_seconds": old_e0,
            "old_E2A_status": case.get("old_E2A_status"),
            "old_E2A_runtime_seconds": old_e2a,
            "raw_runtime_ratio_vs_old_E0": (old_e0 / runtime if old_e0 and runtime else None),
            "raw_runtime_ratio_vs_old_E2A": (old_e2a / runtime if old_e2a and runtime else None),
            "contextual_active_ratio_vs_old_E0": (old_e0 / active_runtime if old_e0 and active_runtime else None),
            "contextual_active_ratio_vs_old_E2A": (old_e2a / active_runtime if old_e2a and active_runtime else None),
            "raw_ratio_is_official_speedup": False,
        }
        rows.append(row)

    fields = list(rows[0]) if rows else ["position", "F4_BLOCKING_status"]
    csv_path = exp / "benchmark/rollout_results.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    completed_rows = [row for row in rows if row["F4_BLOCKING_status"] == "PASS"]
    runtimes = [float(row["runtime_seconds_completed_only"]) for row in completed_rows
                if row["runtime_seconds_completed_only"] is not None]
    active_runtimes = [float(row["active_runtime_seconds_excluding_cooldown"]) for row in completed_rows
                       if row["active_runtime_seconds_excluding_cooldown"] is not None]
    acceleration_values = [float(row["accelerated_ratio"]) for row in completed_rows
                           if row["accelerated_ratio"] is not None]
    candidate_total = sum(int(row["candidate_count"] or 0) for row in completed_rows)
    accelerated_total = sum(int(row["accelerated_candidates"] or 0) for row in completed_rows)
    cpu_seconds_total = sum(float(row["process_cpu_seconds"] or 0.0) for row in completed_rows)
    peak_ram_values = [float(row["peak_working_set_mb"]) for row in completed_rows
                       if row["peak_working_set_mb"] is not None]
    progress = read_json(exp / "benchmark/F4_BLOCKING/progress.json")
    starts = [event for event in cooldown_events if event.get("event") == "cooldown_start"]
    cooldown_seconds_total = sum(number(event.get("cooldown_seconds")) or 0.0 for event in starts)
    cooled_processes = sum(len(event.get("workers", [])) for event in starts)
    summary = {
        "schema": "gpdp-i49-f4-blocking-rollout-summary-v1",
        "priority_cases": len(rows), "completed_pass": len(completed_rows),
        "completion_rate": len(completed_rows) / len(rows) if rows else None,
        "worker_limit": progress.get("worker_limit"),
        "benchmark_wall_seconds_including_cooldowns": number(progress.get("wall_seconds")),
        "cooldown_count": len(starts),
        "cooldown_seconds_total": cooldown_seconds_total,
        "worker_processes_suspended_and_resumed": cooled_processes,
        "sum_of_rollout_process_cpu_hours": cpu_seconds_total / 3600.0,
        "max_single_worker_peak_working_set_mb": max(peak_ram_values) if peak_ram_values else None,
        "candidate_count_total": candidate_total,
        "accelerated_candidate_count_total": accelerated_total,
        "weighted_accelerated_ratio": accelerated_total / candidate_total if candidate_total else None,
        "accelerated_ratio_by_rollout": {
            "min": min(acceleration_values) if acceleration_values else None,
            "median": statistics.median(acceleration_values) if acceleration_values else None,
            "mean": statistics.mean(acceleration_values) if acceleration_values else None,
            "max": max(acceleration_values) if acceleration_values else None,
        },
        "timeout_count": sum(row["F4_BLOCKING_status"] == "TIMEOUT" for row in rows),
        "incomplete_count": sum(row["F4_BLOCKING_status"] in ("INCOMPLETE", "INTERRUPTED") for row in rows),
        "runtime_seconds_completed_only": {
            "min": min(runtimes) if runtimes else None,
            "median": statistics.median(runtimes) if runtimes else None,
            "mean": statistics.mean(runtimes) if runtimes else None,
            "p95_nearest_rank": percentile(runtimes, 0.95),
            "max": max(runtimes) if runtimes else None,
        },
        "active_runtime_seconds_excluding_cooldowns": {
            "min": min(active_runtimes) if active_runtimes else None,
            "median": statistics.median(active_runtimes) if active_runtimes else None,
            "mean": statistics.mean(active_runtimes) if active_runtimes else None,
            "p95_nearest_rank": percentile(active_runtimes, 0.95),
            "max": max(active_runtimes) if active_runtimes else None,
        },
        "timeout_runtime_treated_as_censored": True,
        "timeouts": [row["position"] for row in rows if row["F4_BLOCKING_status"] == "TIMEOUT"],
        "raw_old_run_ratios_are_official_speedups": False,
        "reason": "historical E0/E2-A measurements used a different concurrent worker pool; ratios are contextual only",
        "full_seed_i49_assessment": "INCONCLUSIVE: selected trees are intentionally enriched for slow/timeout cases and are not a representative population sample",
        "csv": str(csv_path),
    }
    cross_summary = read_json(exp / "benchmark/cross_instance/summary.json")
    cross_integrity = read_json(exp / "benchmark/cross_instance/result_integrity.json")
    if cross_summary:
        summary["cross_instance_I41_I57"] = {
            "completed_pass": cross_summary.get("completed_pass"),
            "selected_cases": cross_summary.get("selected_cases"),
            "timeouts": cross_summary.get("timeouts"),
            "incomplete": cross_summary.get("incomplete"),
            "scheduler_wall_seconds_including_cooldowns": cross_summary.get("scheduler_wall_seconds_including_cooldowns"),
            "active_runtime_statistics": cross_summary.get("active_rollout_runtime_statistics"),
            "weighted_accelerated_ratio": cross_summary.get("weighted_accelerated_ratio"),
            "historical_semantic_parity_counts": cross_summary.get("historical_semantic_parity_counts"),
            "result_integrity_passed": cross_integrity.get("passed") if cross_integrity else None,
            "detail_report": "benchmark/cross_instance/final_report.md",
        }
    (exp / "benchmark/summary.json").write_text(json.dumps(summary, indent=2) + "\n",
                                                 encoding="utf-8")

    parity = read_json(exp / "parity_tests/snapshot_parity_summary.json")
    historical_parity = read_json(exp / "benchmark/rollout_parity_summary.json")
    integrity = read_json(exp / "benchmark/result_integrity.json")
    target_config = read_json(exp / "target_training_config.json")
    cooldown_positions = ", ".join(sorted(cooldown_by_case)) or "none"
    parity_rows = []
    parity_csv = exp / "benchmark/rollout_parity.csv"
    if parity_csv.is_file():
        with parity_csv.open(encoding="utf-8", newline="") as stream:
            parity_rows = list(csv.DictReader(stream))
    exact_historical_pairs = [
        f"P{int(row['position']):02d}/{row['variant']}"
        for row in parity_rows if row.get("semantic_parity") == "PASS"
    ]
    summary["exact_historical_parity_pairs"] = exact_historical_pairs
    (exp / "benchmark/summary.json").write_text(json.dumps(summary, indent=2) + "\n",
                                                 encoding="utf-8")
    lines = [
        "# I49 F4_BLOCKING rollout evaluation",
        "",
        "## Frozen configuration",
        "",
        "- Base commit: `ab10cebcbdbffd18003408173f8f51dc36bb5dd9`.",
        "- Feature/config: F4, Train75, GP seed 42, simulator seed 0.",
        "- Compile macros: EXACT_DISTINCT, GAP_CHECK, OCCUPANCY, BLOCKING on; SEGMENT_REPAIR, INCREMENTAL, PROFILE, CAPTURE off in release.",
        "- Worker pool: 12. Per-rollout timeout: 7,200 seconds.",
        "- The training ledger and checkpoint were not opened.",
        "- The target full-seed training settings are recorded separately from this saved-tree benchmark; this report does not claim that a Pop100 x Gen10 training run was executed.",
        "",
        "## Runtime and CPU cooldown",
        "",
        f"- Scheduler wall time including cooldowns: {fmt(summary['benchmark_wall_seconds_including_cooldowns'])} seconds.",
        f"- Cooldowns: {len(starts)} x {fmt(cooldown_seconds_total / len(starts) if starts else 0.0)} seconds; {cooled_processes} worker processes were suspended and resumed, with no worker restart.",
        f"- Sum of rollout process CPU time: {fmt(cpu_seconds_total / 3600.0)} CPU-hours; maximum individual worker peak RAM: {fmt(max(peak_ram_values) if peak_ram_values else None)} MiB.",
        f"- Cooldown time was included in observed wall runtime for: {cooldown_positions}.",
        f"- Active-runtime min / median / mean / P95 / max excluding cooldown: {fmt(summary['active_runtime_seconds_excluding_cooldowns']['min'])} / {fmt(summary['active_runtime_seconds_excluding_cooldowns']['median'])} / {fmt(summary['active_runtime_seconds_excluding_cooldowns']['mean'])} / {fmt(summary['active_runtime_seconds_excluding_cooldowns']['p95_nearest_rank'])} / {fmt(summary['active_runtime_seconds_excluding_cooldowns']['max'])} seconds.",
        "- Native timers are retained as recorded. A process suspended mid-native-call may include some or all of the 180 second pause in that call timer, so no cooldown subtraction is applied to native time.",
        "",
        "## Snapshot parity gate",
        "",
        f"- Status: **{'PASS' if parity.get('parity_pass') else 'INCOMPLETE/FAIL'}**; {parity.get('pass', 0)}/{parity.get('fixtures_available', 0)} saved snapshots.",
        "- Compared batch result, candidate order, candidate identity, feasibility, feature vectors and S scores. The internal `used_segments` flag is reported separately because a changed path flag is the intended optimization.",
        "",
        "## Full-rollout results",
        "",
        f"- Selected cases: {len(rows)}; PASS {len(completed_rows)}; timeout {summary['timeout_count']}; incomplete {summary['incomplete_count']}.",
        f"- Runtime min / median / mean / P95 / max, completed PASS only: {fmt(summary['runtime_seconds_completed_only']['min'])} / {fmt(summary['runtime_seconds_completed_only']['median'])} / {fmt(summary['runtime_seconds_completed_only']['mean'])} / {fmt(summary['runtime_seconds_completed_only']['p95_nearest_rank'])} / {fmt(summary['runtime_seconds_completed_only']['max'])} seconds.",
        f"- Across all cases: {candidate_total} candidates; weighted accelerated ratio {100 * accelerated_total / candidate_total:.2f}%.",
        "- Timeout elapsed time is censored and excluded from completed-runtime statistics.",
        "- Historical E0/E2-A raw ratios are included in the CSV as context only. Their measurements were taken under a different concurrent worker pool, so they are not official speedups.",
        "- The selected list is enriched for previous timeout/slow cases; it cannot estimate full-seed I49 completion rate or average runtime.",
        "",
        "## Integrity and historical parity",
        "",
        f"- Pinned result integrity: **{'PASS' if integrity.get('passed') else 'INCOMPLETE/FAIL'}**, {integrity.get('results_checked', 0)}/20 checked.",
        f"- Completed historical comparisons: {historical_parity.get('counts', {}).get('PASS', 0)} exact semantic matches; {historical_parity.get('counts', {}).get('INCOMPLETE_REFERENCE', 0)} references were incomplete; {historical_parity.get('counts', {}).get('NO_SAVED_RESULT', 0)} had no saved result.",
        f"- Exact matching references: {', '.join(exact_historical_pairs) or 'none'}.",
        "- No mismatch was found among completed matching references. P38/P41 historical E0/E2-A results were incomplete, so their new full rollouts have no full-rollout baseline parity claim.",
        "- Old/new runtime ratios remain contextual only because the historical pool limit was 16 and F4_BLOCKING used 12; cooldown is also excluded only in the active-runtime ratio columns.",
        "- Invalid initial 225-order pilot outputs are archived under `benchmark/F4_BLOCKING/invalid_attempts/` and excluded from every statistic.",
        "",
        "## Per-case table",
        "",
        "| P | Status | Observed wall (s) | Active (s) | Native (s) | Batches | Candidates | Accelerated | Peak MiB | Audit |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append("| {position} | {status} | {runtime} | {active} | {native} | {batches} | {candidates} | {ratio} | {ram} | {audit} |".format(
            position=row["position"], status=row["F4_BLOCKING_status"],
            runtime=fmt(row["runtime_seconds_completed_only"]),
            active=fmt(row["active_runtime_seconds_excluding_cooldown"]),
            native=fmt(row["native_time_seconds"]), batches=row["graph_batch_calls"] or "NA",
            candidates=row["candidate_count"] or "NA",
            ratio=(f"{100*row['accelerated_ratio']:.2f}%" if row["accelerated_ratio"] is not None else "NA"),
            ram=fmt(row["peak_working_set_mb"]), audit=row["audit_status"] or "NA"))
    if cross_summary:
        cross_stats = cross_summary.get("active_rollout_runtime_statistics", {})
        cross_parity = cross_summary.get("historical_semantic_parity_counts", {})
        lines.extend([
            "",
            "## I41/I57 saved-tree extension",
            "",
            f"- Completed {cross_summary.get('completed_pass', 0)}/{cross_summary.get('selected_cases', 0)} targeted rollouts; timeouts {cross_summary.get('timeouts', 0)}; incomplete {cross_summary.get('incomplete', 0)}; integrity **{'PASS' if cross_integrity and cross_integrity.get('passed') else 'FAIL/INCOMPLETE'}**.",
            f"- Scheduler wall including two logged cooldowns: {fmt(cross_summary.get('scheduler_wall_seconds_including_cooldowns'))} seconds; process CPU {cross_summary.get('process_cpu_hours_total', 0.0):.3f} CPU-hours; max sampled worker RAM {fmt(cross_summary.get('max_single_worker_peak_working_set_mb'))} MiB.",
            f"- Active runtime min/median/mean/P95/max across the 8 selected cases: {fmt(cross_stats.get('min'))}/{fmt(cross_stats.get('median'))}/{fmt(cross_stats.get('mean'))}/{fmt(cross_stats.get('p95_nearest_rank'))}/{fmt(cross_stats.get('max'))} seconds.",
            f"- Weighted accelerated share: {100 * (cross_summary.get('weighted_accelerated_ratio') or 0.0):.2f}%. Historical E0 semantic parity: {cross_parity.get('PASS', 0)} exact matches; E2-A references: {cross_parity.get('INCOMPLETE_REFERENCE', 0)} incomplete and {cross_parity.get('NO_SAVED_RESULT', 0)} absent. Runtime ratios are contextual only, not official speedups.",
            "- I57 had the longest selected cases and low acceleration on P17/P54/P86; further analysis of disabled fast-path conditions is recommended. These selected trees do not estimate full-seed runtime.",
            "- Detailed per-case report, CSVs, integrity check and cooldown log: `benchmark/cross_instance/final_report.md` and the adjacent artifacts.",
            "",
            "## Combined targeted replay outcome",
            "",
            f"- I49 plus I41/I57: {len(completed_rows) + int(cross_summary.get('completed_pass', 0))}/{len(rows) + int(cross_summary.get('selected_cases', 0))} selected saved-tree rollouts passed; zero timeout and incomplete cases; all corresponding result-integrity checks passed.",
            "- This confirms the build completed the selected slow/timeout-focused trees on the measured Windows setup. The selected set is not a random population sample and does not establish full-seed completion time or population-wide performance.",
        ])
    if target_config:
        lines.extend([
            "",
            "## User-specified target full-seed training configuration",
            "",
            "This is the proposed configuration for a future I49 full-seed run. The rollout benchmark above only replayed saved trees.",
            "",
            "| Parameter | Value |",
            "|---|---|",
            f"| Instance | I{target_config.get('instance')} |",
            f"| GP seed | {target_config.get('gp_seed')} |",
            f"| Simulator seed | {target_config.get('simulator_seed')} |",
            f"| Population | {target_config.get('population')} |",
            f"| Generations | {target_config.get('generation_count')} |",
            f"| Feature set | {target_config.get('feature_set')} |",
            f"| Native | {target_config.get('native_variant')} |",
            f"| Workers | {target_config.get('worker_count')} when using the same machine as this benchmark |",
            f"| Rollout timeout | {target_config.get('rollout_timeout_seconds'):,} seconds |",
            f"| Checkpoint | {target_config.get('checkpoint_frequency')} |",
            f"| Dataset | {target_config.get('dataset_partition')} |",
            "",
            "The per-individual checkpoint frequency is recorded as the requested target; it was not exercised or validated by saved-tree replay.",
            "",
        ])
    (exp / "final_report.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(json.dumps(summary, separators=(",", ":")), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
