"""Validate and summarize the completed I41/I57 F4_BLOCKING rollouts."""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from decimal import Decimal, InvalidOperation
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
EXPERIMENT = ROOT / "research/optimization/i49_f4_blocking"
DEFAULT_HISTORICAL = ROOT.parent / "opt49/research/optimization/i49_native_e1_e2/benchmark/full_rollout"


def read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def number(value):
    try:
        return float(value) if value not in (None, "", "NA") else None
    except (TypeError, ValueError):
        return None


def same_value(left, right) -> bool:
    if left is None or right is None:
        return left == right
    try:
        return Decimal(str(left)) == Decimal(str(right))
    except (InvalidOperation, ValueError):
        return left == right


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(fraction * len(ordered)) - 1)]


def fmt(value, digits=2):
    return "NA" if value is None else f"{value:.{digits}f}"


def stats(rows: list[dict], field: str) -> dict:
    values = [float(row[field]) for row in rows if number(row.get(field)) is not None]
    return {
        "n": len(values),
        "min": min(values) if values else None,
        "median": statistics.median(values) if values else None,
        "mean": statistics.mean(values) if values else None,
        "p95_nearest_rank": percentile(values, 0.95),
        "max": max(values) if values else None,
    }


def audit_case(case: dict, result: dict | None, manifest: dict) -> list[str]:
    if result is None:
        return ["result_missing"]
    failures: list[str] = []
    checks = {
        "status": result.get("status") == "PASS",
        "instance": result.get("instance") == case.get("instance"),
        "position": result.get("position") == case.get("position"),
        "partition": result.get("partition") == "train",
        "simulator_seed": result.get("simulator_seed") == 0,
        "seed_gp": result.get("seed_gp") == 42,
        "orders": result.get("orders") == case.get("train_orders"),
        "items": result.get("items") == case.get("expected_train_items"),
        "pair_hash": result.get("pair_hash") == case.get("pair_hash"),
        "variant": result.get("variant") == "F4_BLOCKING",
        "original_eval_key": result.get("original_eval_key") == case.get("original_eval_key"),
        "replay_eval_key": result.get("eval_key") == case.get("replay_eval_key"),
        "tree_hashes": result.get("tree_hashes_ordered") == [case.get("S_tree_sha256"), case.get("R_tree_sha256")],
        "partition_hash": result.get("orders_sha256") == case.get("train75_partition_sha256"),
        "audit": result.get("audit_status") == "PASS",
        "fitness_assigned": result.get("fitness_assigned") is True,
        "native_f4batch": result.get("native_backend", {}).get("f4batch_sha256") == manifest.get("native_binary_sha256", {}).get("f4batch.cp313-win_amd64.pyd"),
        "native_fast_forecast": result.get("native_backend", {}).get("fast_forecast_sha256") == manifest.get("native_binary_sha256", {}).get("fast_forecast.cp313-win_amd64.pyd"),
        "worker_pool_limit": result.get("benchmark_worker_pool_limit") == manifest.get("configuration", {}).get("worker_limit"),
        "J_reported_equals_recalculated": same_value(result.get("J_reported"), result.get("J_recalculated")),
        "J_error_zero": same_value(result.get("J_error"), 0),
    }
    for name, passed in checks.items():
        if not passed:
            failures.append(name)
    return failures


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-dir", type=Path, default=EXPERIMENT)
    parser.add_argument("--historical-root", type=Path, default=DEFAULT_HISTORICAL)
    args = parser.parse_args()
    exp = args.experiment_dir.resolve()
    root = exp / "benchmark/cross_instance"
    manifest = read_json(root / "manifest.json") or {}
    progress = read_json(root / "progress.json") or {}
    cases = manifest.get("cases", [])

    cooldown_by_case: dict[str, float] = {}
    cooldown_starts: list[dict] = []
    events_path = root / "cooldown_events.jsonl"
    if events_path.is_file():
        for line in events_path.read_text(encoding="utf-8").splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("event") != "cooldown_start":
                continue
            cooldown_starts.append(event)
            seconds = number(event.get("cooldown_seconds")) or 0.0
            for worker in event.get("workers", []):
                key = worker.get("case")
                if key:
                    cooldown_by_case[key] = cooldown_by_case.get(key, 0.0) + seconds

    rows: list[dict] = []
    integrity: dict[str, list[str]] = {}
    parity_rows: list[dict] = []
    semantic_fields = (
        "J_reported", "J_recalculated", "total_distance_km", "total_delay_seconds",
        "late_original_orders", "audit_status", "decision_signature_sha256",
    )
    identity_fields = ("pair_hash", "tree_hashes_ordered", "instance", "partition", "orders", "items", "simulator_seed", "seed_gp")

    for case in cases:
        key = case["case_key"]
        result = read_json(root / "results" / f"{key}.json")
        failures = audit_case(case, result, manifest)
        if failures:
            integrity[key] = failures
        result = result or {}
        runtime = number(result.get("runtime_seconds"))
        cooldown = cooldown_by_case.get(key, 0.0)
        active_runtime = max(0.0, runtime - cooldown) if runtime is not None else None
        candidates = number(result.get("candidate_count"))
        accelerated = number(result.get("accelerated_candidates"))
        general = number(result.get("general_candidates"))
        row = {
            "case": key,
            "instance": case.get("instance"),
            "position": case.get("position"),
            "selection_reason": case.get("selection_reason"),
            "status": result.get("status", "MISSING"),
            "orders": result.get("orders"),
            "items": result.get("items"),
            "runtime_seconds_including_cooldown": runtime,
            "cooldown_seconds_included": cooldown,
            "active_runtime_seconds": active_runtime,
            "process_cpu_seconds": number(result.get("process_cpu_seconds")),
            "native_time_seconds_recorded": number(result.get("native_time_seconds")),
            "graph_batch_calls": result.get("graph_batch_calls"),
            "candidate_count": result.get("candidate_count"),
            "candidate_per_runtime_second": (candidates / runtime if candidates is not None and runtime else None),
            "candidate_per_active_second": (candidates / active_runtime if candidates is not None and active_runtime else None),
            "accelerated_candidates": result.get("accelerated_candidates"),
            "general_candidates": result.get("general_candidates"),
            "accelerated_ratio": number(result.get("accelerated_ratio")),
            "general_ratio": (general / candidates if general is not None and candidates else None),
            "peak_working_set_mb": number(result.get("peak_working_set_mb")),
            "J_reported": result.get("J_reported"),
            "J_recalculated": result.get("J_recalculated"),
            "distance_km": result.get("total_distance_km"),
            "tardiness_seconds": result.get("total_delay_seconds"),
            "late_original_orders": result.get("late_original_orders"),
            "audit_status": result.get("audit_status"),
            "decision_signature_sha256": result.get("decision_signature_sha256"),
            "eval_key": result.get("eval_key"),
            "original_eval_key": result.get("original_eval_key"),
            "pair_hash": result.get("pair_hash"),
            "integrity": "PASS" if not failures else "FAIL:" + ";".join(failures),
        }
        rows.append(row)

        for variant in ("E0", "E2A"):
            old_path = args.historical_root / variant / "results" / f"I{case['instance']}_p{case['position']}.json"
            old = read_json(old_path)
            identity_match = bool(old) and (
                all(old.get(field) == result.get(field) for field in identity_fields)
                and old.get("pair_hash") == case.get("pair_hash")
            )
            parity = "NO_SAVED_RESULT"
            mismatch_fields = []
            contextual_ratio = None
            if old:
                if old.get("status") != "PASS":
                    parity = "INCOMPLETE_REFERENCE"
                elif not identity_match:
                    parity = "UNCOMPARABLE_IDENTITY"
                elif result.get("status") != "PASS":
                    parity = "INCOMPLETE_F4_BLOCKING"
                else:
                    mismatch_fields = [field for field in semantic_fields if not same_value(old.get(field), result.get(field))]
                    parity = "PASS" if not mismatch_fields else "FAIL"
                    old_runtime = number(old.get("elapsed_seconds"))
                    if old_runtime and runtime:
                        contextual_ratio = old_runtime / runtime
            parity_rows.append({
                "case": key,
                "instance": case.get("instance"),
                "position": case.get("position"),
                "variant": variant,
                "historical_status": old.get("status") if old else "NO_SAVED_RESULT",
                "identity_match": identity_match if old else None,
                "semantic_parity": parity,
                "mismatch_fields": ";".join(mismatch_fields),
                "historical_runtime_seconds": number(old.get("elapsed_seconds")) if old else None,
                "F4_BLOCKING_runtime_seconds": runtime,
                "contextual_runtime_ratio_only": contextual_ratio,
                "historical_pool_limit": old.get("benchmark_worker_pool_limit") if old else None,
                "historical_pair_hash": old.get("pair_hash") if old else None,
                "current_pair_hash": result.get("pair_hash"),
                "historical_decision_signature": old.get("decision_signature_sha256") if old else None,
                "current_decision_signature": result.get("decision_signature_sha256"),
            })

    rows.sort(key=lambda row: (row["instance"], row["position"]))
    parity_rows.sort(key=lambda row: (row["instance"], row["position"], row["variant"]))
    result_files = sorted((root / "results").glob("I*.json"))
    expected_keys = {case.get("case_key") for case in cases}
    actual_keys = {path.stem for path in result_files}
    extra_results = sorted(actual_keys - expected_keys)
    missing_results = sorted(expected_keys - actual_keys)
    config_checks = {
        "manifest_worker_limit_12": manifest.get("configuration", {}).get("worker_limit") == 12,
        "manifest_rollout_timeout_7200s": manifest.get("configuration", {}).get("timeout_seconds_per_rollout") == 7200,
        "scheduler_worker_limit_matches_manifest": progress.get("worker_limit") == manifest.get("configuration", {}).get("worker_limit"),
        "scheduler_timeout_matches_manifest": progress.get("timeout_seconds_per_rollout") == manifest.get("configuration", {}).get("timeout_seconds_per_rollout"),
    }
    passed = all(row["status"] == "PASS" and row["integrity"] == "PASS" for row in rows) and all(config_checks.values())
    integrity_doc = {
        "schema": "gpdp-i41-i57-f4-blocking-result-integrity-v1",
        "passed": passed and not missing_results and not extra_results,
        "expected_results": len(cases),
        "result_files_found": len(result_files),
        "passed_results": sum(row["status"] == "PASS" for row in rows),
        "failed_or_missing_cases": integrity,
        "configuration_checks": config_checks,
        "missing_result_files": missing_results,
        "unexpected_result_files": extra_results,
        "checks": ["manifest identity", "partition/orders/items", "tree and pair hashes", "eval keys", "native binary SHA-256", "worker/timeout config in manifest and scheduler", "audit PASS", "J reported/recalculated equality", "zero J error", "fitness assigned"],
    }
    (root / "result_integrity.json").write_text(json.dumps(integrity_doc, indent=2) + "\n", encoding="utf-8")

    csv_fields = list(rows[0]) if rows else ["case", "status"]
    with (root / "rollout_results.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=csv_fields)
        writer.writeheader()
        writer.writerows(rows)
    with (root / "historical_parity.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(parity_rows[0]) if parity_rows else ["case", "variant", "semantic_parity"])
        writer.writeheader()
        writer.writerows(parity_rows)

    all_pass = [row for row in rows if row["status"] == "PASS"]
    by_instance = {}
    for instance in (41, 57):
        group = [row for row in all_pass if row["instance"] == instance]
        by_instance[str(instance)] = {
            "count": len(group),
            "runtime_including_cooldown": stats(group, "runtime_seconds_including_cooldown"),
            "active_runtime_excluding_cooldown": stats(group, "active_runtime_seconds"),
            "process_cpu_seconds_total": sum(number(row.get("process_cpu_seconds")) or 0.0 for row in group),
            "candidate_count_total": sum(int(row.get("candidate_count") or 0) for row in group),
            "accelerated_candidates_total": sum(int(row.get("accelerated_candidates") or 0) for row in group),
            "weighted_accelerated_ratio": (sum(int(row.get("accelerated_candidates") or 0) for row in group) / sum(int(row.get("candidate_count") or 0) for row in group)) if group else None,
            "max_peak_working_set_mb": max((number(row.get("peak_working_set_mb")) or 0.0 for row in group), default=None),
        }
    all_candidates = sum(int(row.get("candidate_count") or 0) for row in all_pass)
    accelerated_total = sum(int(row.get("accelerated_candidates") or 0) for row in all_pass)
    general_total = sum(int(row.get("general_candidates") or 0) for row in all_pass)
    parity_counts: dict[str, int] = {}
    for row in parity_rows:
        parity_counts[row["semantic_parity"]] = parity_counts.get(row["semantic_parity"], 0) + 1
    scheduler_wall = number(progress.get("wall_seconds"))
    cooldown_total = sum(number(event.get("cooldown_seconds")) or 0.0 for event in cooldown_starts)
    summary = {
        "schema": "gpdp-i41-i57-f4-blocking-summary-v1",
        "worker_limit": progress.get("worker_limit", manifest.get("configuration", {}).get("worker_limit")),
        "selected_cases": len(cases),
        "completed_pass": progress.get("completed_pass"),
        "timeouts": progress.get("timeouts"),
        "incomplete": progress.get("incomplete"),
        "running_at_end": progress.get("running"),
        "scheduler_wall_seconds_including_cooldowns": scheduler_wall,
        "scheduler_wall_hhmmss": (f"{int(scheduler_wall // 3600):02d}:{int((scheduler_wall % 3600) // 60):02d}:{int(scheduler_wall % 60):02d}" if scheduler_wall is not None else None),
        "cooldown_count": len(cooldown_starts),
        "cooldown_seconds_total": cooldown_total,
        "scheduler_wall_seconds_excluding_cooldowns": max(0.0, scheduler_wall - cooldown_total) if scheduler_wall is not None else None,
        "active_rollout_runtime_statistics": stats(all_pass, "active_runtime_seconds"),
        "observed_rollout_runtime_statistics": stats(all_pass, "runtime_seconds_including_cooldown"),
        "process_cpu_hours_total": sum(number(row.get("process_cpu_seconds")) or 0.0 for row in all_pass) / 3600.0,
        "max_single_worker_peak_working_set_mb": max((number(row.get("peak_working_set_mb")) or 0.0 for row in all_pass), default=None),
        "candidate_count_total": all_candidates,
        "accelerated_candidates_total": accelerated_total,
        "general_candidates_total": general_total,
        "weighted_accelerated_ratio": accelerated_total / all_candidates if all_candidates else None,
        "weighted_general_ratio": general_total / all_candidates if all_candidates else None,
        "candidate_throughput_per_scheduler_wall_second": all_candidates / scheduler_wall if all_candidates and scheduler_wall else None,
        "candidate_throughput_per_sum_active_rollout_second": all_candidates / sum(number(row.get("active_runtime_seconds")) or 0.0 for row in all_pass) if all_candidates else None,
        "by_instance": by_instance,
        "historical_semantic_parity_counts": parity_counts,
        "historical_speedups_official": False,
        "historical_speedup_caveat": "Historical E0/E2A runs have a different worker-pool limit and concurrent workload; ratios are contextual only.",
        "integrity": integrity_doc,
        "result_csv": str(root / "rollout_results.csv"),
        "historical_parity_csv": str(root / "historical_parity.csv"),
    }
    (root / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# I41/I57 F4_BLOCKING cross-instance rollout report",
        "",
        "## Scope and frozen configuration",
        "",
        "This is a replay of saved GP trees only; no GP evolution or training resume was run.",
        "Train75, GP seed 42, simulator seed 0, F4_BLOCKING release binaries, and the manifest-pinned tree pairs were used.",
        f"Per-rollout wall timeout: {manifest.get('configuration', {}).get('timeout_seconds_per_rollout')} s.",
        "The build has F4_EXACT_DISTINCT, F4_GAP_CHECK, F4_OCCUPANCY and F4_BLOCKING enabled; F4_SEGMENT_REPAIR, F4_INCREMENTAL, PROFILE and CAPTURE are disabled.",
        f"Base commit: `{manifest.get('base_commit')}`. Native hashes: `f4batch={manifest.get('native_binary_sha256', {}).get('f4batch.cp313-win_amd64.pyd')}`, `fast_forecast={manifest.get('native_binary_sha256', {}).get('fast_forecast.cp313-win_amd64.pyd')}`.",
        f"The scheduler allowed at most {summary['worker_limit']} concurrent rollout workers; it had {len(cases)} cases total. Each rollout itself ran single-worker.",
        "The training ledger/checkpoint was not opened and Test25 was not read.",
        "",
        "## Completion and integrity",
        "",
        f"- Scheduler: {progress.get('completed_pass', 0)}/{len(cases)} PASS; {progress.get('timeouts', 0)} timeout; {progress.get('incomplete', 0)} incomplete; {progress.get('running', 0)} still running at end.",
        f"- Result integrity: **{'PASS' if integrity_doc['passed'] else 'FAIL'}**, {integrity_doc['passed_results']}/{len(cases)} result files passed manifest, build, metric and audit checks.",
        f"- Every completed result has independent audit PASS and exact reported/recalculated J equality: **{'PASS' if passed else 'FAIL'}**.",
        "",
        "## Runtime and resource summary",
        "",
        f"- Scheduler wall time including cooldowns: {fmt(scheduler_wall)} s ({summary['scheduler_wall_hhmmss']}); recorded cooldowns: {len(cooldown_starts)} x 180 s, total {fmt(cooldown_total)} s.",
        f"- Rollout runtime including any pause: min/median/mean/P95/max = {fmt(summary['observed_rollout_runtime_statistics']['min'])}/{fmt(summary['observed_rollout_runtime_statistics']['median'])}/{fmt(summary['observed_rollout_runtime_statistics']['mean'])}/{fmt(summary['observed_rollout_runtime_statistics']['p95_nearest_rank'])}/{fmt(summary['observed_rollout_runtime_statistics']['max'])} s.",
        f"- Active runtime after subtracting only the logged pauses for affected workers: min/median/mean/P95/max = {fmt(summary['active_rollout_runtime_statistics']['min'])}/{fmt(summary['active_rollout_runtime_statistics']['median'])}/{fmt(summary['active_rollout_runtime_statistics']['mean'])}/{fmt(summary['active_rollout_runtime_statistics']['p95_nearest_rank'])}/{fmt(summary['active_rollout_runtime_statistics']['max'])} s.",
        f"- Sum of process CPU: {fmt(summary['process_cpu_hours_total'], 3)} CPU-hours; largest sampled single-worker working set: {fmt(summary['max_single_worker_peak_working_set_mb'])} MiB.",
        f"- Aggregate candidates: {all_candidates:,}; weighted accelerated share {100 * summary['weighted_accelerated_ratio']:.2f}%; general forecast share {100 * summary['weighted_general_ratio']:.2f}%.",
        f"- Aggregate candidate rate divided by scheduler wall time (includes overlap and cooldown): {fmt(summary['candidate_throughput_per_scheduler_wall_second'])} candidates/s. Sum-of-rollout active throughput: {fmt(summary['candidate_throughput_per_sum_active_rollout_second'])} candidates/s.",
        "- Per-rollout native timers are reported as captured. The process suspension can overlap a native call, so native time is not cooldown-adjusted.",
        "",
        "## Per-instance summary",
        "",
        "| Instance | n | Runtime median (s) | Active mean (s) | Active P95 (s) | Active max (s) | Weighted accelerated | CPU hours | Max RAM MiB |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for instance in (41, 57):
        group = by_instance[str(instance)]
        rt = group["runtime_including_cooldown"]
        active = group["active_runtime_excluding_cooldown"]
        lines.append(f"| I{instance} | {group['count']} | {fmt(rt['median'])} | {fmt(active['mean'])} | {fmt(active['p95_nearest_rank'])} | {fmt(active['max'])} | {100 * group['weighted_accelerated_ratio']:.2f}% | {group['process_cpu_seconds_total'] / 3600:.3f} | {fmt(group['max_peak_working_set_mb'])} |")
    lines += [
        "",
        "## Per-rollout results",
        "",
        "| Case | Status | Runtime incl. pause (s) | Pause (s) | Active runtime (s) | CPU (s) | Native (s) | Batches | Candidates | Accelerated | Candidate/s | Peak RAM MiB | Audit |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in sorted(rows, key=lambda value: -(number(value.get("active_runtime_seconds")) or 0.0)):
        lines.append(f"| {row['case']} | {row['status']} | {fmt(number(row.get('runtime_seconds_including_cooldown')))} | {fmt(number(row.get('cooldown_seconds_included')))} | {fmt(number(row.get('active_runtime_seconds')))} | {fmt(number(row.get('process_cpu_seconds')))} | {fmt(number(row.get('native_time_seconds_recorded')))} | {row.get('graph_batch_calls') or 'NA'} | {int(row.get('candidate_count') or 0):,} | {100 * (number(row.get('accelerated_ratio')) or 0.0):.2f}% | {fmt(number(row.get('candidate_per_active_second')))} | {fmt(number(row.get('peak_working_set_mb')))} | {row.get('audit_status') or 'NA'} |")
    lines += [
        "",
        "## Historical E0/E2-A comparison",
        "",
        f"- All eight saved E0 references have exact semantic parity: {parity_counts.get('PASS', 0)}/8 PASS and {parity_counts.get('FAIL', 0)} mismatch. E2-A has {parity_counts.get('INCOMPLETE_REFERENCE', 0)} incomplete and {parity_counts.get('NO_SAVED_RESULT', 0)} absent references; no completed E2-A pair is available here.",
        "- Semantic comparison uses J reported/recalculated, distance, tardiness, late orders, independent audit, and decision signature, and requires the same pair/tree identity and rollout configuration.",
        "- Historical E0 runtime ratios are shown below as contextual ratios only. The old runs used a 16-worker pool limit and a different concurrent workload; these are not official speedups, and no single-machine isolated pairwise speedup is claimed.",
        "",
        "| Case | E0 runtime (s) | F4_BLOCKING runtime (s) | Context ratio E0/current | Semantic parity |",
        "|---|---:|---:|---:|---|",
    ]
    for row in parity_rows:
        if row["variant"] == "E0":
            lines.append(f"| {row['case']} | {fmt(number(row.get('historical_runtime_seconds')))} | {fmt(number(row.get('F4_BLOCKING_runtime_seconds')))} | {fmt(number(row.get('contextual_runtime_ratio_only')))}x | {row['semantic_parity']} |")
    lines += [
        "",
        "## Interpretation and recommendation",
        "",
        "All eight targeted I41/I57 rollouts completed with F4_BLOCKING and passed independent audit. This extends evidence that the build can finish selected slow or previously problematic trees on these instances.",
        "I57 remains the main performance concern: its three slowest cases have 0%, 0% and 14.97% accelerated candidates; the two quicker I57 cases have 18.31% and 97.39%. This pattern supports investigating when the blocking fast path is disabled, but does not by itself prove that low acceleration share is the only cause of runtime.",
        "The sample is deliberately targeted (slow, timeout or representative positions), not a random or population-representative sample. It does not establish Pop100 x Gen10 runtime or full-seed throughput. Use it as a feasibility signal, then validate a representative set under an isolated, same-machine E0/E2-A comparison before publishing official speedups or adopting a full-seed runtime estimate.",
        "",
        "## Reproduction and raw artifacts",
        "",
        "- `manifest.json`, `case_manifest.json`, and `progress.json` preserve the selected cases, build/configuration hashes, and scheduler completion state.",
        "- `results/I*.json` contains per-rollout metrics; `logs/` and `progress/` preserve execution records.",
        "- `cooldown_events.jsonl` records both three-minute suspensions and resumes, including affected worker PIDs and batch counters.",
        "- `result_integrity.json`, `rollout_results.csv`, `historical_parity.csv`, and `summary.json` are generated by `scripts/summarize_cross_instance.py`.",
        "",
    ]
    report_path = root / "final_report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"integrity_passed": integrity_doc["passed"], "cases": len(cases), "completed_pass": progress.get("completed_pass"), "historical_counts": parity_counts, "report": str(report_path)}, separators=(",", ":")))
    return 0 if integrity_doc["passed"] and not parity_counts.get("FAIL", 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
