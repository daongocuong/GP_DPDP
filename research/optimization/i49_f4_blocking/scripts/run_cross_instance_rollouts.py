"""Run the requested I41/I57 saved-tree replay matrix with F4_BLOCKING."""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from run_rollouts import atomic_json, process_metrics, read_json, terminate_process_tree


ROOT = Path(__file__).resolve().parents[4]
EXPERIMENT = ROOT / "research/optimization/i49_f4_blocking"
BENCHMARK = EXPERIMENT / "benchmark/cross_instance"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-runtime", type=Path, default=ROOT / "dvrpsim")
    parser.add_argument("--source-root", type=Path,
                        default=Path(r"D:\LA\GP-DPDP\GP-DPDP_F4_FixedM20\dvrpsim"))
    parser.add_argument("--data-root", type=Path,
                        default=Path(r"D:\LA\datasets\huawei-xingtian\benchmark"))
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--timeout-seconds", type=float, default=7200.0)
    parser.add_argument("--retry-incomplete", action="store_true")
    args = parser.parse_args()
    if args.workers != 12 or args.timeout_seconds != 7200.0:
        raise ValueError("cross-instance replay is pinned to 12 workers and 7,200s per rollout")

    runtime = args.build_runtime.resolve()
    source_root = args.source_root.resolve()
    data_root = args.data_root.resolve()
    build = read_json(EXPERIMENT / "builds/F4_BLOCKING_release.json") or {}
    if build.get("mode") != "release" or build.get("macros", {}).get("F4_BLOCKING") != 1:
        raise RuntimeError("pinned F4_BLOCKING release build manifest is missing")
    if build.get("macros", {}).get("F4_PROFILE") != 0 or build.get("macros", {}).get("F4_CAPTURE") != 0:
        raise RuntimeError("cross-instance timing requires PROFILE/CAPTURE disabled")

    case_manifest = read_json(BENCHMARK / "case_manifest.json") or {}
    if case_manifest.get("selected_case_count") != 8:
        raise RuntimeError("expected the frozen eight-case I41/I57 manifest")
    cases = case_manifest.get("cases", [])
    if len(cases) != 8 or len({row["case_key"] for row in cases}) != 8:
        raise RuntimeError("cross-instance case set is not eight unique tree/instance pairs")

    preflights = {}
    for instance in (41, 57):
        preflight = read_json(EXPERIMENT / f"builds/preflight_I{instance}.json") or {}
        expected_orders = 1500 if instance == 41 else 3000
        expected_items = 3271 if instance == 41 else 6155
        expected_fleet = 50 if instance == 41 else 100
        if (preflight.get("status") != "PASS" or preflight.get("instance") != instance
                or preflight.get("train_orders") != expected_orders
                or preflight.get("train_items") != expected_items
                or preflight.get("runner_fleet_count") != expected_fleet):
            raise RuntimeError(f"I{instance} Train75 preflight missing or does not match expected partition")
        preflights[instance] = preflight

    results = BENCHMARK / "results"
    logs = BENCHMARK / "logs"
    progress_dir = BENCHMARK / "progress"
    for directory in (results, logs, progress_dir):
        directory.mkdir(parents=True, exist_ok=True)
    progress_file = BENCHMARK / "progress.json"
    worker_script = Path(__file__).with_name("run_blocking_rollout.py")
    tasks: list[dict] = []
    queue: list[dict] = []
    active: dict[str, dict] = {}
    log_handles: dict[str, object] = {}

    for case in cases:
        key = case["case_key"]
        output = results / f"{key}.json"
        case_progress = progress_dir / f"{key}.json"
        prior = read_json(output)
        if prior and prior.get("status") == "PASS":
            task = {"key": key, "instance": int(case["instance"]),
                    "position": int(case["position"]), "status": "PASS",
                    "result": str(output), "skipped_saved_pass": True}
        elif prior and prior.get("status") in ("TIMEOUT", "INCOMPLETE", "INTERRUPTED") and not args.retry_incomplete:
            task = {"key": key, "instance": int(case["instance"]),
                    "position": int(case["position"]), "status": prior["status"],
                    "result": str(output), "skipped_prior_terminal": True}
        else:
            task = {"key": key, "instance": int(case["instance"]),
                    "position": int(case["position"]), "status": "QUEUED",
                    "result": str(output), "progress": str(case_progress), "case": case}
            queue.append(task)
        tasks.append(task)

    started = time.perf_counter()
    try:
        while queue or active:
            while queue and len(active) < 12:
                task = queue.pop(0)
                case = task["case"]
                position = task["position"]
                instance = task["instance"]
                expected_hash = preflights[instance]["train75_partition_sha256"]
                output = Path(task["result"])
                case_progress = Path(task["progress"])
                command = [sys.executable, "-B", str(worker_script),
                           "--build-runtime", str(runtime), "--source-root", str(source_root),
                           "--data-root", str(data_root), "--instance", str(instance),
                           "--expected-train75-hash", str(expected_hash),
                           "--position", str(position),
                           "--trees-json", str(ROOT / "research/diagnostics/i49_seed42_timeout/trees_g0.json"),
                           "--population-csv", str(ROOT / "research/diagnostics/i49_seed42_timeout/population_g0.csv"),
                           "--output", str(output), "--progress", str(case_progress)]
                log = (logs / f"{task['key']}.log").open("ab")
                proc = subprocess.Popen(command, cwd=runtime, stdout=log, stderr=subprocess.STDOUT)
                log_handles[task["key"]] = log
                active[task["key"]] = {"process": proc, "started": time.perf_counter(),
                                        "peak_sampled_mb": None}
                task["status"] = "RUNNING"
                task["pid"] = proc.pid
                atomic_json(output, {"status": "RUNNING", "variant": "F4_BLOCKING",
                                     "instance": instance, "position": position,
                                     "pid": proc.pid, "started_unix": time.time(),
                                     "fitness_assigned": False})

            for key, state in list(active.items()):
                proc = state["process"]
                task = next(row for row in tasks if row["key"] == key)
                elapsed = time.perf_counter() - state["started"]
                worker_progress = read_json(Path(task["progress"])) or {}
                worker_pid = int(worker_progress.get("pid", proc.pid))
                task["worker_pid"] = worker_pid
                metrics = process_metrics(worker_pid)
                peak = worker_progress.get("peak_working_set_mb", metrics.get("peak_working_set_mb"))
                if peak is not None:
                    state["peak_sampled_mb"] = max(state["peak_sampled_mb"] or 0.0, peak)
                if proc.poll() is not None:
                    value = read_json(Path(task["result"])) or {}
                    task["status"] = value.get("status", "INCOMPLETE")
                    task["return_code"] = proc.returncode
                    task["elapsed_seconds"] = elapsed
                    task["process_cpu_seconds_at_exit"] = value.get("process_cpu_seconds")
                    task["peak_sampled_working_set_mb"] = value.get("peak_working_set_mb", state["peak_sampled_mb"])
                    if value.get("status") != "PASS":
                        value.update({"status": "INCOMPLETE", "fitness_assigned": False,
                                      "scheduler_return_code": proc.returncode,
                                      "scheduler_elapsed_seconds": elapsed})
                        atomic_json(Path(task["result"]), value)
                        task["error"] = value.get("error", "worker ended without a PASS result")
                    log_handles.pop(key).close()
                    active.pop(key)
                    print(json.dumps({"key": key, "status": task["status"],
                                      "elapsed_seconds": elapsed, "return_code": proc.returncode},
                                     separators=(",", ":")), flush=True)
                    continue

                if elapsed >= args.timeout_seconds:
                    last_progress = worker_progress
                    killed = terminate_process_tree(proc.pid)
                    try:
                        proc.wait(timeout=2.0)
                    except subprocess.TimeoutExpired:
                        pass
                    value = {
                        "status": "TIMEOUT", "variant": "F4_BLOCKING",
                        "instance": task["instance"], "position": task["position"],
                        "timeout_seconds": args.timeout_seconds, "process_wall_seconds": elapsed,
                        "process_cpu_seconds": last_progress.get("process_cpu_seconds", metrics.get("cpu_seconds")),
                        "peak_working_set_mb": last_progress.get("peak_working_set_mb", state["peak_sampled_mb"]),
                        "last_completed_progress": last_progress,
                        "terminated_process_tree_pids": killed,
                        "fitness_assigned": False,
                        "native_backend": build.get("binary_sha256", {}).get("f4batch.cp313-win_amd64.pyd"),
                        "finished_unix": time.time(),
                    }
                    atomic_json(Path(task["result"]), value)
                    atomic_json(Path(task["progress"]), value)
                    task["status"] = "TIMEOUT"
                    task["elapsed_seconds"] = elapsed
                    task["last_completed_batches"] = last_progress.get("completed_batches")
                    log_handles.pop(key).close()
                    active.pop(key)
                    print(json.dumps({"key": key, "status": "TIMEOUT",
                                      "elapsed_seconds": elapsed,
                                      "completed_batches": task["last_completed_batches"]},
                                     separators=(",", ":")), flush=True)

            progress = {
                "schema": "gpdp-i41-i57-f4-blocking-progress-v1",
                "variant": "F4_BLOCKING", "worker_limit": 12,
                "timeout_seconds_per_rollout": 7200,
                "selected_case_count": len(tasks),
                "wall_seconds": time.perf_counter() - started,
                "completed_pass": sum(row["status"] == "PASS" for row in tasks),
                "timeouts": sum(row["status"] == "TIMEOUT" for row in tasks),
                "incomplete": sum(row["status"] == "INCOMPLETE" for row in tasks),
                "running": len(active), "queued": len(queue), "tasks": tasks,
            }
            atomic_json(progress_file, progress)
            print(json.dumps({key: progress[key] for key in (
                "completed_pass", "timeouts", "incomplete", "running", "queued", "wall_seconds")},
                separators=(",", ":")), flush=True)
            if queue or active:
                time.sleep(2.0)
    except KeyboardInterrupt:
        for key, state in list(active.items()):
            proc = state["process"]
            task = next(row for row in tasks if row["key"] == key)
            last_progress = read_json(Path(task["progress"])) or {}
            if proc.poll() is None:
                terminate_process_tree(proc.pid)
                try:
                    proc.wait(timeout=2.0)
                except subprocess.TimeoutExpired:
                    pass
            atomic_json(Path(task["result"]), {
                "status": "INTERRUPTED", "instance": task["instance"],
                "position": task["position"], "last_completed_progress": last_progress,
                "fitness_assigned": False, "finished_unix": time.time(),
            })
            task["status"] = "INTERRUPTED"
            log_handles.pop(key).close()
        raise
    finally:
        for handle in log_handles.values():
            handle.close()

    final = {
        "schema": "gpdp-i41-i57-f4-blocking-progress-v1", "variant": "F4_BLOCKING",
        "worker_limit": 12, "timeout_seconds_per_rollout": 7200,
        "selected_case_count": len(tasks), "wall_seconds": time.perf_counter() - started,
        "completed_pass": sum(row["status"] == "PASS" for row in tasks),
        "timeouts": sum(row["status"] == "TIMEOUT" for row in tasks),
        "incomplete": sum(row["status"] != "PASS" for row in tasks),
        "running": 0, "queued": 0, "tasks": tasks,
    }
    atomic_json(progress_file, final)
    return 0 if final["completed_pass"] == len(tasks) and final["incomplete"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
