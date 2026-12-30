"""Resumable 16-process E0 or E2-A full-rollout benchmark scheduler."""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path


SELECTION = {
    17: (12, 41, 86, 87, 0),
    41: (12, 38, 41, 42, 86, 17, 54, 87, 28, 0),
    49: (12, 38, 41, 42, 86, 17, 54, 87, 28, 0),
    57: (12, 38, 41, 42, 86, 17, 54, 87, 28, 0),
}


def read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ProcessLookupError):
        return False


def atomic_json(path: Path, value: dict) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=("E0", "E2A"), required=True)
    parser.add_argument("--build-runtime", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--trees-json", type=Path, required=True)
    parser.add_argument("--population-csv", type=Path, required=True)
    parser.add_argument("--results-root", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--poll-seconds", type=float, default=5.0)
    parser.add_argument("--max-tasks", type=int,
                        help="Run only the first N tasks in the configured priority order")
    parser.add_argument("--progress-file", type=Path,
                        help="Optional progress JSON path; defaults to <variant>/progress.json")
    args = parser.parse_args()
    if not 1 <= args.workers <= 16:
        raise ValueError("The benchmark worker limit must be between 1 and 16")

    build_runtime = args.build_runtime.resolve()
    source_root = args.source_root.resolve()
    data_root = args.data_root.resolve()
    trees_json = args.trees_json.resolve()
    population_csv = args.population_csv.resolve()
    root = args.results_root.resolve() / args.variant
    root.mkdir(parents=True, exist_ok=True)
    logs = root / "logs"
    logs.mkdir(exist_ok=True)
    measurements = root / "results"
    measurements.mkdir(exist_ok=True)
    script = Path(__file__).with_name("full_rollout_one.py")
    tasks = [(instance, position) for instance, positions in SELECTION.items() for position in positions]
    if args.variant == "E2A":
        critical = [(49, 38), (49, 41), (49, 42),
                    (57, 38), (57, 41), (57, 42)]
        large_remaining = [(instance, position)
                           for position in SELECTION[49]
                           if position not in (38, 41, 42)
                           for instance in (49, 57)]
        small_instances = [(instance, position)
                           for instance in (41, 17)
                           for position in SELECTION[instance]]
        tasks = critical + large_remaining + small_instances
    matrix_task_count = len(tasks)
    if args.max_tasks is not None:
        if not 1 <= args.max_tasks <= matrix_task_count:
            raise ValueError(f"--max-tasks must be between 1 and {matrix_task_count}")
        tasks = tasks[:args.max_tasks]
    scheduled_task_count = len(tasks)
    task_scope = "priority-prefix" if scheduled_task_count < matrix_task_count else "full-matrix"
    progress_path = (args.progress_file.resolve() if args.progress_file
                     else root / "progress.json")
    progress_path.parent.mkdir(parents=True, exist_ok=True)
    attempts: dict[str, int] = {}
    active: dict[str, tuple[subprocess.Popen | None, int, Path | None]] = {}
    started = time.perf_counter()
    task_rows = []
    for instance, position in tasks:
        key = f"I{instance}_p{position:02d}"
        out = measurements / f"{key}.json"
        prior = read_json(out)
        if prior and prior.get("status") == "PASS":
            task_rows.append({"key": key, "instance": instance, "position": position,
                              "status": "PASS", "result": str(out)})
            continue
        if (prior and prior.get("status") == "RUNNING"
                and int(prior.get("pid", -1)) > 0 and pid_alive(int(prior["pid"]))):
            active[key] = (None, int(prior["pid"]), out)
            task_rows.append({"key": key, "instance": instance, "position": position,
                              "status": "RUNNING_ADOPTED", "result": str(out)})
        else:
            task_rows.append({"key": key, "instance": instance, "position": position,
                              "status": "QUEUED", "result": str(out)})

    queue = [row for row in task_rows if row["status"] == "QUEUED"]
    # Children that were alive when a parent was interrupted count toward the
    # same global 16-worker cap and are adopted until they atomically finish.
    while queue or active:
        while queue and len(active) < args.workers:
            row = queue.pop(0)
            key, instance, position = row["key"], row["instance"], row["position"]
            output = Path(row["result"])
            log_path = logs / f"{key}.log"
            cmd = [sys.executable, "-B", str(script), "--build-runtime", str(build_runtime),
                   "--source-root", str(source_root), "--data-root", str(data_root),
                   "--instance", str(instance), "--position", str(position),
                   "--trees-json", str(trees_json), "--population-csv", str(population_csv),
                   "--output", str(output.resolve()), "--variant", args.variant]
            log_stream = log_path.open("ab")
            process = subprocess.Popen(cmd, stdout=log_stream, stderr=subprocess.STDOUT,
                                       cwd=build_runtime)
            log_stream.close()
            active[key] = (process, process.pid, log_path)
            row["status"] = "RUNNING"
            attempts[key] = attempts.get(key, 0) + 1
        for key, (process, pid, _) in list(active.items()):
            if process is not None and process.poll() is not None:
                active.pop(key)
                out = measurements / f"{key}.json"
                value = read_json(out) or {}
                row = next(x for x in task_rows if x["key"] == key)
                row["status"] = value.get("status", "INCOMPLETE")
                row["return_code"] = process.returncode
                if value.get("status") != "PASS":
                    row["error"] = value.get("error", "child exited without PASS")
            elif process is None:
                value = read_json(measurements / f"{key}.json") or {}
                if value.get("status") in ("PASS", "INCOMPLETE") or not pid_alive(pid):
                    active.pop(key)
                    row = next(x for x in task_rows if x["key"] == key)
                    row["status"] = value.get("status", "INCOMPLETE")
                    if row["status"] != "PASS":
                        row["error"] = value.get("error", "adopted child exited before a PASS result")
        progress = {"schema": "gpdp-full-rollout-progress-v1", "variant": args.variant,
                    "worker_limit": args.workers, "wall_seconds": round(time.perf_counter() - started, 3),
                    "task_scope": task_scope, "matrix_task_count": matrix_task_count,
                    "scheduled_task_count": scheduled_task_count,
                    "completed_pass": sum(x["status"] == "PASS" for x in task_rows),
                    "incomplete": sum(x["status"] == "INCOMPLETE" for x in task_rows),
                    "running": len(active), "queued": len(queue), "tasks": task_rows}
        atomic_json(progress_path, progress)
        print(json.dumps({k: progress[k] for k in ("variant", "completed_pass", "incomplete", "running", "queued", "wall_seconds")},
                         separators=(",", ":")), flush=True)
        if queue or active:
            time.sleep(args.poll_seconds)

    final = {"schema": "gpdp-full-rollout-progress-v1", "variant": args.variant,
             "worker_limit": args.workers, "wall_seconds": round(time.perf_counter() - started, 3),
             "task_scope": task_scope, "matrix_task_count": matrix_task_count,
             "scheduled_task_count": scheduled_task_count,
             "completed_pass": sum(x["status"] == "PASS" for x in task_rows),
             "incomplete": sum(x["status"] != "PASS" for x in task_rows), "running": 0, "queued": 0,
             "tasks": task_rows}
    atomic_json(progress_path, final)
    print(json.dumps({k: final[k] for k in ("variant", "completed_pass", "incomplete", "wall_seconds")},
                     separators=(",", ":")), flush=True)
    return 0 if final["incomplete"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
