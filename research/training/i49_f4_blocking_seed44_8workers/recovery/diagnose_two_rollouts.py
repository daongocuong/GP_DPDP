"""Run each still-missing G1 evaluation once, concurrently, with no hard timeout."""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sqlite3
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


PACKAGE = Path(os.environ["GP_DPDP_PACKAGE_ROOT"]).resolve()
RUN_DIR = PACKAGE / "I49_F4_BLOCKING_seed44_M20"
SOURCE = PACKAGE / "source"
DATA = PACKAGE / "data"
sys.path.insert(0, str(RUN_DIR))
import round_a_runner as runner  # noqa: E402


def write_json(path: Path, value):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False, default=str) + "\n", encoding="utf-8")
    tmp.replace(path)


def main():
    runner.OUT = RUN_DIR
    runner.FEATURE_SETS = ("F4",)
    runner.GP_SEEDS = (44,)
    partition = runner.setup_runtime(SOURCE, DATA, RUN_DIR)
    config = runner.read_json(RUN_DIR / "config.json")
    manifest = runner.read_json(RUN_DIR / "manifest.json")
    contexts = config["feature_context_hashes"]
    runner._RUN_CONTEXTS = contexts
    gp = runner._E04.gp
    limits = runner._E04.LIMITS

    db = runner.open_db(RUN_DIR / "ledger.sqlite")
    checkpoint = runner.checkpoint_for(db, "F4_seed44")
    if checkpoint is None or checkpoint["next_generation"] != 1:
        raise RuntimeError("Expected the exact G1 recovery checkpoint")
    requests = []
    for position in (38, 86):
        row = db.execute(
            "SELECT p.pair_hash,p.eval_key,q.hash_s,q.hash_r "
            "FROM positions p JOIN pairs q ON q.run_id=p.run_id AND q.pair_hash=p.pair_hash "
            "WHERE p.run_id='F4_seed44' AND p.generation=1 AND p.position=?",
            (position,),
        ).fetchone()
        if row is None:
            raise RuntimeError(f"G1_P{position} does not exist in SQLite")
        pair_hash, registered_key, hash_s, hash_r = row
        if db.execute("SELECT 1 FROM evaluations WHERE eval_key=?", (registered_key,)).fetchone():
            raise RuntimeError(f"G1_P{position} already has fitness; refusing duplicate evaluation")
        pair = (
            runner.load_active_tree(db, "F4_seed44", "S", hash_s, "F4", gp, limits),
            runner.load_active_tree(db, "F4_seed44", "R", hash_r, "F4", gp, limits),
        )
        entry = runner.task_for_eval("F4", 44, pair, contexts, gp, limits, "train")
        if entry["key"] != registered_key:
            raise RuntimeError(f"G1_P{position} key mismatch; no evaluation dispatched")
        requests.append({"position": position, "pair_hash": pair_hash, "entry": entry})

    if len({x["entry"]["key"] for x in requests}) != 2:
        raise RuntimeError("P38 and P86 must be distinct evaluation keys")
    progress_rows = runner._load_csv(RUN_DIR / "progress.csv")
    progress_path = RUN_DIR / "progress.csv"
    progress_state = {
        "runner_started": time.perf_counter(),
        "run_id": "F4_seed44",
        "config": "F4",
        "gp_seed": 44,
        "generation": 1,
    }
    sampler = runner.ProgressSampler()
    ram = runner._E04.WinMonitor()
    ram.start()
    output = Path(__file__).with_name("diagnostic_dispatch.json")
    dispatch = {
        "status": "RUNNING",
        "started_utc": runner.utc_now(),
        "run_id": "I49_F4_BLOCKING_seed44_M20",
        "generation": 1,
        "positions": [
            {"position": x["position"], "pair_hash": x["pair_hash"], "eval_key": x["entry"]["key"]}
            for x in requests
        ],
        "workers": 2,
        "timeout_seconds": None,
        "retry_policy": "no retry; prior three timeout attempts already exist for each exact key",
        "config_hash": manifest["config_hash"],
        "context_hash": contexts["F4"]["sha256"],
        "simulator_seed": 0,
        "partition_orders_sha256": partition["partition_orders_sha256"],
    }
    write_json(output, dispatch)
    results = None
    error = None
    try:
        with ProcessPoolExecutor(
            max_workers=2,
            mp_context=mp.get_context("spawn"),
            initializer=runner.worker_init,
            initargs=(str(SOURCE), str(DATA), str(RUN_DIR)),
        ) as pool:
            results, fresh, hits, retries, task_times, eval_wall = runner.run_eval_batch(
                pool,
                db,
                [x["entry"] for x in requests],
                partition,
                "train",
                progress_state,
                sampler,
                ram,
                2,
                time.perf_counter(),
                progress_rows,
                progress_path,
            )
        by_key = {row["eval_key"]: row for row in results}
        dispatch.update({
            "status": "COMPLETE",
            "completed_utc": runner.utc_now(),
            "fresh_rollouts": fresh,
            "cache_hits": hits,
            "retry_count": sum(retries.values()),
            "evaluation_wall_seconds": eval_wall,
            "results": [
                {
                    "position": item["position"],
                    "pair_hash": item["pair_hash"],
                    "eval_key": item["entry"]["key"],
                    "J": by_key[item["entry"]["key"]]["J_recalculated"],
                    "distance_km": by_key[item["entry"]["key"]]["total_distance_km"],
                    "delay_seconds": by_key[item["entry"]["key"]]["total_delay_seconds"],
                    "late_orders": by_key[item["entry"]["key"]]["late_original_orders"],
                    "elapsed_seconds": by_key[item["entry"]["key"]]["elapsed_seconds"],
                    "audit_status": by_key[item["entry"]["key"]]["audit_status"],
                    "audit_decisions": by_key[item["entry"]["key"]]["audit_decisions"],
                    "candidate_count": by_key[item["entry"]["key"]]["feature_diagnostics"]["candidate_count"],
                    "sequencing_evaluations": by_key[item["entry"]["key"]]["feature_diagnostics"]["sequencing_evaluations"],
                    "routing_evaluations": by_key[item["entry"]["key"]]["feature_diagnostics"]["routing_evaluations"],
                }
                for item in requests
            ],
        })
    except BaseException as exc:
        error = f"{type(exc).__name__}: {exc}"
        dispatch.update({"status": "FAILED_OR_INTERRUPTED", "ended_utc": runner.utc_now(), "error": error})
        raise
    finally:
        ram.stop()
        db.close()
        write_json(output, dispatch)


if __name__ == "__main__":
    mp.freeze_support()
    main()
