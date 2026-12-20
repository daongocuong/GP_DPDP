"""Continue the existing F4 Depth-matched 5%/10% campaign through I16."""
import argparse
import csv
import hashlib
import io
import json
import msvcrt
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import time

WORKSPACE = Path(__file__).resolve().parents[2]
ROOT = WORKSPACE / "experiments/training/F4-DepthMatched-D2-4_r01"
SOURCE = WORKSPACE / "reports/benchmarks/new10_windows_release/work/source"
DATA = WORKSPACE / "datasets/huawei-xingtian/benchmark"
SEALED = {7, 8, 15, 16}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def sha(path):
    return digest(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def payload_hash(rows):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return digest(buffer.getvalue().encode())


def count_items(rows):
    return sum(int(row[k]) for row in rows for k in ("q_standard", "q_small", "q_box"))


def prepare_case(case):
    instance = case["instance"]
    if instance not in SEALED:
        raise RuntimeError(f"Unexpected pending dataset authorization: {instance}")
    directory = ROOT / case["run_id"]
    if directory.exists():
        verify_snapshot(directory)
        return read(directory / "run_config.json")

    template_instance = 6 if instance <= 8 else 14
    rate = round(case["mutation"] * 100)
    template = ROOT / f'F4_DMD24_I{template_instance:02d}_seed{case["gp_seed"]}_M{rate:02d}'
    snapshot = verify_snapshot(template)
    folder = DATA / f"instance_{instance}"
    orders_file, = folder.glob("50_*.csv" if instance <= 8 else "100_*.csv")
    fleet_file, = folder.glob("vehicle_info*.csv")
    orders = sorted(csv_rows(orders_file), key=lambda row: row["creation_time"])
    train_count = len(orders) * 3 // 4
    train, test = orders[:train_count], orders[train_count:]
    values = {
        "INSTANCE": instance, "TRAIN_ORDER_COUNT": train_count, "TOTAL_SOURCE_ORDERS": len(orders),
        "EXPECTED_TRAIN_ITEMS": count_items(train), "EXPECTED_TOTAL_ITEMS": count_items(orders),
        "EXPECTED_TEST_ITEMS": count_items(test), "EXPECTED_TEST_ORDERS": len(test),
        "EXPECTED_TRAIN_PAYLOAD_SHA256": payload_hash(train),
        "EXPECTED_ORDER_FILE_SHA256": sha(orders_file), "EXPECTED_FLEET_FILE_SHA256": sha(fleet_file),
    }
    runner = (template / "round_a_runner.py").read_text(encoding="utf-8-sig")
    for name, value in values.items():
        runner, count = re.subn(rf"^{name} = .*$", f"{name} = {value!r}", runner, flags=re.MULTILINE)
        if count != 1:
            raise RuntimeError(f"Unexpected snapshot setting: {name}")
    anchor = "    e04.configure_imports()"
    if runner.count(anchor) != 1:
        raise RuntimeError("Unexpected evaluator initialization")
    runner = runner.replace(anchor, anchor + """
    # This experiment explicitly uses a within-instance Train75 split on I1-I16.
    # Enable only the configured instance in this isolated evaluator process.
    import dpdp_sealed
    dpdp_sealed.SEALED = dpdp_sealed.SEALED - {INSTANCE}
""".rstrip())

    config = read(template / "run_config.json")
    config.update({k: v for k, v in case.items() if k != "status"})
    config.update(train_orders=len(train), test_orders=len(test), test_payload_sha256=payload_hash(test),
                  dataset_scope="I1-I16 within-instance Train75; explicit campaign authorization")
    staging = directory.with_name(directory.name + ".preparing")
    staging.mkdir()
    for name in snapshot:
        destination = staging / name
        destination.parent.mkdir(exist_ok=True)
        shutil.copyfile(template / name, destination)
    (staging / "round_a_runner.py").write_text(runner, encoding="utf-8")
    write(staging / "run_config.json", config)
    write(staging / "snapshot.json", {name: sha(staging / name) for name in snapshot})
    staging.rename(directory)
    return config


def verify_snapshot(directory):
    snapshot = read(directory / "snapshot.json")
    for name, checksum in snapshot.items():
        if sha(directory / name) != checksum:
            raise RuntimeError(f"Snapshot changed: {directory / name}")
    return snapshot


def completed(directory):
    path = directory / "complete.json"
    if not path.exists():
        return False
    result = read(path)
    if result["audit"] != "PASS" or result["manifest_sha256"] != sha(directory / "manifest.json"):
        raise RuntimeError(f"Invalid completion evidence: {path}")
    return True


def invoke(directory, mode):
    command = [sys.executable, "-B", "-u", directory / "run.py", "--mode", mode,
               "--workers", "12", "--source-root", SOURCE, "--data-root", DATA]
    env = {**os.environ, "GP_DPDP_WORKSPACE_ROOT": str(WORKSPACE),
           "GP_DPDP_SOURCE_ROOT": str(SOURCE), "GP_DPDP_DATA_ROOT": str(DATA)}
    print(f"{directory.name}: {mode}", flush=True)
    with subprocess.Popen(command, cwd=directory, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, errors="replace") as child:
        for line in child.stdout:
            print(f"[{directory.name}] {line.rstrip()}", flush=True)
        if child.wait():
            raise subprocess.CalledProcessError(child.returncode, command)


def main(rates=(.05, .10), instance_pause_seconds=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "preflight", "run"))
    parser.add_argument("--instance", type=int, action="append")
    parser.add_argument("--seed", type=int, action="append")
    args = parser.parse_args()

    with (ROOT / "campaign.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        matrix_path = ROOT / "matrix.json"
        original = read(matrix_path)
        expected = {(i, s, m) for i in range(1, 17) for s in range(42, 47) for m in rates}
        if len(original) != len(expected) or {(c["instance"], c["gp_seed"], c["mutation"]) for c in original} != expected:
            raise RuntimeError("Unexpected campaign matrix")
        template = next(ROOT / case["run_id"] for case in original if not case.get("status"))
        for name, checksum in read(template / "input_manifest.json")["source_hashes"].items():
            if sha(SOURCE / name) != checksum:
                raise RuntimeError(f"Archived evaluator mismatch: {name}")
        matrix = [prepare_case(case) if case.get("status") == "BLOCKED_SEALED" else case for case in original]
        if matrix != original:
            temporary = matrix_path.with_suffix(".tmp")
            write(temporary, matrix)
            temporary.replace(matrix_path)
        count = sum(completed(ROOT / case["run_id"]) for case in matrix)
        print(f"Campaign I1-I16: {count}/{len(matrix)} complete.", flush=True)
        if args.mode == "prepare":
            return
        previous_instance = None
        for case in matrix:
            if args.instance and case["instance"] not in args.instance:
                continue
            if args.seed and case["gp_seed"] not in args.seed:
                continue
            directory = ROOT / case["run_id"]
            if completed(directory):
                continue
            verify_snapshot(directory)
            if read(directory / "run_config.json") != case:
                raise RuntimeError(f"Matrix mismatch: {directory}")
            preflight = directory / "preflight_checks.json"
            if not preflight.exists() or read(preflight)["status"] != "PASS":
                invoke(directory, "preflight-only")
            if args.mode == "preflight":
                continue
            with sqlite3.connect(directory / "ledger.sqlite") as db:
                started = db.execute("SELECT 1 FROM runs LIMIT 1").fetchone()
            if previous_instance is not None:
                if instance_pause_seconds is None:
                    print("Waiting 30 seconds before the next training run.", flush=True)
                    time.sleep(30)
                elif previous_instance != case["instance"]:
                    print(f"Waiting {instance_pause_seconds} seconds before I{case['instance']}.", flush=True)
                    time.sleep(instance_pause_seconds)
            invoke(directory, "resume" if started else "train")
            previous_instance = case["instance"]
        count = sum(completed(ROOT / case["run_id"]) for case in matrix)
        print(f"Campaign I1-I16: {count}/{len(matrix)} complete.", flush=True)


if __name__ == "__main__":
    main()
