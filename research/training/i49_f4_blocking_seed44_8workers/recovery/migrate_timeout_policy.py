"""Explicitly migrate the I49 seed-44 checkpoint to progress-only timeout control."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path


PACKAGE = Path(os.environ["GP_DPDP_PACKAGE_ROOT"]).resolve()
RUN_DIR = PACKAGE / "I49_F4_BLOCKING_seed44_M20"
ROOT = Path(__file__).resolve().parents[2]
BACKUP = ROOT / "I49_seed44_recovery_backup_20270102"
BEFORE = ROOT / "I49_F4_BLOCKING_seed44_8workers_results" / "recovery" / "pre_timeout_migration"
sys.path.insert(0, str(RUN_DIR))
import run  # noqa: E402
import round_a_runner as runner  # noqa: E402


def canon(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha_file(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def write_json(path: Path, value):
    tmp = path.with_name(path.name + ".migration.tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def evaluation_fingerprint(db):
    h = hashlib.sha256()
    for row in db.execute(
        "SELECT eval_key,context_hash,feature_set,gp_seed,pair_hash,hash_s,hash_r,result_z,diagnostics_z,source_kind,created_utc "
        "FROM evaluations ORDER BY eval_key"
    ):
        for value in row:
            if isinstance(value, bytes):
                payload = value
            else:
                payload = str(value).encode("utf-8")
            h.update(len(payload).to_bytes(8, "big"))
            h.update(payload)
    return h.hexdigest()


def main():
    db_path = RUN_DIR / "ledger.sqlite"
    config_path = RUN_DIR / "config.json"
    run_config_path = RUN_DIR / "run_config.json"
    checkpoint_path = RUN_DIR / "checkpoint_F4_seed44.json"
    control_path = RUN_DIR / "run_control_manifest.json"
    for path in (db_path, config_path, run_config_path, checkpoint_path, control_path):
        if not path.is_file():
            raise FileNotFoundError(path)
    if not BACKUP.is_dir() or not (BACKUP / "backup_manifest.json").is_file():
        raise RuntimeError("Validated pre-migration backup is missing")
    BEFORE.mkdir(parents=True, exist_ok=True)

    prior_config = json.loads(config_path.read_text(encoding="utf-8"))
    prior_run_config = json.loads(run_config_path.read_text(encoding="utf-8"))
    prior_checkpoint_file = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    prior_manifest = json.loads((RUN_DIR / "manifest.json").read_text(encoding="utf-8"))
    prior_protocol_path = RUN_DIR / "protocol.json"
    prior_protocol = json.loads(prior_protocol_path.read_text(encoding="utf-8"))
    prior_control = json.loads(control_path.read_text(encoding="utf-8"))
    prior_config_hash = prior_manifest.get("config_hash")
    if prior_config_hash != prior_control.get("config_hash"):
        raise RuntimeError("Manifest and run-control config hashes differ")
    prior_config["config_hash"] = prior_config_hash

    if prior_run_config.get("rollout_timeout_seconds") != 7200:
        raise RuntimeError("Expected the captured 7200-second rollout timeout")
    if prior_checkpoint_file.get("config_hash") != prior_config.get("config_hash"):
        raise RuntimeError("Exported checkpoint and config.json hashes differ")
    if prior_config.get("source_commit") != "98c9f72d178cda3cca4c9818ab292b716ec1afa0":
        raise RuntimeError("Unexpected pinned execution source commit")
    if prior_config.get("feature_context_hashes", {}).get("F4", {}).get("sha256") is None:
        raise RuntimeError("F4 context hash is missing")

    with sqlite3.connect(db_path, timeout=120) as db:
        db.execute("PRAGMA busy_timeout=120000")
        integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Source SQLite integrity check failed: {integrity}")
        metadata = dict(db.execute("SELECT key,value FROM metadata"))
        if metadata.get("config_hash") != prior_config["config_hash"]:
            raise RuntimeError("SQLite config_hash differs from config.json")
        if metadata.get("protocol_sha256") != prior_config["protocol_sha256"]:
            raise RuntimeError("SQLite protocol hash differs from config.json")
        db_checkpoint_row = db.execute(
            "SELECT payload_z FROM run_checkpoints WHERE run_id='F4_seed44'"
        ).fetchone()
        if not db_checkpoint_row:
            raise RuntimeError("SQLite checkpoint is missing")
        prior_db_checkpoint = runner.blob_json(db_checkpoint_row[0])
        if prior_db_checkpoint != prior_checkpoint_file:
            raise RuntimeError("Exported checkpoint does not exactly match SQLite")
        if prior_db_checkpoint.get("next_generation") != 1:
            raise RuntimeError("Checkpoint is not at G1")
        coverage = []
        missing = []
        for generation in range(10):
            positions, fitness = db.execute(
                "SELECT COUNT(*),SUM(CASE WHEN e.eval_key IS NOT NULL THEN 1 ELSE 0 END) "
                "FROM positions p LEFT JOIN evaluations e ON e.eval_key=p.eval_key "
                "WHERE p.run_id='F4_seed44' AND p.generation=?",
                (generation,),
            ).fetchone()
            coverage.append({"generation": generation, "positions": positions or 0, "fitness": fitness or 0})
        for row in db.execute(
            "SELECT p.generation,p.position,p.pair_hash,p.eval_key "
            "FROM positions p LEFT JOIN evaluations e ON e.eval_key=p.eval_key "
            "WHERE p.run_id='F4_seed44' AND e.eval_key IS NULL ORDER BY p.generation,p.position"
        ):
            missing.append({"generation": row[0], "position": row[1], "pair_hash": row[2], "eval_key": row[3]})
        expected_missing = {(1, 38), (1, 86)}
        if {(x["generation"], x["position"]) for x in missing} != expected_missing:
            raise RuntimeError(f"Unexpected incomplete positions: {missing}")
        if coverage[0] != {"generation": 0, "positions": 100, "fitness": 100}:
            raise RuntimeError(f"G0 fitness coverage changed: {coverage[0]}")
        if coverage[1] != {"generation": 1, "positions": 100, "fitness": 98}:
            raise RuntimeError(f"G1 fitness coverage changed: {coverage[1]}")
        contexts_before = sorted({r[0] for r in db.execute("SELECT DISTINCT context_hash FROM evaluations")})
        if contexts_before != [prior_config["feature_context_hashes"]["F4"]["sha256"]]:
            raise RuntimeError("Evaluation context hash does not match the captured F4 context")
        eval_fingerprint_before = evaluation_fingerprint(db)
        eval_count_before = db.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0]
        failures_before = db.execute("SELECT COUNT(*) FROM failures").fetchone()[0]
        calls_before = db.execute("SELECT COUNT(*) FROM rollout_calls").fetchone()[0]
        rng_before = sha_bytes(canon(prior_db_checkpoint["rng_state"]).encode("utf-8"))
        population_before = prior_db_checkpoint["population_hashes_ordered"]
        best_before = prior_db_checkpoint["best_so_far"]

    for name, value in (
        ("protocol.json", prior_protocol),
        ("manifest.json", prior_manifest),
        ("config.json", prior_config),
        ("run_config.json", prior_run_config),
        ("checkpoint_F4_seed44.json", prior_checkpoint_file),
        ("run_control_manifest.json", prior_control),
    ):
        shutil.copy2(RUN_DIR / name, BEFORE / name)

    settings = dict(prior_run_config)
    settings["rollout_timeout_seconds"] = None
    settings["rollout_timeout_policy"] = "progress_monitoring_and_stall_diagnostics_no_hard_timeout"
    write_json(run_config_path, settings)

    # The evaluator identity excludes timeout policy. Rebuild the registered
    # protocol to obtain the genuine new protocol/config hashes, then prove the
    # evaluator context stayed byte-for-byte identical.
    (RUN_DIR / "protocol.json").unlink()
    (RUN_DIR / "manifest.json").unlink()
    configured = run.configure(44)
    prep = configured.prepare_protocol_and_manifest(
        PACKAGE / "source", PACKAGE / "data", RUN_DIR
    )
    partition, source_hashes, overlay_hash, runner_hash, core_hash, support_hash, protocol_hash, config_hash, contexts, data_hashes, locations_hash = prep
    if canon(contexts) != canon(prior_config["feature_context_hashes"]):
        raise RuntimeError("Timeout migration unexpectedly changed evaluator context hashes")
    if protocol_hash == prior_config["protocol_sha256"] or config_hash == prior_config["config_hash"]:
        raise RuntimeError("Timeout migration did not produce new protocol/config hashes")

    control = json.loads(control_path.read_text(encoding="utf-8"))
    control.update({
        "status": "RECOVERY_READY",
        "prior_protocol_sha256": prior_config["protocol_sha256"],
        "protocol_sha256": protocol_hash,
        "prior_config_hash": prior_config["config_hash"],
        "config_hash": config_hash,
        "run_control_sha256": sha_file(RUN_DIR / "run.py"),
        "run_config_sha256": sha_file(run_config_path),
        "timeout_policy": settings["rollout_timeout_policy"],
        "timeout_migration_utc": datetime.now(timezone.utc).isoformat(),
        "timeout_migration_backup": str(BEFORE),
    })
    write_json(control_path, control)

    with sqlite3.connect(db_path, timeout=120) as db:
        db.execute("PRAGMA busy_timeout=120000")
        db.execute("BEGIN IMMEDIATE")
        metadata = dict(db.execute("SELECT key,value FROM metadata"))
        if metadata.get("config_hash") != prior_config["config_hash"]:
            raise RuntimeError("SQLite config_hash changed during migration")
        row = db.execute(
            "SELECT payload_z FROM run_checkpoints WHERE run_id='F4_seed44'"
        ).fetchone()
        checkpoint = runner.blob_json(row[0])
        if checkpoint != prior_db_checkpoint:
            raise RuntimeError("SQLite checkpoint changed during migration")
        checkpoint["config_hash"] = config_hash
        db.execute("UPDATE metadata SET value=? WHERE key='config_hash'", (config_hash,))
        db.execute("UPDATE metadata SET value=? WHERE key='protocol_sha256'", (protocol_hash,))
        db.execute(
            "UPDATE run_checkpoints SET payload_z=?,updated_utc=? WHERE run_id='F4_seed44'",
            (runner.db_blob(checkpoint), datetime.now(timezone.utc).isoformat()),
        )
        db.commit()
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("SQLite integrity failed after migration")
        if evaluation_fingerprint(db) != eval_fingerprint_before:
            raise RuntimeError("An existing evaluation or diagnostic changed during migration")
        if db.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0] != eval_count_before:
            raise RuntimeError("Evaluation count changed during config migration")
        if db.execute("SELECT COUNT(*) FROM failures").fetchone()[0] != failures_before:
            raise RuntimeError("Failure ledger changed during config migration")
        if db.execute("SELECT COUNT(*) FROM rollout_calls").fetchone()[0] != calls_before:
            raise RuntimeError("Rollout call ledger changed during config migration")
        checkpoint_after = runner.blob_json(
            db.execute("SELECT payload_z FROM run_checkpoints WHERE run_id='F4_seed44'").fetchone()[0]
        )
        if sha_bytes(canon(checkpoint_after["rng_state"]).encode("utf-8")) != rng_before:
            raise RuntimeError("RNG state changed during timeout migration")
        if checkpoint_after["population_hashes_ordered"] != population_before or checkpoint_after["best_so_far"] != best_before:
            raise RuntimeError("Checkpoint population or best-so-far changed during migration")

    checkpoint_path.write_text(
        json.dumps(checkpoint_after, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    checksum_file = PACKAGE / "SHA256SUMS.txt"
    lines = checksum_file.read_text(encoding="ascii").splitlines()
    targets = {
        "I49_F4_BLOCKING_seed44_M20/extra_guard.py": sha_file(RUN_DIR / "extra_guard.py"),
        "I49_F4_BLOCKING_seed44_M20/run.py": sha_file(RUN_DIR / "run.py"),
        "I49_F4_BLOCKING_seed44_M20/run_config.json": sha_file(run_config_path),
    }
    found = set()
    updated_lines = []
    for line in lines:
        digest, separator, name = line.partition("  ")
        if separator and name in targets:
            updated_lines.append(f"{targets[name]}  {name}")
            found.add(name)
        else:
            updated_lines.append(line)
    if found != set(targets):
        raise RuntimeError(f"Package checksum entries missing: {sorted(set(targets)-found)}")
    checksum_file.write_text("\n".join(updated_lines) + "\n", encoding="ascii")

    # Recompute the registered identity once more through the production path.
    verify_prep = configured.prepare_protocol_and_manifest(PACKAGE / "source", PACKAGE / "data", RUN_DIR)
    if (
        verify_prep[6] != protocol_hash
        or verify_prep[7] != config_hash
        or canon(verify_prep[8]) != canon(contexts)
    ):
        raise RuntimeError("Production resume identity verification failed after migration")

    migration = {
        "status": "PASS",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": "I49_F4_BLOCKING_seed44_M20",
        "source_commit": prior_config["source_commit"],
        "reason": "The fixed rollout wall timeout ended progressing long candidate batches and caused repeated identical retries.",
        "timeout_policy_before_seconds": 7200,
        "timeout_policy_after": settings["rollout_timeout_policy"],
        "config_hash_before": prior_config["config_hash"],
        "config_hash_after": config_hash,
        "protocol_sha256_before": prior_config["protocol_sha256"],
        "protocol_sha256_after": protocol_hash,
        "context_hashes_unchanged": True,
        "feature_context_hashes": contexts,
        "evaluation_rows_preserved": eval_count_before,
        "evaluation_fingerprint_sha256_preserved": eval_fingerprint_before,
        "failed_attempt_rows_preserved": failures_before,
        "rollout_call_rows_preserved": calls_before,
        "generation_coverage_preserved": coverage,
        "missing_fitness_preserved_for_diagnostic": missing,
        "checkpoint_next_generation": checkpoint_after["next_generation"],
        "checkpoint_rng_state_sha256_preserved": rng_before,
        "checkpoint_population_hashes_preserved": True,
        "checkpoint_best_so_far_preserved": True,
        "sqlite_integrity": "ok",
        "backup_manifest": str(BACKUP / "backup_manifest.json"),
        "pre_migration_files": str(BEFORE),
        "run_config_sha256_after": sha_file(run_config_path),
        "run_control_code_sha256_after": sha_file(RUN_DIR / "run.py"),
        "progress_instrumentation_sha256_after": sha_file(RUN_DIR / "extra_guard.py"),
        "native_binaries": json.loads((RUN_DIR / "native_build_manifest.json").read_text(encoding="utf-8"))["binary_hashes"],
        "train_payload_sha256": data_hashes.get("instance49_orders_csv_sha256"),
        "train_partition_sha256": partition["partition_orders_sha256"],
        "initial_locations_sha256": locations_hash,
    }
    output = Path(__file__).with_name("timeout_migration.json")
    write_json(output, migration)
    print(json.dumps(migration, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
