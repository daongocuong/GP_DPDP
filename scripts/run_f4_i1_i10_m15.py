"""Prepare, train and score the I01-I10 F4 mixed-mutation campaign."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

import resume_f4_depthmatched_i1_i16 as batch

TEMPLATE = batch.ROOT.with_name("F4-DepthMatchedCross-MixedMut-D2-4_I1-I16_M10_r04")
OUTPUT = TEMPLATE.with_name("F4-DepthMatchedCross-MixedMut-D2-4_I1-I10_M15_r01")
RESEARCH = OUTPUT.parent / "f4_deadline_e5_publish/research/results"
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
    for original in batch.read(TEMPLATE / "matrix.json"):
        if not 1 <= original["instance"] <= 10:
            continue
        source = TEMPLATE / original["run_id"]
        name = source.name.removesuffix("_M10") + "_M15"
        target = OUTPUT / name
        config = dict(original, run_id=name, mutation=.15)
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
        batch.write(staging / "run_config.json", config)
        batch.write(staging / "snapshot.json", {name: batch.sha(staging / name) for name in checksums})
        staging.rename(target)
    expected = {(i, s) for i in range(1, 11) for s in range(42, 47)}
    assert len(configs) == 50 and {(c["instance"], c["gp_seed"]) for c in configs} == expected
    batch.write(OUTPUT / "matrix.json", configs)
    return configs


def score(configs, result_path=None):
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
    result_path = result_path or OUTPUT / "test_results.csv"
    temporary = result_path.with_suffix(".tmp")
    with temporary.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(result_path)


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
