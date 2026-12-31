"""Pause active F4_BLOCKING workers for a short thermal cooldown.

The scheduler and rollout workers remain alive. Only worker processes whose
PIDs are published by their own progress JSON are suspended, then resumed.
Cooldown time remains part of the scheduler's wall-clock timeout.
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import psutil


def read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def log_event(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(value, ensure_ascii=False) + "\n")
        stream.flush()


def active_workers(snapshot: dict, root: Path) -> list[dict]:
    workers: list[dict] = []
    for task in snapshot.get("tasks", []):
        if task.get("status") != "RUNNING" or not task.get("progress"):
            continue
        progress_path = Path(task["progress"])
        if not progress_path.is_absolute():
            progress_path = root / progress_path
        progress = read_json(progress_path)
        if not progress or progress.get("status") != "RUNNING":
            continue
        pid = progress.get("pid")
        if not isinstance(pid, int):
            continue
        try:
            process = psutil.Process(pid)
            cmdline = " ".join(process.cmdline()).lower()
            if "run_blocking_rollout.py" not in cmdline:
                continue
            workers.append({
                "case": task.get("key"),
                "pid": pid,
                "elapsed_process_seconds": progress.get("elapsed_process_seconds"),
                "completed_batches": progress.get("completed_batches"),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return workers


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-root", type=Path, required=True)
    parser.add_argument("--every-seconds", type=float, default=1800.0)
    parser.add_argument("--cooldown-seconds", type=float, default=180.0)
    parser.add_argument("--poll-seconds", type=float, default=5.0)
    args = parser.parse_args()
    root = args.results_root.resolve()
    progress_file = root / "progress.json"
    events_file = root / "cooldown_events.jsonl"
    next_wall_threshold = args.every_seconds

    while True:
        snapshot = read_json(progress_file)
        if not snapshot:
            time.sleep(args.poll_seconds)
            continue

        wall_seconds = float(snapshot.get("wall_seconds", 0.0))
        if snapshot.get("running", 0) == 0 and snapshot.get("queued", 0) == 0:
            return 0
        if wall_seconds < next_wall_threshold:
            time.sleep(args.poll_seconds)
            continue

        workers = active_workers(snapshot, root)
        event_id = {
            "event": "cooldown_start",
            "utc": datetime.now(timezone.utc).isoformat(),
            "benchmark_wall_seconds": wall_seconds,
            "cooldown_seconds": args.cooldown_seconds,
            "worker_count": len(workers),
            "workers": workers,
        }
        suspended: list[int] = []
        errors: list[str] = []
        for worker in workers:
            pid = worker["pid"]
            try:
                process = psutil.Process(pid)
                process.suspend()
                suspended.append(pid)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.Error) as exc:
                errors.append(f"pid {pid}: {type(exc).__name__}: {exc}")

        if errors:
            for pid in suspended:
                try:
                    psutil.Process(pid).resume()
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.Error):
                    pass
            log_event(events_file, {
                **event_id,
                "event": "cooldown_skipped",
                "reason": "could not suspend every validated worker",
                "errors": errors,
            })
            next_wall_threshold = wall_seconds + args.every_seconds
            time.sleep(args.poll_seconds)
            continue

        log_event(events_file, {**event_id, "suspended_pids": suspended})
        time.sleep(args.cooldown_seconds)
        resume_errors: list[str] = []
        for pid in suspended:
            try:
                process = psutil.Process(pid)
                if process.is_running():
                    process.resume()
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.Error) as exc:
                resume_errors.append(f"pid {pid}: {type(exc).__name__}: {exc}")

        after = read_json(progress_file) or {}
        log_event(events_file, {
            "event": "cooldown_end",
            "utc": datetime.now(timezone.utc).isoformat(),
            "benchmark_wall_seconds": after.get("wall_seconds"),
            "cooldown_seconds": args.cooldown_seconds,
            "resumed_pids": suspended,
            "resume_errors": resume_errors,
        })
        next_wall_threshold = float(after.get("wall_seconds", wall_seconds)) + args.every_seconds


if __name__ == "__main__":
    raise SystemExit(main())
