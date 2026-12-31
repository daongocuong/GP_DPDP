#!/usr/bin/env python3
"""Run preflight, exact G0 replay import, then train or resume the I49 seed."""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def locked_file(path: Path):
    import msvcrt

    stream = path.open("a+b")
    if path.stat().st_size == 0:
        stream.write(b"\0")
        stream.flush()
    stream.seek(0)
    try:
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        stream.close()
        raise RuntimeError(f"Training launcher already holds {path}") from None
    return stream


def unlock_file(stream) -> None:
    import msvcrt

    stream.seek(0)
    msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
    stream.close()


def checkpoint_exists(run_root: Path) -> bool:
    db_path = run_root / "ledger.sqlite"
    if not db_path.is_file():
        return False
    uri = db_path.resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as db:
        has_table = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='runs'").fetchone()
        if not has_table:
            return False
        return db.execute("SELECT 1 FROM runs WHERE run_id='F4_seed42'").fetchone() is not None


def run_logged(command: list[str], run_root: Path, env: dict[str, str], log) -> None:
    log.write(f"\n[{utc_now()}] COMMAND {json.dumps(command)}\n")
    log.flush()
    completed = subprocess.run(command, cwd=run_root, env=env, stdout=log, stderr=subprocess.STDOUT)
    log.write(f"[{utc_now()}] EXIT_CODE {completed.returncode}\n")
    log.flush()
    if completed.returncode:
        raise subprocess.CalledProcessError(completed.returncode, command)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--benchmark-root", type=Path, required=True)
    parser.add_argument("--mode", choices=("auto", "train", "resume"), default="auto")
    args = parser.parse_args()
    run_root = args.run_root.resolve()
    source_root = args.source_root.resolve()
    data_root = args.data_root.resolve()
    workspace_root = args.workspace_root.resolve()
    benchmark_root = args.benchmark_root.resolve()
    if not run_root.is_dir():
        raise FileNotFoundError(run_root)
    if not (run_root / "run.py").is_file():
        raise FileNotFoundError(run_root / "run.py")

    lock = locked_file(run_root.parent / (run_root.name + ".launcher.lock"))
    log_path = run_root / "launcher.log"
    state_path = run_root / "launcher_state.json"
    env = dict(os.environ)
    env.update({
        "GP_DPDP_WORKSPACE_ROOT": str(workspace_root),
        "GP_DPDP_SOURCE_ROOT": str(source_root),
        "GP_DPDP_DATA_ROOT": str(data_root),
        "PYTHONDONTWRITEBYTECODE": "1",
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "NUMEXPR_NUM_THREADS": "1",
    })
    py = sys.executable
    support_root = Path(__file__).resolve().parent
    state = {"status": "STARTING", "started_utc": utc_now(), "launcher_pid": os.getpid(),
             "run_root": str(run_root), "workers": 12, "mode_requested": args.mode}
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    try:
        with log_path.open("a", encoding="utf-8", buffering=1) as log:
            preflight_path = run_root / "preflight_checks.json"
            preflight_pass = False
            if preflight_path.is_file():
                try:
                    preflight = json.loads(preflight_path.read_text(encoding="utf-8"))
                    preflight_pass = preflight.get("status") == "PASS" and preflight.get("physical_rollout_attempts") == 0
                except (OSError, json.JSONDecodeError):
                    preflight_pass = False
            if not preflight_pass:
                run_logged([py, "-B", str(run_root / "run.py"), "--mode", "preflight-only", "--workers", "12",
                            "--source-root", str(source_root), "--data-root", str(data_root)], run_root, env, log)
            import_path = run_root / "imports_from_f4_blocking.json"
            if not import_path.is_file():
                run_logged([py, "-B", str(support_root / "import_replays.py"),
                            "--run-root", str(run_root), "--source-root", str(source_root),
                            "--data-root", str(data_root), "--benchmark-root", str(benchmark_root)], run_root, env, log)

            completed_path = run_root / "complete.json"
            if completed_path.is_file():
                complete = json.loads(completed_path.read_text(encoding="utf-8"))
                if complete.get("audit") == "PASS":
                    state.update({"status": "ALREADY_COMPLETE", "completed_utc": utc_now()})
                    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
                    return 0

            has_checkpoint = checkpoint_exists(run_root)
            mode = args.mode
            if mode == "auto":
                mode = "resume" if has_checkpoint else "train"
            if mode == "resume" and not has_checkpoint:
                raise RuntimeError("Resume requested but no F4_seed42 generation checkpoint exists")
            if mode == "train" and has_checkpoint:
                raise RuntimeError("Training checkpoint exists; use --mode resume or auto")
            state.update({"status": "TRAINING", "training_mode": mode, "training_started_utc": utc_now()})
            state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
            command = [py, "-B", str(run_root / "run.py"), "--mode", mode, "--workers", "12",
                       "--source-root", str(source_root), "--data-root", str(data_root)]
            run_logged(command, run_root, env, log)
            complete = json.loads(completed_path.read_text(encoding="utf-8")) if completed_path.is_file() else {}
            state.update({"status": "COMPLETE" if complete.get("audit") == "PASS" else "STOPPED_WITHOUT_FULL_SEED_PASS",
                          "completed_utc": utc_now(), "audit": complete.get("audit"),
                          "run_exit_code": 0})
            state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
            return 0 if state["status"] == "COMPLETE" else 2
    except BaseException as exc:
        state.update({"status": "ERROR_OR_INTERRUPTED", "updated_utc": utc_now(),
                      "error_type": type(exc).__name__, "error": str(exc)[:3000]})
        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        raise
    finally:
        unlock_file(lock)


if __name__ == "__main__":
    raise SystemExit(main())
