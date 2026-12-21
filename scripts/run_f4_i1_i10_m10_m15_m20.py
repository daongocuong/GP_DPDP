"""Train F4 M10, M15 and M20 on I01-I10 and evaluate E0/E4."""
import argparse
import csv
from decimal import Decimal
import shutil
import sqlite3
from statistics import mean, stdev
import time

import run_f4_i1_i10_m15 as workflow

batch = workflow.batch
TEMPLATE = workflow.TEMPLATE
OUTPUT = TEMPLATE.with_name("F4-DepthMatchedCross-MixedMut-D2-4_I1-I10_M10-M15-M20_r01")
RATES = (10, 15, 20)
INSTANCES = range(1, 11)
SEEDS = range(42, 47)
M20 = TEMPLATE.with_name("F4-DepthMatchedCross-MixedMut-D2-4_I03-I08-I09-I10_M20_r01")
EXTRA_RESULT_SOURCES = ()


def existing_results(matrix):
    configs = {config["run_id"]: config for config in matrix}
    sources = (
        (TEMPLATE, TEMPLATE.parents[1] / "evaluation/M10_vs_M15_I1_I10/m10_test.csv"),
        (workflow.TEMPLATE.with_name("F4-DepthMatchedCross-MixedMut-D2-4_I1-I10_M15_r01"), None),
        (M20, None),
        *EXTRA_RESULT_SOURCES,
        (OUTPUT, OUTPUT / "new_test_results.csv"),
    )
    results = {}
    for directory, path in sources:
        path = path or directory / "test_results.csv"
        if not path.is_file():
            continue
        with path.open(newline="") as handle:
            candidates = list(csv.DictReader(handle))
        pairs = {}
        for row in candidates:
            case = row["run_id"]
            if case in configs:
                variants = pairs.setdefault(case, {})
                if row["variant"] in variants:
                    raise RuntimeError(f"Duplicate test result in {path}: {case}")
                variants[row["variant"]] = row
        for case, variants in pairs.items():
            if set(variants) != {"E0", "E4"}:
                continue
            config = configs[case]
            run = directory / case
            if not batch.completed(run):
                continue
            old_config = batch.read(run / "run_config.json")
            if old_config != config:
                raise RuntimeError(f"Cannot reuse a different configuration: {run}")
            winner_path = run / "winner_asts.json"
            if batch.sha(winner_path) != batch.read(run / "manifest.json")["artifact_sha256"]["winner_asts.json"]:
                raise RuntimeError(f"Champion hash mismatch: {run}")
            winner = batch.read(winner_path)["winner"]
            loc = batch.read(run / "run_control_manifest.json")["initial_locations_sha256"]
            for row in variants.values():
                assert row["audit"] == "PASS" and row["attempt_status"] == "PASS"
                assert row["orders_sha256"] == config["test_payload_sha256"]
                assert row["initial_locations_sha256"] == loc
                assert (row["hash_s"], row["hash_r"]) == (winner["hash_s"], winner["hash_r"])
                assert Decimal(row["train_J"]) == Decimal(winner["train_J"])
            results.setdefault(case, variants)
    return results


def combine(matrix, results):
    rows = [results[c["run_id"]][variant] for c in matrix for variant in ("E0", "E4")]
    temporary = OUTPUT / "test_results.tmp"
    with temporary.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(OUTPUT / "test_results.csv")


def prepare():
    templates = {(row["instance"], row["gp_seed"]): row
                 for row in batch.read(TEMPLATE / "matrix.json") if row["mutation"] == .10}
    matrix = []
    for instance in INSTANCES:
        for rate in RATES:
            for seed in SEEDS:
                original = templates[instance, seed]
                source = TEMPLATE / original["run_id"]
                name = source.name.removesuffix("_M10") + f"_M{rate}"
                target = OUTPUT / name
                config = dict(original, run_id=name, mutation=rate / 100)
                matrix.append(config)
                if target.exists():
                    batch.verify_snapshot(target)
                    if batch.read(target / "run_config.json") != config:
                        raise RuntimeError(f"Configuration mismatch: {target}")
                    continue
                checksums = batch.verify_snapshot(source)
                staging = target.with_suffix(".preparing")
                staging.mkdir()
                for relative in checksums:
                    destination = staging / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source / relative, destination)
                batch.write(staging / "run_config.json", config)
                batch.write(staging / "snapshot.json",
                            {name: batch.sha(staging / name) for name in checksums})
                staging.rename(target)
    batch.write(OUTPUT / "matrix.json", matrix)
    return matrix


def train(matrix):
    previous_instance = None
    for config in matrix:
        directory = OUTPUT / config["run_id"]
        if batch.completed(directory):
            continue
        instance = config["instance"]
        if previous_instance is not None and instance != previous_instance:
            print(f"Waiting 40 seconds before I{instance:02d}.", flush=True)
            time.sleep(40)
        preflight = directory / "preflight_checks.json"
        if not preflight.exists() or batch.read(preflight)["status"] != "PASS":
            batch.invoke(directory, "preflight-only")
        with sqlite3.connect(directory / "ledger.sqlite") as database:
            started = database.execute("SELECT 1 FROM runs LIMIT 1").fetchone()
        batch.invoke(directory, "resume" if started else "train")
        if not batch.completed(directory):
            raise RuntimeError(f"Missing completion evidence: {directory}")
        previous_instance = instance


def summarize():
    groups = {}
    with (OUTPUT / "test_results.csv").open(newline="") as handle:
        for row in csv.DictReader(handle):
            assert row["audit"] == "PASS"
            key = (int(row["instance"]), Decimal(row["mutation"]), row["variant"])
            seed = int(row["gp_seed"])
            group = groups.setdefault(key, {})
            if seed in group:
                raise RuntimeError(f"Duplicate GP seed {seed} for {key}")
            group[seed] = Decimal(row["J"]), Decimal(row["train_J"])
    expected = {(i, Decimal(m) / 100, v) for i in INSTANCES for m in RATES for v in ("E0", "E4")}
    assert groups.keys() == expected
    rows = []
    for (instance, mutation, variant), group in sorted(groups.items()):
        assert set(group) == set(SEEDS)
        test, train_scores = zip(*group.values())
        rows.append(dict(instance=instance, mutation=mutation, variant=variant, n=len(test),
                         test_mean_J=mean(test), test_std_J=stdev(test),
                         train_mean_J=mean(train_scores), train_std_J=stdev(train_scores)))
    temporary = OUTPUT / "mean_std.tmp"
    with temporary.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(OUTPUT / "mean_std.csv")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "run", "test"))
    args = parser.parse_args()
    OUTPUT.mkdir(exist_ok=True)
    with (OUTPUT / "campaign.lock").open("a+b") as lock:
        lock.seek(0)
        batch.msvcrt.locking(lock.fileno(), batch.msvcrt.LK_NBLCK, 1)
        matrix = prepare()
        reused = existing_results(matrix)
        pending = [config for config in matrix if config["run_id"] not in reused]
        print(f"{len(matrix)} configurations: {len(reused)} reusable, {len(pending)} pending at {OUTPUT}", flush=True)
        if args.mode == "prepare":
            return
        if args.mode == "run":
            train(pending)
        if any(not batch.completed(OUTPUT / config["run_id"]) for config in pending):
            raise RuntimeError("Training is incomplete")
        if pending:
            workflow.OUTPUT = OUTPUT
            old_local = OUTPUT / "new_test_results.csv"
            workflow.score(pending, OUTPUT / "pending_test_results.csv")
            with (OUTPUT / "pending_test_results.csv").open(newline="") as handle:
                new_rows = list(csv.DictReader(handle))
            if old_local.is_file():
                with old_local.open(newline="") as handle:
                    new_rows = list(csv.DictReader(handle)) + new_rows
            temporary = old_local.with_suffix(".tmp")
            with temporary.open("w", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(new_rows[0]))
                writer.writeheader()
                writer.writerows(new_rows)
            temporary.replace(old_local)
            reused = existing_results(matrix)
        combine(matrix, reused)
        summarize()


if __name__ == "__main__":
    main()
