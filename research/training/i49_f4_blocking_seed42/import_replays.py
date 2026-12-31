#!/usr/bin/env python3
"""Re-key only exact, audited F4_BLOCKING G0 rollouts into the new run ledger."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import sqlite3
import sys
from pathlib import Path


EXPECTED_NATIVE_HASHES = {
    "f4batch.cp313-win_amd64.pyd": "1ce4c957b9f926cd0f82cfab3d0a5c579240416e4d659b8e5ac4c56df4466bbe",
    "fast_forecast.cp313-win_amd64.pyd": "5f4ad75989a1d4c1f8ac7d9141f347af78770dbab7fdb605180acb1b5ee67212",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_run_module(run_root: Path):
    sys.path.insert(0, str(run_root))
    spec = importlib.util.spec_from_file_location("isolated_training_run", run_root / "run.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load isolated run.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--benchmark-root", type=Path, required=True,
                        help="research/optimization/i49_f4_blocking/benchmark")
    args = parser.parse_args()
    run_root = args.run_root.resolve()
    source_root = args.source_root.resolve()
    data_root = args.data_root.resolve()
    benchmark_root = args.benchmark_root.resolve()
    output_path = run_root / "imports_from_f4_blocking.json"
    if output_path.is_file():
        prior = json.loads(output_path.read_text(encoding="utf-8"))
        if prior.get("status") == "PASS":
            print(json.dumps(prior, indent=2))
            return 0

    preflight_path = run_root / "preflight_checks.json"
    preflight = json.loads(preflight_path.read_text(encoding="utf-8"))
    if preflight.get("status") != "PASS" or preflight.get("physical_rollout_attempts") != 0:
        raise RuntimeError("Simulator-free 12-worker preflight must pass before importing replays")
    native = json.loads((run_root / "native_build_manifest.json").read_text(encoding="utf-8"))
    if native.get("binary_hashes") != EXPECTED_NATIVE_HASHES:
        raise RuntimeError("Run native manifest differs from F4_BLOCKING evidence")

    integrity = json.loads((benchmark_root / "result_integrity.json").read_text(encoding="utf-8"))
    if integrity.get("passed") is not True or integrity.get("results_checked") != 20:
        raise RuntimeError("Saved F4_BLOCKING result integrity report is not PASS for all 20 cases")
    for case in integrity.get("checks_per_case", []):
        checks = case.get("checks", {})
        if not checks or not all(value is True for value in checks.values()):
            raise RuntimeError(f"Saved result integrity failed for {case.get('case')}")

    run = load_run_module(run_root)
    config, gp_seed = run.cfg()
    if int(gp_seed) != 42 or config.get("instance") != 49 or config.get("feature_set") != "F4":
        raise RuntimeError("Training run configuration is not I49/F4/seed42")
    runner = run.configure(gp_seed)
    prepared = runner.prepare_protocol_and_manifest(source_root, data_root, run_root)
    partition, _, _, _, _, _, _, config_hash, contexts, _, initial_locations_hash = prepared
    if partition.get("partition_orders_sha256") != "4e44efad92718d080146e4464695c8b5999f3905b82911e8c4e633ba0d0baefc":
        raise RuntimeError("Prepared Train75 payload differs from pinned I49 evidence")
    if (partition.get("orders_count"), partition.get("items"), partition.get("fleet_count")) != (2250, 4796, 100):
        raise RuntimeError("Prepared Train75 counts do not match I49 evidence")

    state = runner._ADAPTER_STATE
    state.update({"feature_set": "F4", "serial_role": "R", "active_role": "S", "role_queue": [], "job": None})
    pairs, _, _ = runner.make_initial_population("F4", gp_seed, runner._E04.gp, runner._E04.LIMITS, state)
    entries = [runner.task_for_eval("F4", gp_seed, pair, contexts, runner._E04.gp, runner._E04.LIMITS, "train")
               for pair in pairs]
    by_tree_hashes = {}
    for position, entry in enumerate(entries):
        key = tuple(entry["hashes"])
        by_tree_hashes.setdefault(key, []).append((position, entry))

    results_dir = benchmark_root / "F4_BLOCKING" / "results"
    integrity_by_case = {row["case"]: row for row in integrity["checks_per_case"]}
    csv_rows = list(csv.DictReader((benchmark_root / "rollout_results.csv").open("r", encoding="utf-8-sig", newline="")))
    csv_by_case = {f"P{int(row['position']):02d}": row for row in csv_rows}
    staged = []
    observed_cases = set()
    for path in sorted(results_dir.glob("P*.json")):
        case = path.stem
        if case not in integrity_by_case or case not in csv_by_case:
            continue
        result = json.loads(path.read_text(encoding="utf-8-sig"))
        row = csv_by_case[case]
        checks = integrity_by_case[case]["checks"]
        if not all(checks.values()):
            raise RuntimeError(f"Integrity check did not pass for {case}")
        hashes = tuple(result.get("tree_hashes_ordered", ()))
        matches = by_tree_hashes.get(hashes, [])
        if not matches:
            continue
        if len(matches) != 1:
            raise RuntimeError(f"G0 contains duplicate task hash mapping for {case}")
        position, entry = matches[0]
        if row.get("F4_BLOCKING_status") != "PASS" or row.get("audit_status") != "PASS":
            raise RuntimeError(f"Rollout table status is not PASS for {case}")
        if row.get("native_f4batch_sha256") != EXPECTED_NATIVE_HASHES["f4batch.cp313-win_amd64.pyd"]:
            raise RuntimeError(f"F4_BLOCKING f4batch digest mismatch for {case}")
        if row.get("native_fast_forecast_sha256") != EXPECTED_NATIVE_HASHES["fast_forecast.cp313-win_amd64.pyd"]:
            raise RuntimeError(f"F4_BLOCKING fast_forecast digest mismatch for {case}")
        if result.get("eval_key") != row.get("replay_eval_key"):
            raise RuntimeError(f"Saved replay key mismatch for {case}")
        if row.get("pair_hash") != entry["pair_hash"]:
            raise RuntimeError(f"G0 pair hash mismatch for {case}")
        if result.get("instance") != 49 or result.get("seed_gp") != 42 or result.get("simulator_seed") != 0:
            raise RuntimeError(f"Instance or seed mismatch for {case}")
        if result.get("partition") != "train" or result.get("orders_sha256") != partition["partition_orders_sha256"]:
            raise RuntimeError(f"Train75 partition mismatch for {case}")
        if result.get("initial_locations_sha256") != initial_locations_hash:
            raise RuntimeError(f"Initial fleet locations differ for {case}")
        if result.get("audit_status") != "PASS" or not result.get("decision_signature_sha256"):
            raise RuntimeError(f"Audit/signature evidence missing for {case}")
        source_result_sha256 = sha256(path)
        rekeyed = json.loads(json.dumps(result))
        rekeyed["eval_key"] = entry["key"]
        runner.validate_rollout_result(rekeyed, entry["key"], partition, entry["hashes"])
        staged.append({
            "case": case,
            "current_g0_positions": [position],
            "old_replay_eval_key": result["eval_key"],
            "new_training_eval_key": entry["key"],
            "pair_hash": entry["pair_hash"],
            "tree_hashes_ordered": list(hashes),
            "source_result_sha256": source_result_sha256,
            "source_csv_row_position": int(row["position"]),
            "runtime_seconds": result.get("elapsed_seconds"),
            "audit_status": result.get("audit_status"),
            "decision_signature_sha256": result.get("decision_signature_sha256"),
            "validation": "PASS",
            "entry": entry,
            "result": rekeyed,
        })
        observed_cases.add(case)

    db_path = run_root / "ledger.sqlite"
    db = runner.open_db(db_path)
    if db.execute("SELECT COUNT(*) FROM runs").fetchone()[0] != 0:
        db.close()
        raise RuntimeError("Training checkpoint already exists; refusing to import after training started")
    imported = []
    for item in staged:
        entry = item.pop("entry")
        result = item.pop("result")
        existing = runner.fetch_eval(db, entry["key"])
        if existing is None:
            runner.save_eval_result(db, entry, result, "train")
        else:
            runner.validate_rollout_result(existing, entry["key"], partition, entry["hashes"])
        db.commit()
        check_result = runner.fetch_eval(db, entry["key"])
        runner.validate_rollout_result(check_result, entry["key"], partition, entry["hashes"])
        imported.append(item)
    integrity_after = db.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity_after != "ok":
        db.close()
        raise RuntimeError(f"New run ledger integrity check failed: {integrity_after}")
    db.close()

    record = {
        "schema": "gpdp-i49-f4-blocking-rekey-import-v1",
        "status": "PASS",
        "created_by": "import_replays.py",
        "run_root": str(run_root),
        "ledger_path": str(db_path),
        "source_results_root": str(results_dir),
        "result_integrity_sha256": sha256(benchmark_root / "result_integrity.json"),
        "rollout_results_csv_sha256": sha256(benchmark_root / "rollout_results.csv"),
        "native_build_manifest_sha256": sha256(run_root / "native_build_manifest.json"),
        "train75_payload_sha256": partition["partition_orders_sha256"],
        "initial_locations_sha256": initial_locations_hash,
        "candidate_cases_examined": len(list(results_dir.glob("P*.json"))),
        "matched_and_rekeyed_count": len(imported),
        "unmatched_cases_will_be_evaluated_by_training": sorted(set(integrity_by_case) - observed_cases),
        "old_83_successes_imported": 0,
        "historical_ledger_modified": False,
        "ledger_integrity_after_import": integrity_after,
        "entries": imported,
    }
    output_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in record.items() if k != "entries"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
