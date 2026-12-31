"""Resumable 12-process F4_BLOCKING rollout scheduler; no ledger access."""
from __future__ import annotations

import argparse
import ctypes
import csv
import json
import os
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

import psutil


ROOT = Path(__file__).resolve().parents[4]
EXPERIMENT = ROOT / "research/optimization/i49_f4_blocking"


def read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".tmp-{os.getpid()}")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")
    os.replace(temporary, path)


class FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


def filetime_seconds(value: FILETIME) -> float:
    ticks = (int(value.dwHighDateTime) << 32) | int(value.dwLowDateTime)
    return ticks / 10_000_000.0


def process_metrics(pid: int) -> dict:
    if sys.platform != "win32":
        return {"cpu_seconds": None, "working_set_mb": None, "peak_working_set_mb": None}
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    handle = kernel32.OpenProcess(0x0410, False, pid)  # QUERY_INFORMATION | VM_READ
    if not handle:
        return {"cpu_seconds": None, "working_set_mb": None, "peak_working_set_mb": None}
    try:
        created, exited, kernel, user = FILETIME(), FILETIME(), FILETIME(), FILETIME()
        cpu = None
        kernel32.GetProcessTimes.argtypes = [wintypes.HANDLE, ctypes.POINTER(FILETIME),
                                             ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME),
                                             ctypes.POINTER(FILETIME)]
        kernel32.GetProcessTimes.restype = wintypes.BOOL
        if kernel32.GetProcessTimes(handle, ctypes.byref(created), ctypes.byref(exited),
                                    ctypes.byref(kernel), ctypes.byref(user)):
            cpu = filetime_seconds(kernel) + filetime_seconds(user)
        counters = PROCESS_MEMORY_COUNTERS_EX()
        counters.cb = ctypes.sizeof(counters)
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE,
                                               ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX),
                                               wintypes.DWORD]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        memory_ok = psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        return {
            "cpu_seconds": cpu,
            "working_set_mb": round(counters.WorkingSetSize / 1048576, 3) if memory_ok else None,
            "peak_working_set_mb": round(counters.PeakWorkingSetSize / 1048576, 3) if memory_ok else None,
        }
    finally:
        kernel32.CloseHandle(handle)


def terminate_process_tree(pid: int) -> list[int]:
    """Stop the venv launcher and its underlying Python child on Windows."""
    try:
        root = psutil.Process(pid)
        children = root.children(recursive=True)
    except psutil.NoSuchProcess:
        return []
    targets = list(reversed(children)) + [root]
    pids = [process.pid for process in targets]
    for process in targets:
        try:
            process.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    _, alive = psutil.wait_procs(targets, timeout=10.0)
    for process in alive:
        try:
            process.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    if alive:
        psutil.wait_procs(alive, timeout=10.0)
    return pids


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-runtime", type=Path, default=ROOT / "dvrpsim")
    parser.add_argument("--source-root", type=Path,
                        default=Path(r"D:\LA\GP-DPDP\GP-DPDP_F4_FixedM20\dvrpsim"))
    parser.add_argument("--data-root", type=Path,
                        default=Path(r"D:\LA\datasets\huawei-xingtian\benchmark"))
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--timeout-seconds", type=float, default=7200.0)
    parser.add_argument("--poll-seconds", type=float, default=2.0)
    parser.add_argument("--results-root", type=Path,
                        default=EXPERIMENT / "benchmark/F4_BLOCKING")
    parser.add_argument("--only-positions",
                        help="Optional comma-separated subset for a supervised preflight rollout")
    parser.add_argument("--retry-incomplete", action="store_true",
                        help="Explicitly rerun earlier INCOMPLETE/TIMEOUT cases")
    args = parser.parse_args()
    if args.workers != 12:
        raise ValueError("this requested benchmark is pinned to 12 workers")
    if args.timeout_seconds != 7200.0:
        raise ValueError("this requested benchmark is pinned to 7,200 seconds per rollout")

    runtime = args.build_runtime.resolve()
    source_root = args.source_root.resolve()
    data_root = args.data_root.resolve()
    build_manifest = read_json(EXPERIMENT / "builds/F4_BLOCKING_release.json")
    if not build_manifest or build_manifest.get("mode") != "release":
        raise RuntimeError("release build manifest missing")
    if build_manifest.get("macros", {}).get("F4_PROFILE") != 0 or build_manifest.get("macros", {}).get("F4_CAPTURE") != 0:
        raise RuntimeError("release build must have PROFILE and CAPTURE disabled")

    with (EXPERIMENT / "priority_cases.csv").open(encoding="utf-8-sig", newline="") as stream:
        all_cases = list(csv.DictReader(stream))
    if len(all_cases) != 20 or len({row["pair_hash"] for row in all_cases}) != 20:
        raise RuntimeError("priority case manifest must contain 20 unique ordered pairs")
    cases = all_cases
    if args.only_positions:
        selected = {int(value.strip()) for value in args.only_positions.split(",") if value.strip()}
        unknown = selected - {int(row["position"]) for row in all_cases}
        if unknown:
            raise ValueError(f"positions absent from priority manifest: {sorted(unknown)}")
        cases = [row for row in all_cases if int(row["position"]) in selected]
        if len(cases) != len(selected):
            raise ValueError("duplicate position selection is not allowed")

    root = args.results_root.resolve()
    results = root / "results"
    logs = root / "logs"
    progress_dir = root / "progress"
    for directory in (results, logs, progress_dir):
        directory.mkdir(parents=True, exist_ok=True)
    progress_file = root / "progress.json"
    worker_script = Path(__file__).with_name("run_blocking_rollout.py")
    tasks = []
    active: dict[str, dict] = {}
    for case in cases:
        position = int(case["position"])
        key = f"P{position:02d}"
        output = results / f"{key}.json"
        case_progress = progress_dir / f"{key}.json"
        prior = read_json(output)
        if prior and prior.get("status") == "PASS":
            tasks.append({"key": key, "position": position, "status": "PASS",
                          "result": str(output), "skipped_saved_pass": True})
        elif prior and prior.get("status") in ("TIMEOUT", "INCOMPLETE") and not args.retry_incomplete:
            tasks.append({"key": key, "position": position, "status": prior["status"],
                          "result": str(output), "skipped_prior_terminal": True})
        else:
            tasks.append({"key": key, "position": position, "status": "QUEUED",
                          "result": str(output), "progress": str(case_progress)})

    queue = [task for task in tasks if task["status"] == "QUEUED"]
    started = time.perf_counter()
    worker_log_handles = {}
    try:
        while queue or active:
            while queue and len(active) < 12:
                task = queue.pop(0)
                position = task["position"]
                key = task["key"]
                output = Path(task["result"])
                case_progress = Path(task["progress"])
                command = [sys.executable, "-B", str(worker_script),
                           "--build-runtime", str(runtime), "--source-root", str(source_root),
                           "--data-root", str(data_root), "--position", str(position),
                           "--trees-json", str(ROOT / "research/diagnostics/i49_seed42_timeout/trees_g0.json"),
                           "--population-csv", str(ROOT / "research/diagnostics/i49_seed42_timeout/population_g0.csv"),
                           "--output", str(output), "--progress", str(case_progress)]
                log_handle = (logs / f"{key}.log").open("ab")
                proc = subprocess.Popen(command, cwd=runtime, stdout=log_handle,
                                        stderr=subprocess.STDOUT)
                worker_log_handles[key] = log_handle
                active[key] = {"process": proc, "started": time.perf_counter(),
                               "started_unix": time.time(), "peak_sampled_mb": None}
                task["status"] = "RUNNING"
                task["pid"] = proc.pid
                atomic_json(output, {"status": "RUNNING", "variant": "F4_BLOCKING",
                                     "position": position, "pid": proc.pid,
                                     "started_unix": time.time(), "fitness_assigned": False})

            for key, state in list(active.items()):
                proc = state["process"]
                task = next(row for row in tasks if row["key"] == key)
                elapsed = time.perf_counter() - state["started"]
                worker_progress = read_json(Path(task["progress"])) or {}
                worker_pid = int(worker_progress.get("pid", proc.pid))
                task["worker_pid"] = worker_pid
                metrics = process_metrics(worker_pid)
                sampled_peak = worker_progress.get("peak_working_set_mb")
                if sampled_peak is None:
                    sampled_peak = metrics.get("peak_working_set_mb")
                if sampled_peak is not None:
                    state["peak_sampled_mb"] = max(state["peak_sampled_mb"] or 0.0, sampled_peak)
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
                    worker_log_handles.pop(key).close()
                    active.pop(key)
                    print(json.dumps({"key": key, "status": task["status"],
                                      "elapsed_seconds": elapsed, "return_code": proc.returncode},
                                     separators=(",", ":")), flush=True)
                    continue

                if elapsed >= args.timeout_seconds:
                    last_progress = worker_progress
                    killed_pids = terminate_process_tree(proc.pid)
                    try:
                        proc.wait(timeout=2.0)
                    except subprocess.TimeoutExpired:
                        pass
                    value = {
                        "status": "TIMEOUT", "variant": "F4_BLOCKING", "instance": 49,
                        "position": task["position"], "timeout_seconds": args.timeout_seconds,
                        "process_wall_seconds": elapsed,
                        "process_cpu_seconds": last_progress.get("process_cpu_seconds", metrics.get("cpu_seconds")),
                        "peak_working_set_mb": last_progress.get("peak_working_set_mb", state["peak_sampled_mb"]),
                        "last_completed_progress": last_progress,
                        "terminated_process_tree_pids": killed_pids,
                        "fitness_assigned": False,
                        "native_backend": build_manifest["binary_sha256"],
                        "finished_unix": time.time(),
                    }
                    atomic_json(Path(task["result"]), value)
                    atomic_json(Path(task["progress"]), value)
                    task["status"] = "TIMEOUT"
                    task["elapsed_seconds"] = elapsed
                    task["process_cpu_seconds_at_timeout"] = value["process_cpu_seconds"]
                    task["last_completed_batches"] = last_progress.get("completed_batches")
                    worker_log_handles.pop(key).close()
                    active.pop(key)
                    print(json.dumps({"key": key, "status": "TIMEOUT",
                                      "elapsed_seconds": elapsed,
                                      "completed_batches": task["last_completed_batches"]},
                                     separators=(",", ":")), flush=True)

            progress = {
                "schema": "gpdp-i49-f4-blocking-progress-v1",
                "variant": "F4_BLOCKING", "worker_limit": 12,
                "timeout_seconds_per_rollout": 7200,
                "selected_case_count": len(tasks),
                "is_subset_preflight": bool(args.only_positions),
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
                time.sleep(args.poll_seconds)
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
                "status": "INTERRUPTED", "position": task["position"],
                "last_completed_progress": last_progress, "fitness_assigned": False,
                "finished_unix": time.time(),
            })
            task["status"] = "INTERRUPTED"
            worker_log_handles.pop(key).close()
        raise
    finally:
        for handle in worker_log_handles.values():
            handle.close()

    final = {"schema": "gpdp-i49-f4-blocking-progress-v1", "variant": "F4_BLOCKING",
             "worker_limit": 12, "timeout_seconds_per_rollout": 7200,
             "selected_case_count": len(tasks),
             "is_subset_preflight": bool(args.only_positions),
             "wall_seconds": time.perf_counter() - started,
             "completed_pass": sum(row["status"] == "PASS" for row in tasks),
             "timeouts": sum(row["status"] == "TIMEOUT" for row in tasks),
             "incomplete": sum(row["status"] != "PASS" for row in tasks),
             "running": 0, "queued": 0, "tasks": tasks}
    atomic_json(progress_file, final)
    return 0 if final["completed_pass"] == len(tasks) and final["incomplete"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
