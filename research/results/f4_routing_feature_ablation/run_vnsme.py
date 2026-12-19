"""Score VNSME on the exact Train75 and Test25 payloads used by GP."""
import importlib.metadata
import json
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

from run_study import BASE, INSTANCES, OUT, REPO, RUNS, WORKSPACE, batch

SIM = REPO / "dvrpsim"
VENDOR = WORKSPACE / "experiments/evaluation/VNSME_I10_Test25_20261219_012918328/vnsme_build"


def simulate(args):
    sys.path[:0] = [str(batch.SOURCE), str(batch.SOURCE / "examples/case_studies/dpdp"), str(batch.SOURCE / "src"), str(SIM), str(SIM / "src")]
    from baselines import vnsme
    vnsme.VENDOR = VENDOR
    version = importlib.metadata.version
    importlib.metadata.version = lambda name: "source checkout" if name == "dvrpsim" else version(name)
    sys.argv = [str(SIM / "run_dpdp_insertion.py"), *args]
    runpy.run_path(sys.argv[0], run_name="__main__")


def main():
    for instance in map(int, sys.argv[1:] or INSTANCES):
        source = BASE / f"F4_DMC_MIXW_D24_I{instance:02d}_seed42_M10"
        c = batch.read(source / "run_config.json")
        provenance = batch.read(source / "run_control_manifest.json")
        protocol = batch.read(source / "protocol.json")
        data = batch.DATA / f"instance_{instance}"
        orders, = (p for p in data.glob("*.csv") if not p.name.startswith("vehicle_info_"))
        fleet, = data.glob("vehicle_info_*.csv")
        rows = sorted(batch.csv_rows(orders), key=lambda row: row["creation_time"])
        for partition, rows, sha in (
            ("test25", rows[c["train_orders"]:], c["test_payload_sha256"]),
            ("train75", rows[:c["train_orders"]], protocol["data"]["train_payload_sha256"]),
        ):
            if batch.payload_hash(rows) != sha:
                raise ValueError(f"GP/VNSME partition mismatch for I{instance} {partition}")
            dest = OUT / "vnsme" / f"I{instance:02d}" / partition
            if (dest / "comparison.json").exists():
                continue
            run = RUNS / "vnsme" / partition / f"instance_{instance}"
            source_dir = run / "input"
            source_dir.mkdir(parents=True, exist_ok=True)
            import csv
            with (source_dir / f"{len(rows)}_split.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            shutil.copyfile(fleet, source_dir / fleet.name)
            raw = run / "output"
            if not (raw / "result.json").exists():
                command = [SIM / ".venv/Scripts/python.exe", "-B", __file__, "--simulate", "--policy", "vnsme",
                           "--instance-directory", str(source_dir), "--data-directory", str(batch.DATA),
                           "--output", str(raw), "--seed", "0", "--contract-version", "dpdp-execution-commitment-v3",
                           "--vnsme-search-budget-seconds", "1", "--wall-seconds", "1200",
                           "--stage-partition", partition]
                subprocess.run(command, check=True)
            sys.path.insert(0, str(batch.SOURCE))
            from dpdp_dataset import resolve_inputs
            from dpdp_v3_independent_audit import audit as audit_trace
            paths = resolve_inputs(instance_directory=source_dir, data_directory=batch.DATA)
            report = audit_trace(raw, paths)
            batch.write(raw / "independent_audit.json", report)
            print(instance, partition, report, flush=True)
            dest.mkdir(parents=True, exist_ok=True)
            for name in ("result.json", "manifest.json", "independent_audit.json"):
                if (raw / name).exists():
                    shutil.copyfile(raw / name, dest / name)
            result = batch.read(raw / "result.json")
            manifest = batch.read(raw / "manifest.json")
            expected = provenance["initial_locations_sha256"]
            initial = manifest["initial_locations"]
            actual = batch.digest(json.dumps(initial, sort_keys=True, separators=(",", ":")).encode())
            if actual != expected:
                raise ValueError(f"Initial location mismatch: {actual} != {expected}")
            verification = result.get("verification") or result.get("independent_score")
            if verification is None:
                verification = next(v for v in result.values() if isinstance(v, dict) and "total_score" in v)
            audit = batch.read(raw / "independent_audit.json")
            if not result["valid"] or not result["contract_complete"] or not verification["valid"] or audit["status"] != "PASS":
                raise ValueError(f"VNSME run failed validation: {raw}")
            batch.write(dest / "comparison.json", dict(instance=instance, partition=partition,
                        orders_sha256=sha, initial_locations_sha256=actual, search_budget_seconds=1,
                        J=verification["total_score"], km=verification["total_distance_km"],
                        delay_seconds=verification["total_tardiness_seconds"],
                        late_orders=verification["late_original_orders"], wall_seconds=result["total_wall_seconds"]))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--simulate"]:
        simulate(sys.argv[2:])
    else:
        main()
