#!/usr/bin/env python3
"""Create an isolated I49 F4_BLOCKING training snapshot from the audited M20 template."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path


EXPECTED_MACROS = {
    "F4_EXACT_DISTINCT": 1,
    "F4_GAP_CHECK": 1,
    "F4_OCCUPANCY": 1,
    "F4_BLOCKING": 1,
    "F4_SEGMENT_REPAIR": 0,
    "F4_INCREMENTAL": 0,
    "F4_PROFILE": 0,
    "F4_CAPTURE": 0,
}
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


def train_payload(rows: list[dict]) -> bytes:
    from io import StringIO

    buf = StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def patch_one(text: str, pattern: str, replacement: str, label: str) -> str:
    text, count = re.subn(pattern, replacement, text, count=1, flags=re.MULTILINE)
    if count != 1:
        raise RuntimeError(f"Expected exactly one patch site for {label}; found {count}")
    return text


def inject_cooldown(runner_text: str) -> str:
    helper = '''\nCOOLDOWN_SECONDS = 180.0\n\ndef _cooldown_event(run_id, generation, phase):\n    row = {"utc": utc_now(), "run_id": run_id, "generation": int(generation),\n           "phase": phase, "cooldown_seconds": COOLDOWN_SECONDS}\n    path = OUT / "cooldown_events.jsonl"\n    with path.open("a", encoding="utf-8") as stream:\n        stream.write(json.dumps(row, sort_keys=True) + "\\n")\n        stream.flush()\n        os.fsync(stream.fileno())\n\ndef _generation_cooldown(run_id, generation):\n    _cooldown_event(run_id, generation, "COOLDOWN_START")\n    print(f"{utc_now()} generation G{generation} checkpointed; cooling CPU for 180 seconds", flush=True)\n    time.sleep(COOLDOWN_SECONDS)\n    _cooldown_event(run_id, generation, "COOLDOWN_END")\n\ndef _resume_unfinished_cooldowns(run_id):\n    path = OUT / "cooldown_events.jsonl"\n    if not path.is_file():\n        return\n    states = {}\n    for line in path.read_text(encoding="utf-8").splitlines():\n        try:\n            row = json.loads(line)\n        except json.JSONDecodeError:\n            continue\n        if row.get("run_id") != run_id:\n            continue\n        key = int(row.get("generation", -1))\n        if row.get("phase") == "COOLDOWN_END":\n            states[key] = False\n        elif row.get("phase") in ("COOLDOWN_START", "COOLDOWN_RESUME"):\n            states[key] = True\n    for generation, pending in sorted(states.items()):\n        if pending:\n            _cooldown_event(run_id, generation, "COOLDOWN_RESUME")\n            print(f"{utc_now()} completing interrupted G{generation} cooldown for 180 seconds", flush=True)\n            time.sleep(COOLDOWN_SECONDS)\n            _cooldown_event(run_id, generation, "COOLDOWN_END")\n'''
    marker = "MAX_WORKERS_ACTUAL = 16\n"
    if runner_text.count(marker) != 1:
        raise RuntimeError("Cannot locate runner constants for cooldown instrumentation")
    runner_text = runner_text.replace(marker, marker + helper, 1)

    marker = '    next_gen=int(cp["next_generation"])\n    while next_gen<GENERATIONS:\n'
    replacement = '    next_gen=int(cp["next_generation"])\n    _resume_unfinished_cooldowns(run_id)\n    while next_gen<GENERATIONS:\n'
    if runner_text.count(marker) != 1:
        raise RuntimeError("Cannot locate checkpoint resume loop")
    runner_text = runner_text.replace(marker, replacement, 1)

    final_marker = '''            db.execute("UPDATE runs SET status='COMPLETE',next_generation=?,completed_utc=? WHERE run_id=?",\n                       (GENERATIONS,utc_now(),run_id));db.commit()\n            current_bytes=directory_bytes(OUT)\n'''
    final_replacement = '''            db.execute("UPDATE runs SET status='COMPLETE',next_generation=?,completed_utc=? WHERE run_id=?",\n                       (GENERATIONS,utc_now(),run_id));db.commit()\n            _generation_cooldown(run_id, generation)\n            current_bytes=directory_bytes(OUT)\n'''
    if runner_text.count(final_marker) != 1:
        raise RuntimeError("Cannot locate final-generation checkpoint")
    runner_text = runner_text.replace(final_marker, final_replacement, 1)

    middle_marker = '''        save_progress_and_accounting(OUT,progress_rows,accounting_rows,performance_rows,[])\n        current_bytes=directory_bytes(OUT)\n'''
    middle_replacement = '''        save_progress_and_accounting(OUT,progress_rows,accounting_rows,performance_rows,[])\n        _generation_cooldown(run_id, generation)\n        current_bytes=directory_bytes(OUT)\n'''
    if runner_text.count(middle_marker) != 1:
        raise RuntimeError("Cannot locate non-final generation checkpoint")
    return runner_text.replace(middle_marker, middle_replacement, 1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    template = args.template.resolve()
    source = args.source_root.resolve()
    data = args.data_root.resolve()
    runtime = args.runtime_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise RuntimeError(f"Refusing to overwrite existing training run: {output}")
    for path in (template, source, data, runtime):
        if not path.is_dir():
            raise FileNotFoundError(path)

    # Import the pinned parser and timestamp conversion used by the template.
    sys.path.insert(0, str(source))
    spec = importlib.util.spec_from_file_location("dpdp_dataset", source / "dpdp_dataset.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load pinned dpdp_dataset.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    folder = data / "instance_49"
    order_file, = folder.glob("3000_*.csv")
    fleet_file, = folder.glob("vehicle_info_*.csv")
    indexed = list(enumerate(module.rows(order_file, "order")))
    indexed.sort(key=lambda pair: (module.seconds(pair[1]["creation_time"]), pair[0]))
    all_orders = [row for _, row in indexed]
    if len(all_orders) != 3000:
        raise RuntimeError(f"I49 order count mismatch: {len(all_orders)}")
    train = all_orders[:2250]
    fleet_rows = module.rows(fleet_file, "vehicle")
    if len(fleet_rows) != 100:
        raise RuntimeError(f"I49 fleet count mismatch: {len(fleet_rows)}")

    def item_count(rows: list[dict]) -> int:
        return sum(int(row[k]) for row in rows for k in ("q_standard", "q_small", "q_box"))

    train_bytes = train_payload(train)
    source_manifest = json.loads((template / "input_manifest.json").read_text(encoding="utf-8-sig"))
    for name, expected in source_manifest["source_hashes"].items():
        candidate = source / name
        if not candidate.is_file() or sha256(candidate) != expected:
            raise RuntimeError(f"Pinned FixedM20 source mismatch: {name}")

    native_manifest_path = runtime / "native_build_manifest.json"
    native = json.loads(native_manifest_path.read_text(encoding="utf-8-sig"))
    if native.get("build_variant") != "F4_BLOCKING_release" or native.get("macros") != EXPECTED_MACROS:
        raise RuntimeError("Runtime native manifest is not the accepted F4_BLOCKING release configuration")
    if native.get("binary_hashes") != EXPECTED_NATIVE_HASHES:
        raise RuntimeError("Runtime native binary hashes differ from the pinned F4_BLOCKING evidence")
    for name, expected in EXPECTED_NATIVE_HASHES.items():
        if sha256(runtime / name) != expected:
            raise RuntimeError(f"F4_BLOCKING binary digest mismatch: {name}")

    shutil.copytree(template, output, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
    runner_path = output / "round_a_runner.py"
    runner_text = runner_path.read_text(encoding="utf-8-sig")
    values = {
        "INSTANCE": 49,
        "TRAIN_ORDER_COUNT": 2250,
        "TOTAL_SOURCE_ORDERS": 3000,
        "EXPECTED_TRAIN_ITEMS": item_count(train),
        "EXPECTED_TOTAL_ITEMS": item_count(all_orders),
        "EXPECTED_TEST_ITEMS": item_count(all_orders[2250:]),
        "EXPECTED_TEST_ORDERS": 750,
        "FLEET_COUNT": 100,
        "DISTANCE_DIVISOR": 100,
        "EXPECTED_TRAIN_PAYLOAD_SHA256": hashlib.sha256(train_bytes).hexdigest(),
        "EXPECTED_ORDER_FILE_SHA256": sha256(order_file),
        "EXPECTED_FLEET_FILE_SHA256": sha256(fleet_file),
    }
    for name, value in values.items():
        runner_text = patch_one(runner_text, rf"^{name} = .*$", f"{name} = {value!r}", name)
    runner_text = inject_cooldown(runner_text)
    compile(runner_text, str(runner_path), "exec")
    runner_path.write_text(runner_text, encoding="utf-8")

    guard_path = output / "extra_guard.py"
    guard_text = guard_path.read_text(encoding="utf-8-sig")
    guard_text, count = re.subn(r"limit\s*=\s*3600\s+if\s+large\s+else\s+600", "limit = 7200 if large else 600", guard_text)
    if count != 1:
        raise RuntimeError(f"Expected one I49 timeout guard, found {count}")
    compile(guard_text, str(guard_path), "exec")
    guard_path.write_text(guard_text, encoding="utf-8")

    config_path = output / "run_config.json"
    config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    config.update({
        "run_id": output.name,
        "instance": 49,
        "gp_seed": 42,
        "simulator_seed": 0,
        "feature_set": "F4",
        "mutation": 0.20,
        "workers": 12,
        "train_orders": 2250,
        "test_orders": 750,
        "rollout_timeout_seconds": 7200,
        "checkpoint_frequency": "after_each_generation",
        "cooldown_seconds_after_generation": 180,
        "native_variant": "F4_BLOCKING",
        "native_build_manifest_sha256": sha256(native_manifest_path),
        "native_binary_sha256": EXPECTED_NATIVE_HASHES,
        "test_payload_sha256": None,
    })
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    for name in ("native_build_manifest.json", *EXPECTED_NATIVE_HASHES):
        shutil.copy2(runtime / name, output / name)

    run_path = output / "run.py"
    run_text = run_path.read_text(encoding="utf-8-sig")
    run_text = patch_one(
        run_text,
        r'^        p\["run_control"\]=\{"sha256":sha\(HERE/"run.py"\),"seed_config_sha256":sha\(HERE/"run_config.json"\),\n'
        r'            "preparation_simulator_calls":0,\n'
        r'            "depthmatched_operator_sha256":sha\(HERE/"f4_depthmatched_operator.py"\)\}',
        '        p["run_control"]={"sha256":sha(HERE/"run.py"),"seed_config_sha256":sha(HERE/"run_config.json"),\n'
        '            "preparation_simulator_calls":0,\n'
        '            "depthmatched_operator_sha256":sha(HERE/"f4_depthmatched_operator.py"),\n'
        '            "per_rollout_timeout_seconds":int(settings["rollout_timeout_seconds"]),\n'
        '            "checkpoint_frequency":settings["checkpoint_frequency"],\n'
        '            "cooldown_seconds_after_generation":int(settings["cooldown_seconds_after_generation"]),\n'
        '            "native_build_manifest_sha256":sha(HERE/"native_build_manifest.json")}',
        "training control provenance",
    )
    compile(run_text, str(run_path), "exec")
    run_path.write_text(run_text, encoding="utf-8")

    repo = Path(__file__).resolve().parents[3]
    branch = subprocess.check_output(["git", "-C", str(repo), "branch", "--show-current"], text=True).strip()
    if branch != "training/i49-f4-blocking-seed42":
        raise RuntimeError(f"Unexpected training branch: {branch}")
    revision = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    setup_manifest = {
        "schema": "gpdp-i49-f4-blocking-seed42-training-setup-v1",
        "status": "PREPARED_NOT_PREFLIGHTED",
        "run_root": str(output),
        "training_branch": branch,
        "training_repo_revision_at_preparation": revision,
        "baseline_native_commit": "3c410e13fdcc3cdb19ce6445e678c681a6be3d14",
        "fixedm20_source_commit": "98c9f72d178cda3cca4c9818ab292b716ec1afa0",
        "fixedm20_source_root": str(source),
        "data_root": str(data),
        "instance": 49,
        "orders_total": 3000,
        "train_orders": 2250,
        "train_items": values["EXPECTED_TRAIN_ITEMS"],
        "fleet_count": 100,
        "train75_payload_sha256": values["EXPECTED_TRAIN_PAYLOAD_SHA256"],
        "order_file_sha256": values["EXPECTED_ORDER_FILE_SHA256"],
        "fleet_file_sha256": values["EXPECTED_FLEET_FILE_SHA256"],
        "gp_seed": 42,
        "simulator_seed": 0,
        "feature_set": "F4",
        "population": 100,
        "generations": 10,
        "crossover_probability": 0.80,
        "mutation_probability": 0.20,
        "mutation_operator": "mixed",
        "workers": 12,
        "rollout_timeout_seconds": 7200,
        "checkpoint_frequency": "after_each_generation",
        "cooldown_seconds_after_generation": 180,
        "native_variant": "F4_BLOCKING_release",
        "native_manifest_sha256": sha256(native_manifest_path),
        "native_binary_sha256": EXPECTED_NATIVE_HASHES,
        "test25_scored_or_used_for_selection": False,
        "historical_ledger_modified": False,
        "preparation_simulator_rollouts": 0,
        "python": sys.version,
        "platform": platform.platform(),
    }
    (output / "training_setup_manifest.json").write_text(
        json.dumps(setup_manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(setup_manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
