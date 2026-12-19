"""Post-hoc Test25 scoring for the saved F4 Depth-matched Top5 candidate pairs.

This script never invokes the GP trainer. Existing champion Test25 rollouts are
reused only when the candidate tree hashes, test payload, simulator seed and
initial-location hash match. All other pairs are scored with an isolated copy
of the pinned F4 evaluator so historical training artifacts remain untouched.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from decimal import Decimal

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
WORKSPACE = REPO.parent
TRAIN_ROOT = WORKSPACE / "experiments/training/F4-DepthMatched-D2-4_r01"
SOURCE = WORKSPACE / "reports/benchmarks/new10_windows_release/work/source"
DATA = WORKSPACE / "datasets/huawei-xingtian/benchmark"
SIM = REPO / "dvrpsim"
SIM_PYTHON = SIM / ".venv/Scripts/python.exe"
VNSME_VENDOR = WORKSPACE / "experiments/evaluation/VNSME_I10_Test25_20261219_012918328/vnsme_build"
VNSME_RUNNER = REPO / "research/results/f4_routing_feature_ablation/run_vnsme.py"
VNSME_PRIOR = REPO / "research/results/f4_routing_feature_ablation/vnsme"
CORR = REPO / "research/results/f4_depthmatched_train_test_correlation"
CHAMPION_RESULTS = REPO / "reports/f4_depthmatched_20261218/multinstance_test25/results.csv"
CHAMPION_TRAIN = REPO / "reports/f4_depthmatched_20261218/multinstance_test25/train_results.csv"
INVENTORY = HERE / "top5_candidate_inventory.jsonl"
RESULTS_DIR = HERE / "instance_results"
TEST_PAYLOAD_DIR = HERE / "test_payloads"
VNSME_DIR = HERE / "vnsme"

sys.path.insert(0, str(REPO / "scripts"))
import resume_f4_depthmatched_i1_i16 as batch  # noqa: E402


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def write_csv(path: Path, rows):
    if not rows:
        raise ValueError(f"Cannot write an empty CSV: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def number(value):
    return Decimal(str(value))


def to_float(value):
    return float(Decimal(str(value)))


def expected_run_ids():
    return {
        f"F4_DMD24_I{i:02d}_seed{s}_M{m:02d}"
        for i in range(1, 17) for s in range(42, 47) for m in (5, 10)
    }


def validate_inventory():
    source_rows = read_csv(CORR / "top5_train_candidates.csv")
    champion_rows = read_csv(CHAMPION_RESULTS)
    train_rows = {row["run_id"]: row for row in read_csv(CHAMPION_TRAIN)}
    champions = {row["run_id"]: row for row in champion_rows}
    if len(source_rows) != 800 or len(champions) != 160 or set(champions) != expected_run_ids():
        raise RuntimeError("Saved Top5/champion table does not contain the expected 800/160 rows")
    if any(row["audit"] != "PASS" or row["attempt_status"] != "PASS" for row in champion_rows):
        raise RuntimeError("A saved champion Test25 row did not pass audit")

    expected_pair = {(i, seed, mutation) for i in range(1, 17) for seed in range(42, 47) for mutation in ("0.05", "0.1")}
    observed_pair = {(int(r["instance"]), int(r["seed"]), str(float(r["mutation"]))) for r in source_rows}
    if observed_pair != expected_pair:
        raise RuntimeError("Top5 coverage differs from I01-I16 × mutation 5%/10% × seeds 42-46")
    by_run = {}
    for row in source_rows:
        by_run.setdefault(row["run_id"], []).append(row)
    if set(by_run) != expected_run_ids() or any(len(group) != 5 for group in by_run.values()):
        raise RuntimeError("Top5 source rows do not provide exactly five candidates per training run")

    inventory = []
    exact_rank1_champion = 0
    all_equal_train_j = 0
    for run_id in sorted(by_run):
        run_dir = TRAIN_ROOT / run_id
        batch.verify_snapshot(run_dir)
        if not batch.completed(run_dir):
            raise RuntimeError(f"Training completion evidence failed: {run_dir}")
        config = batch.read(run_dir / "run_config.json")
        control = batch.read(run_dir / "run_control_manifest.json")
        lock = batch.read(run_dir / "top5_selection_lock.json")
        manifest = batch.read(run_dir / "manifest.json")
        complete = batch.read(run_dir / "complete.json")
        if complete.get("top5_selection_lock_sha256") != batch.sha(run_dir / "top5_selection_lock.json"):
            raise RuntimeError(f"Top5 selection lock checksum mismatch: {run_id}")
        top5_path = run_dir / "top5_pairs.json"
        expected_artifact_sha = manifest.get("artifact_sha256", {}).get("top5_pairs.json")
        if expected_artifact_sha and batch.sha(top5_path) != expected_artifact_sha:
            raise RuntimeError(f"Top5 JSON checksum mismatch: {run_id}")
        top5 = batch.read(top5_path)
        entries = top5.get("entries", [])
        if len(entries) != 5 or config["feature_set"] != "F4" or config["simulator_seed"] != 0:
            raise RuntimeError(f"Unexpected Top5 count or F4 simulator configuration: {run_id}")
        if lock.get("validation_used") is not False or lock.get("test25_used") is not False:
            raise RuntimeError(f"Top5 source was selected using held-out/validation data: {run_id}")
        if not lock.get("candidate_source", "G0-G9").startswith("G0-G9"):
            raise RuntimeError(f"Unexpected Top5 generation scope: {run_id}")
        winner = champions[run_id]
        train = train_rows[run_id]
        if (config["test_payload_sha256"] != winner["orders_sha256"] or
                control["initial_locations_sha256"] != winner["initial_locations_sha256"] or
                int(config["gp_seed"]) != int(winner["gp_seed"]) or
                config["feature_set"] != winner["feature_set"]):
            raise RuntimeError(f"Champion and run configuration do not match: {run_id}")
        if str(config["mutation"]) != str(float(next(r["mutation"] for r in by_run[run_id]))):
            raise RuntimeError(f"Mutation mismatch between Top5 rows and run config: {run_id}")

        rows = sorted(by_run[run_id], key=lambda row: int(row["rank"]))
        if [int(row["rank"]) for row in rows] != [1, 2, 3, 4, 5]:
            raise RuntimeError(f"Ranks are incomplete: {run_id}")
        if len({number(row["train_J"]) for row in rows}) == 1:
            all_equal_train_j += 1
        for row, entry in zip(rows, entries):
            if int(entry["rank"]) != int(row["rank"]):
                raise RuntimeError(f"Rank order differs between saved CSV and JSON: {run_id}")
            pair = entry["pair_hash"]
            hash_s = entry["sequencing"]["sha256"]
            hash_r = entry["routing"]["sha256"]
            if (pair != row["pair_hash"] or hash_s != row["hash_s"] or hash_r != row["hash_r"] or
                    abs(number(entry["train_J"]) - number(row["train_J"])) > Decimal("1e-8") or
                    entry.get("audit") != "PASS"):
                raise RuntimeError(f"Saved Top5 metrics/hashes do not match source JSON: {run_id} rank {row['rank']}")
            candidate = dict(row)
            candidate.update(
                rank=int(row["rank"]), instance=int(row["instance"]), seed=int(row["seed"]),
                mutation=float(row["mutation"]), train_J=str(entry["train_J"]),
                hash_s=hash_s, hash_r=hash_r, pair_hash=pair,
                depth_s=int(entry["sequencing"]["depth"]), depth_r=int(entry["routing"]["depth"]),
                ast_s=entry["sequencing"]["ast"], ast_r=entry["routing"]["ast"],
                test_payload_sha256=config["test_payload_sha256"],
                initial_locations_sha256=control["initial_locations_sha256"],
                simulator_seed=int(config["simulator_seed"]), gp_seed=int(config["gp_seed"]),
                feature_set=config["feature_set"], source_train_J=train["train_J"],
                top5_lock_sha256=complete["top5_selection_lock_sha256"],
            )
            inventory.append(candidate)
        champion_hashes = (winner["hash_s"], winner["hash_r"])
        if (rows[0]["hash_s"], rows[0]["hash_r"]) == champion_hashes:
            exact_rank1_champion += 1

    if all_equal_train_j != 43:
        raise RuntimeError(f"Expected 43 all-Top5-equal Train J runs; found {all_equal_train_j}")
    if exact_rank1_champion != 160:
        raise RuntimeError(f"Top5 rank 1 is not the saved champion in all runs ({exact_rank1_champion}/160)")

    payload_lines = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in inventory)
    if INVENTORY.exists() and INVENTORY.read_text(encoding="utf-8") != payload_lines:
        raise RuntimeError("Existing candidate inventory differs; refusing to overwrite it")
    if not INVENTORY.exists():
        INVENTORY.write_text(payload_lines, encoding="utf-8")
    return {
        "candidate_rows": len(inventory), "runs": len(by_run),
        "all_top5_train_j_tied_runs": all_equal_train_j,
        "rank1_matches_saved_champion": exact_rank1_champion,
        "source_candidates_sha256": batch.sha(CORR / "top5_train_candidates.csv"),
        "champion_test_results_sha256": batch.sha(CHAMPION_RESULTS),
        "champion_train_results_sha256": batch.sha(CHAMPION_TRAIN),
        "candidate_inventory_sha256": digest(payload_lines.encode("utf-8")),
    }


def load_inventory():
    with INVENTORY.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def read_progress(path: Path):
    if not path.exists():
        return {}
    rows = read_csv(path)
    return {(r["run_id"], int(r["rank"]), r["pair_hash"]): r for r in rows
            if r.get("audit") == "PASS" and r.get("test_payload_sha256") and r.get("initial_locations_sha256")}


def score_one_instance(instance: int, work_root: Path):
    candidates = [row for row in load_inventory() if row["instance"] == instance]
    if len(candidates) != 50:
        raise RuntimeError(f"I{instance:02d} inventory should have 50 rows, found {len(candidates)}")
    template = TRAIN_ROOT / f"F4_DMD24_I{instance:02d}_seed42_M10"
    temp_out = work_root / f"I{instance:02d}"
    shutil.copytree(template, temp_out)
    sys.path.insert(0, str(temp_out))
    import round_a_runner as a
    a.FEATURE_SETS = ("F4",)
    a.worker_init(str(SOURCE), str(DATA), str(temp_out))

    data_dir = DATA / f"instance_{instance}"
    order_files = [p for p in data_dir.glob("*.csv") if not p.name.startswith("vehicle_info_")]
    if len(order_files) != 1:
        raise RuntimeError(f"Expected one order dataset for I{instance:02d}")
    order_file, = order_files
    rows = sorted(a._E04.dataset_rows(order_file, "order"), key=lambda r: a._E04.seconds(r["creation_time"]))
    test_rows = rows[a.TRAIN_ORDER_COUNT:]
    if not test_rows:
        raise RuntimeError(f"Empty Test25 partition: I{instance:02d}")
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(test_rows[0]))
    writer.writeheader()
    writer.writerows(test_rows)
    payload = buffer.getvalue().encode("utf-8")
    test_sha = digest(payload)
    configs = {candidate["test_payload_sha256"] for candidate in candidates}
    if configs != {test_sha}:
        raise RuntimeError(f"Test payload hash mismatch for I{instance:02d}: {configs} != {test_sha}")
    TEST_PAYLOAD_DIR.mkdir(parents=True, exist_ok=True)
    payload_path = TEST_PAYLOAD_DIR / f"I{instance:02d}_test25.csv"
    if payload_path.exists() and payload_path.read_bytes() != payload:
        raise RuntimeError(f"Existing Test25 payload differs: {payload_path}")
    if not payload_path.exists():
        payload_path.write_bytes(payload)
    test_items = batch.count_items(test_rows)
    partition = dict(
        a._TRAIN_PARTITION, orders=test_rows,
        order_ids=[r["order_id"] for r in test_rows], orders_count=len(test_rows),
        items=test_items, payload=payload, partition_orders_sha256=test_sha,
    )
    a._TRAIN_PARTITION = partition
    a.TRAIN_ORDER_COUNT = partition["orders_count"]
    a.EXPECTED_TRAIN_ITEMS = partition["items"]

    prior_champions = {
        (row["hash_s"], row["hash_r"]): row
        for row in read_csv(CHAMPION_RESULTS)
        if int(row["instance"]) == instance and row["audit"] == "PASS" and
        row["attempt_status"] == "PASS" and row["orders_sha256"] == test_sha and
        row["initial_locations_sha256"] == candidates[0]["initial_locations_sha256"]
    }
    pair_cache = {}
    for key, row in prior_champions.items():
        pair_cache[key] = {
            "J_test25": row["J"], "distance_km": row["distance_km"],
            "delay_seconds": row["delay_seconds"], "late_orders": row["late_original_orders"],
            "audit": "PASS", "audit_decisions": row["audit_decisions"],
            "physical_deliveries": row["physical_deliveries"],
            "test_payload_sha256": row["orders_sha256"],
            "initial_locations_sha256": row["initial_locations_sha256"],
            "reuse_source": "saved_champion", "reuse_source_run_id": row["run_id"],
            "evaluation_seconds": "0", "J_reported": row["J_reported"],
        }
    progress_path = RESULTS_DIR / f"I{instance:02d}.csv"
    completed = read_progress(progress_path)
    expected_keys = {(row["run_id"], row["rank"], row["pair_hash"]) for row in candidates}
    if not set(completed).issubset(expected_keys):
        raise RuntimeError(f"Unexpected prior progress rows for I{instance:02d}")
    expected_by_key = {(row["run_id"], row["rank"], row["pair_hash"]): row for row in candidates}
    for key, row in completed.items():
        expected_candidate = expected_by_key[key]
        if (row.get("hash_s") != expected_candidate["hash_s"] or
                row.get("hash_r") != expected_candidate["hash_r"] or
                row.get("test_payload_sha256") != test_sha or
                row.get("initial_locations_sha256") != expected_candidate["initial_locations_sha256"]):
            raise RuntimeError(f"Existing candidate progress failed hash/config verification: {key}")
    records = list(completed.values())
    by_candidate = {(row["run_id"], int(row["rank"]), row["pair_hash"]): row for row in records}
    started = time.perf_counter()
    new_rollouts = 0

    for index, candidate in enumerate(candidates, 1):
        key = (candidate["run_id"], candidate["rank"], candidate["pair_hash"])
        if key in by_candidate:
            continue
        pair_key = (candidate["hash_s"], candidate["hash_r"])
        if pair_key in pair_cache:
            score = pair_cache[pair_key]
        else:
            eval_key = digest((
                f"F4-Top5-Test25-v1|{instance}|{test_sha}|0|{candidate['pair_hash']}"
            ).encode("utf-8"))
            began = time.perf_counter()
            raw = a.worker_rollout(dict(
                eval_key=eval_key, architecture="Q1p", seed_gp=candidate["gp_seed"],
                instance=instance, partition="test25", feature_set="F4",
                trees=[candidate["ast_s"], candidate["ast_r"]],
            ))
            score_j = a.validate_rollout_result(raw, eval_key, partition, [candidate["hash_s"], candidate["hash_r"]])
            locations = raw["initial_locations_sha256"]
            if locations != candidate["initial_locations_sha256"]:
                raise RuntimeError(f"Initial locations mismatch for {candidate['run_id']} rank {candidate['rank']}")
            score = {
                "J_test25": str(score_j), "distance_km": str(raw["total_distance_km"]),
                "delay_seconds": str(raw["total_delay_seconds"]),
                "late_orders": str(raw["late_original_orders"]), "audit": "PASS",
                "audit_decisions": str(raw["audit_decisions"]),
                "physical_deliveries": str(raw["physical_deliveries"]),
                "test_payload_sha256": test_sha,
                "initial_locations_sha256": locations,
                "reuse_source": "simulated_test25", "reuse_source_run_id": "",
                "evaluation_seconds": f"{time.perf_counter() - began:.6f}",
                "J_reported": str(raw["J_reported"]),
            }
            if abs(number(score["J_test25"]) - number(score["J_reported"])) > Decimal("1e-10"):
                raise RuntimeError(f"J mismatch for {candidate['run_id']} rank {candidate['rank']}")
            pair_cache[pair_key] = score
            new_rollouts += 1

        is_champion = (candidate["hash_s"], candidate["hash_r"]) in prior_champions
        saved = dict(
            run_id=candidate["run_id"], instance=instance, mutation=candidate["mutation"],
            seed=candidate["seed"], gp_seed=candidate["gp_seed"], rank=candidate["rank"],
            first_generation=candidate["first_generation"], train_J=candidate["train_J"],
            train_distance_km=candidate["distance_km"], train_delay_seconds=candidate["delay_seconds"],
            train_late_orders=candidate["late_orders"], nodes_s=candidate["nodes_s"],
            nodes_r=candidate["nodes_r"], depth_s=candidate["depth_s"], depth_r=candidate["depth_r"],
            hash_s=candidate["hash_s"], hash_r=candidate["hash_r"], pair_hash=candidate["pair_hash"],
            is_saved_champion=str(is_champion).lower(), J_test25=score["J_test25"],
            distance_km=score["distance_km"], delay_seconds=score["delay_seconds"],
            late_orders=score["late_orders"], zero_delay=str(number(score["delay_seconds"]) == 0).lower(),
            audit=score["audit"], audit_decisions=score["audit_decisions"],
            physical_deliveries=score["physical_deliveries"],
            evaluation_source=score["reuse_source"], reuse_source_run_id=score["reuse_source_run_id"],
            evaluation_seconds=score["evaluation_seconds"], J_reported=score["J_reported"],
            test_payload_sha256=score["test_payload_sha256"],
            initial_locations_sha256=score["initial_locations_sha256"], simulator_seed=0,
        )
        by_candidate[key] = saved
        records = list(by_candidate.values())
        write_csv(progress_path, sorted(records, key=lambda row: (row["run_id"], int(row["rank"]))))
        if index % 10 == 0 or index == len(candidates):
            print(f"I{instance:02d}: {index}/50 candidates recorded; {new_rollouts} new unique rollouts", flush=True)

    if len(by_candidate) != 50 or any(row["audit"] != "PASS" for row in by_candidate.values()):
        raise RuntimeError(f"I{instance:02d} candidate scoring is incomplete or failed audit")
    print(f"I{instance:02d}: done in {time.perf_counter() - started:.1f}s", flush=True)


def existing_vnsme(instance: int, expected_orders_sha: str, expected_locations_sha: str):
    local = VNSME_DIR / f"I{instance:02d}"
    local_result, local_audit, local_provenance = (
        local / "result.json", local / "independent_audit.json", local / "provenance.json"
    )
    if local_result.exists() and local_audit.exists() and local_provenance.exists():
        result, audit, provenance = read_json(local_result), read_json(local_audit), read_json(local_provenance)
        if (provenance.get("orders_sha256") == expected_orders_sha and
                provenance.get("initial_locations_sha256") == expected_locations_sha and
                float(provenance.get("search_budget_seconds", -1)) == 1.0 and
                int(provenance.get("simulator_seed", -1)) == 0 and
                audit.get("status") == "PASS" and result.get("valid") and result.get("contract_complete")):
            score = result.get("verification") or result.get("independent_score") or result.get("score")
            if score and score.get("valid") and number(score["total_score"]) > 0:
                source = "reused_exact_test25" if provenance.get("reused") else "fresh_test25_simulation"
                return {
                    "instance": instance, "partition": "test25", "J": str(score["total_score"]),
                    "distance_km": str(score["total_distance_km"]),
                    "delay_seconds": str(score["total_tardiness_seconds"]),
                    "late_orders": str(score["late_original_orders"]),
                    "zero_delay": str(number(score["total_tardiness_seconds"]) == 0).lower(),
                    "audit": "PASS", "search_budget_seconds": "1", "simulator_seed": 0,
                    "evaluation_source": source, "orders_sha256": expected_orders_sha,
                    "initial_locations_sha256": expected_locations_sha,
                    "wall_seconds": provenance.get("wall_seconds", ""),
                }
    base = VNSME_PRIOR / f"I{instance:02d}" / "test25"
    comp_path, audit_path, result_path = base / "comparison.json", base / "independent_audit.json", base / "result.json"
    if not (comp_path.exists() and audit_path.exists() and result_path.exists()):
        return None
    comparison, audit, result = read_json(comp_path), read_json(audit_path), read_json(result_path)
    if (comparison.get("orders_sha256") != expected_orders_sha or
            comparison.get("initial_locations_sha256") != expected_locations_sha or
            float(comparison.get("search_budget_seconds", -1)) != 1.0 or
            comparison.get("partition") != "test25" or audit.get("status") != "PASS" or
            not result.get("valid") or not result.get("contract_complete")):
        return None
    score = result.get("verification") or result.get("independent_score") or result.get("score")
    if not score or number(score["total_score"]) != number(comparison["J"]):
        return None
    dest = VNSME_DIR / f"I{instance:02d}"
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(result_path, dest / "result.json")
    shutil.copyfile(audit_path, dest / "independent_audit.json")
    write_json(dest / "provenance.json", {
        "source": str(base), "reused": True, "orders_sha256": expected_orders_sha,
        "initial_locations_sha256": expected_locations_sha,
        "search_budget_seconds": 1.0, "audit": "PASS",
    })
    return {
        "instance": instance, "partition": "test25", "J": comparison["J"],
        "distance_km": comparison["km"], "delay_seconds": comparison["delay_seconds"],
        "late_orders": comparison["late_orders"], "zero_delay": str(number(comparison["delay_seconds"]) == 0).lower(),
        "audit": "PASS", "search_budget_seconds": "1", "simulator_seed": 0,
        "evaluation_source": "reused_exact_test25", "orders_sha256": expected_orders_sha,
        "initial_locations_sha256": expected_locations_sha,
        "wall_seconds": comparison.get("wall_seconds", ""),
    }


def run_vnsme_worker(instance: int):
    test_file = TEST_PAYLOAD_DIR / f"I{instance:02d}_test25.csv"
    if not test_file.exists():
        raise RuntimeError(f"Missing exact Test25 payload for VNSME: {test_file}")
    test_sha = digest(test_file.read_bytes())
    champion = next(r for r in read_csv(CHAMPION_RESULTS) if int(r["instance"]) == instance)
    expected_locations = champion["initial_locations_sha256"]
    dest = VNSME_DIR / f"I{instance:02d}"
    input_dir, raw_dir = dest / "input", dest / "simulation_output"
    input_dir.mkdir(parents=True, exist_ok=True)
    dest.mkdir(parents=True, exist_ok=True)
    orders = read_csv(test_file)
    data_dir = DATA / f"instance_{instance}"
    fleets = list(data_dir.glob("vehicle_info_*.csv"))
    if len(fleets) != 1:
        raise RuntimeError(f"Expected one fleet file for VNSME I{instance:02d}")
    order_path = input_dir / f"{len(orders)}_split.csv"
    if order_path.exists() and order_path.read_bytes() != test_file.read_bytes():
        raise RuntimeError(f"Existing VNSME Test25 input differs: {order_path}")
    if not order_path.exists():
        shutil.copyfile(test_file, order_path)
    fleet_path = input_dir / fleets[0].name
    if not fleet_path.exists():
        shutil.copyfile(fleets[0], fleet_path)

    log_path = dest / "simulator.log"
    command = [
        str(SIM_PYTHON), "-B", str(VNSME_RUNNER), "--simulate", "--policy", "vnsme",
        "--instance-directory", str(input_dir), "--data-directory", str(DATA),
        "--output", str(raw_dir), "--seed", "0",
        "--contract-version", "dpdp-execution-commitment-v3",
        "--vnsme-search-budget-seconds", "1", "--wall-seconds", "1200",
        "--stage-partition", "test25",
    ]
    if not (raw_dir / "result.json").exists():
        if raw_dir.exists():
            raise RuntimeError(f"VNSME output path already exists without a complete result: {raw_dir}")
        with log_path.open("w", encoding="utf-8") as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT, timeout=1800)
    if not (raw_dir / "manifest.json").exists():
        raise RuntimeError(f"VNSME result lacks manifest: {raw_dir}")

    sys.path.insert(0, str(SOURCE))
    from dpdp_dataset import resolve_inputs
    from dpdp_v3_independent_audit import audit as audit_trace
    paths = resolve_inputs(instance_directory=input_dir, data_directory=DATA)
    audit = audit_trace(raw_dir, paths)
    write_json(raw_dir / "independent_audit.json", audit)
    result = read_json(raw_dir / "result.json")
    manifest = read_json(raw_dir / "manifest.json")
    initial = manifest["initial_locations"]
    actual_locations = digest(json.dumps(initial, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    if actual_locations != expected_locations:
        raise RuntimeError(f"VNSME I{instance:02d} initial locations differ from GP: {actual_locations} != {expected_locations}")
    if (not result.get("valid") or not result.get("contract_complete") or audit.get("status") != "PASS"):
        raise RuntimeError(f"VNSME validation failed for I{instance:02d}")
    score = result.get("verification") or result.get("independent_score")
    if score is None:
        score = next(value for value in result.values() if isinstance(value, dict) and "total_score" in value)
    if not score.get("valid"):
        raise RuntimeError(f"VNSME independent score invalid for I{instance:02d}")
    if test_sha != batch.digest(test_file.read_bytes()):
        raise RuntimeError("Test payload checksum changed during VNSME evaluation")
    provenance = {
        "source": "fresh exact Test25 VNSME simulation", "reused": False,
        "manifest_sha256": batch.sha(raw_dir / "manifest.json"),
        "orders_sha256": test_sha, "initial_locations_sha256": actual_locations,
        "search_budget_seconds": 1.0, "simulator_seed": 0,
        "contract_version": "dpdp-execution-commitment-v3",
        "wall_seconds": result.get("total_wall_seconds"), "audit": "PASS",
    }
    write_json(dest / "provenance.json", provenance)
    write_json(dest / "independent_audit.json", audit)
    # Keep the compact source result and audit; omit the multi-megabyte manifest.
    shutil.copyfile(raw_dir / "result.json", dest / "result.json")
    try:
        (raw_dir / "manifest.json").unlink()
        shutil.rmtree(raw_dir)
    except OSError:
        pass
    score_row = {
        "instance": instance, "partition": "test25", "J": str(score["total_score"]),
        "distance_km": str(score["total_distance_km"]),
        "delay_seconds": str(score["total_tardiness_seconds"]),
        "late_orders": str(score["late_original_orders"]),
        "zero_delay": str(number(score["total_tardiness_seconds"]) == 0).lower(),
        "audit": "PASS", "search_budget_seconds": "1", "simulator_seed": 0,
        "evaluation_source": "fresh_test25_simulation", "orders_sha256": test_sha,
        "initial_locations_sha256": actual_locations,
        "wall_seconds": result.get("total_wall_seconds", ""),
    }
    print(f"VNSME I{instance:02d}: {score_row['J']} (Test25, audit PASS)", flush=True)
    return score_row


def score_all_vnsme():
    expected = {}
    champions = read_csv(CHAMPION_RESULTS)
    for instance in range(1, 17):
        sample = next(row for row in champions if int(row["instance"]) == instance)
        payload = TEST_PAYLOAD_DIR / f"I{instance:02d}_test25.csv"
        if not payload.exists() or digest(payload.read_bytes()) != sample["orders_sha256"]:
            raise RuntimeError(f"VNSME payload does not match saved champion for I{instance:02d}")
        reused = existing_vnsme(instance, sample["orders_sha256"], sample["initial_locations_sha256"])
        if reused is not None:
            expected[instance] = reused
            print(f"VNSME I{instance:02d}: reused exact saved Test25 result", flush=True)
    pending = [i for i in range(1, 17) if i not in expected]
    errors = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        future_map = {pool.submit(run_vnsme_worker, i): i for i in pending}
        for future in as_completed(future_map):
            instance = future_map[future]
            try:
                expected[instance] = future.result()
            except Exception as exc:
                errors.append((instance, exc))
                print(f"VNSME I{instance:02d}: ERROR {exc}", flush=True)
    if errors:
        raise RuntimeError("One or more VNSME Test25 evaluations failed: " + "; ".join(f"I{i:02d}: {e}" for i, e in errors))
    rows = [expected[i] for i in range(1, 17)]
    if len(rows) != 16 or any(row["audit"] != "PASS" for row in rows):
        raise RuntimeError("VNSME coverage or audits incomplete")
    write_csv(HERE / "vnsme_test25.csv", rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker-instance", type=int)
    parser.add_argument("--work-root", type=Path)
    parser.add_argument("--vnsme-worker", type=int)
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    if args.worker_instance is not None:
        if args.work_root is None:
            raise RuntimeError("--worker-instance requires --work-root")
        score_one_instance(args.worker_instance, args.work_root.resolve())
        return
    if args.vnsme_worker is not None:
        run_vnsme_worker(args.vnsme_worker)
        return

    for path in (HERE, TRAIN_ROOT, SOURCE, DATA, SIM_PYTHON, VNSME_VENDOR, VNSME_RUNNER):
        if not path.exists():
            raise RuntimeError(f"Required evaluation input is missing: {path}")
    summary = validate_inventory()
    write_json(HERE / "preflight.json", summary)
    print(f"Preflight: {summary['candidate_rows']} Top5 candidates, {summary['runs']} runs; 43 tied-Train-J groups; rank 1 matches each saved champion.", flush=True)
    if args.preflight_only:
        return

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    work_root = Path(tempfile.mkdtemp(prefix=".f4_top5_test_work_", dir=TRAIN_ROOT))
    try:
        errors = []
        with ThreadPoolExecutor(max_workers=4) as pool:
            future_map = {
                pool.submit(subprocess.run, [sys.executable, "-B", str(Path(__file__).resolve()),
                    "--worker-instance", str(instance), "--work-root", str(work_root),
                ], cwd=REPO, text=True, capture_output=True, check=False): instance
                for instance in range(1, 17)
            }
            for future in as_completed(future_map):
                instance = future_map[future]
                proc = future.result()
                if proc.stdout:
                    for line in proc.stdout.splitlines():
                        print(line, flush=True)
                if proc.returncode:
                    if proc.stderr:
                        print(proc.stderr[-6000:], flush=True)
                    errors.append((instance, proc.returncode))
        if errors:
            raise RuntimeError(f"Top5 candidate evaluation worker errors: {errors}")
    finally:
        resolved_work = work_root.resolve()
        if resolved_work.parent != TRAIN_ROOT.resolve() or not resolved_work.name.startswith(".f4_top5_test_work_"):
            raise RuntimeError(f"Refusing to remove unexpected temporary path: {resolved_work}")
        shutil.rmtree(resolved_work)

    all_results = []
    for instance in range(1, 17):
        path = RESULTS_DIR / f"I{instance:02d}.csv"
        rows = read_csv(path)
        if len(rows) != 50 or any(row["audit"] != "PASS" for row in rows):
            raise RuntimeError(f"I{instance:02d} result file incomplete or unaudited")
        all_results.extend(rows)
    keys = {(row["run_id"], int(row["rank"])) for row in all_results}
    if len(all_results) != 800 or len(keys) != 800:
        raise RuntimeError(f"Expected 800 scored candidate pairs, found {len(all_results)}")
    write_csv(HERE / "top5_test25.csv", sorted(all_results, key=lambda r: (int(r["instance"]), float(r["mutation"]), int(r["seed"]), int(r["rank"]))))
    sim_count = sum(row["evaluation_source"] == "simulated_test25" for row in all_results)
    champion_reuse_count = sum(row["evaluation_source"] == "saved_champion" for row in all_results)
    candidate_dedup_count = sum(row["evaluation_source"] == "same_candidate_pair" for row in all_results)
    print(f"Top5 Test25 complete: 800 candidates; {champion_reuse_count} saved champion score rows reused; {candidate_dedup_count} duplicate-pair rows reused; {sim_count} fresh rollouts.", flush=True)

    vnsme_rows = score_all_vnsme()
    preservation = []
    for row in read_csv(CHAMPION_TRAIN):
        run = TRAIN_ROOT / row["run_id"]
        batch.verify_snapshot(run)
        if not batch.completed(run):
            raise RuntimeError(f"Original training evidence changed during scoring: {row['run_id']}")
        preservation.append({"run_id": row["run_id"], "snapshot": "PASS", "completion": "PASS"})
    write_csv(HERE / "source_preservation_audit.csv", preservation)
    run_manifest = {
        **summary,
        "top5_test25_rows": len(all_results),
        "fresh_unique_top5_rollouts": sim_count,
        "saved_champion_score_rows_reused": champion_reuse_count,
        "duplicate_candidate_pairs_reused": candidate_dedup_count,
        "vnsme_test25_instances": len(vnsme_rows),
        "vnsme_existing_results_reused": sum(r["evaluation_source"] == "reused_exact_test25" for r in vnsme_rows),
        "vnsme_new_test25_runs": sum(r["evaluation_source"] == "fresh_test25_simulation" for r in vnsme_rows),
        "all_candidate_and_vnsme_audits_pass": True,
        "gp_trained_again": False,
        "official_champions_changed": False,
        "test25_role": "post-hoc analysis only; not used to choose or replace official champions",
        "vnsme_budget_seconds_per_dispatch": 1,
        "simulator_seed": 0,
    }
    write_json(HERE / "evaluation_manifest.json", run_manifest)
    print(json.dumps(run_manifest, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
