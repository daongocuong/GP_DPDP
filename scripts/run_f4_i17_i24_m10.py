"""Prepare, train and score the I17-I24 F4 mixed-mutation campaign."""
import argparse
import csv
import json
import os
import re
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

import resume_f4_depthmatched_i1_i16 as batch

TEMPLATE = batch.ROOT.with_name("F4-DepthMatchedCross-MixedMut-D2-4_I1-I16_M10_r04")
OUTPUT = TEMPLATE.with_name("F4-DepthMatchedCross-MixedMut-D2-4_I17-I24_M10_r01")
RESEARCH = OUTPUT.parent / "f4_deadline_e5_publish/research/results"
INSTANCES = tuple(range(17, 25))
E4_NATIVE = OUTPUT.parent / "f4_adaptive_publish_r01/research/results/f4_deadline_aware_selection/native"
REPLAY = RESEARCH / "f4_deadline_aware_selection"
E4_CODE = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import replay
directory = Path(sys.argv[2])
replay.run_path = lambda method, case: directory
replay.replay('r04', directory.name, 'E4')
"""


def prepare():
    configs = []
    templates = {c["gp_seed"]: c for c in batch.read(TEMPLATE / "matrix.json") if c["instance"] == 16}
    for instance, seed in ((i, s) for i in INSTANCES for s in range(42, 47)):
        original = templates[seed]
        source = TEMPLATE / original["run_id"]
        name = f"F4_DMC_MIXW_D24_I{instance:02d}_seed{seed}_M10"
        target = OUTPUT / name
        folder = batch.DATA / f"instance_{instance}"
        orders_file, = folder.glob("300_*.csv")
        fleet_file, = folder.glob("vehicle_info*.csv")
        orders = sorted(batch.csv_rows(orders_file),
                        key=lambda row: tuple(map(int, row["creation_time"].split(":"))))
        train_count = len(orders) * 3 // 4
        train, test = orders[:train_count], orders[train_count:]
        fleet = len(batch.csv_rows(fleet_file))
        assert len(orders) == 300 and fleet == 20
        config = dict(original, run_id=name, instance=instance, train_orders=len(train),
                      test_orders=len(test), test_payload_sha256=batch.payload_hash(test),
                      dataset_scope="I17-I24 within-instance Train75")
        values = dict(INSTANCE=instance, TRAIN_ORDER_COUNT=len(train), TOTAL_SOURCE_ORDERS=len(orders),
                      EXPECTED_TRAIN_ITEMS=batch.count_items(train), EXPECTED_TOTAL_ITEMS=batch.count_items(orders),
                      EXPECTED_TEST_ITEMS=batch.count_items(test), EXPECTED_TEST_ORDERS=len(test),
                      FLEET_COUNT=fleet, DISTANCE_DIVISOR=fleet,
                      EXPECTED_TRAIN_PAYLOAD_SHA256=batch.payload_hash(train),
                      EXPECTED_ORDER_FILE_SHA256=batch.sha(orders_file), EXPECTED_FLEET_FILE_SHA256=batch.sha(fleet_file))
        configs.append(config)
        if target.exists():
            batch.verify_snapshot(target)
            if batch.read(target / "run_config.json") != config:
                raise ValueError(f"Unexpected configuration in {target}")
            continue
        checksums = batch.verify_snapshot(source)
        staging = target.with_suffix(".preparing")
        staging.mkdir()
        for relative in checksums:
            destination = staging / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / relative, destination)
        runner = staging / "round_a_runner.py"
        runner_code = runner.read_text(encoding="utf-8-sig")
        for setting, value in values.items():
            runner_code, count = re.subn(rf"^{setting} = .*$", f"{setting} = {value!r}",
                                         runner_code, flags=re.MULTILINE)
            if count != 1:
                raise RuntimeError(f"Unexpected runner setting: {setting}")
        runner.write_text(runner_code, encoding="utf-8")
        batch.write(staging / "run_config.json", config)
        batch.write(staging / "snapshot.json", {name: batch.sha(staging / name) for name in checksums})
        staging.rename(target)
    expected = {(i, s) for i in INSTANCES for s in range(42, 47)}
    assert len(configs) == len(expected) and {(c["instance"], c["gp_seed"]) for c in configs} == expected
    batch.write(OUTPUT / "matrix.json", configs)
    return configs


def score(configs):
    env = dict(os.environ, GP_DPDP_TEST25_CAMPAIGN=str(OUTPUT))
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(E4_NATIVE), env.get("PYTHONPATH")]))
    rows = []
    for config in configs:
        case = config["run_id"]
        e0_output = subprocess.check_output(
            [sys.executable, "-B", str(Path(__file__).with_name("score_f4_depthmatched_test25.py")), case],
            env=env, text=True)
        e4_output = subprocess.check_output(
            [sys.executable, "-B", "-c", E4_CODE, str(REPLAY), str(OUTPUT / case)],
            env=env, text=True)
        e0 = json.loads(e0_output.splitlines()[-1])
        e4 = json.loads(e4_output.splitlines()[-1])["result"]
        for field in ("orders_sha256", "initial_locations_sha256", "hash_s", "hash_r"):
            assert e0[field] == e4[field], (case, field)
        for variant, result in (("E0", e0), ("E4", e4)):
            assert result["audit"] == "PASS", (case, variant)
            rows.append(dict(variant=variant, **{field: result[field] for field in e0}))
        print(case, "E0", e0["J"], "E4", e4["J"], flush=True)
    temporary = OUTPUT / "test_results.tmp"
    with temporary.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(OUTPUT / "test_results.csv")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "run", "test"))
    args = parser.parse_args()
    OUTPUT.mkdir(exist_ok=True)
    with (OUTPUT / "campaign.lock").open("a+b") as lock:
        lock.seek(0)
        batch.msvcrt.locking(lock.fileno(), batch.msvcrt.LK_NBLCK, 1)
        configs = prepare()
        print(f"{len(configs)} configurations at {OUTPUT}", flush=True)
        if args.mode == "prepare":
            return
        for config in configs:
            directory = OUTPUT / config["run_id"]
            if batch.completed(directory):
                continue
            if args.mode == "test":
                raise RuntimeError(f"Training incomplete: {directory}")
            preflight = directory / "preflight_checks.json"
            if not preflight.exists() or batch.read(preflight)["status"] != "PASS":
                batch.invoke(directory, "preflight-only")
            with sqlite3.connect(directory / "ledger.sqlite") as database:
                started = database.execute("SELECT 1 FROM runs LIMIT 1").fetchone()
            batch.invoke(directory, "resume" if started else "train")
            if not batch.completed(directory):
                raise RuntimeError(f"Missing completion evidence: {directory}")
        score(configs)


if __name__ == "__main__":
    main()
