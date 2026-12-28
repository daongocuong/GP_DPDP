"""Release build comparison for all saved, exact Graph.batch snapshots."""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path


def run_one(script, fixture, native_dir, variant, repeats, output):
    command = [sys.executable, "-B", str(script), "--fixture", str(fixture),
               "--native-dir", str(native_dir), "--variant", variant,
               "--repeats", str(repeats), "--warmup", "--output", str(output)]
    subprocess.run(command, check=True)
    return json.loads(output.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture-root", type=Path, required=True)
    parser.add_argument("--e0-native-dir", type=Path, required=True)
    parser.add_argument("--e2-native-dir", type=Path, required=True)
    parser.add_argument("--measurements-dir", type=Path, required=True)
    parser.add_argument("--summary-csv", type=Path, required=True)
    parser.add_argument("--summary-json", type=Path, required=True)
    parser.add_argument("--existing-results-dir", type=Path)
    parser.add_argument("--force-e2", action="store_true",
                        help="re-measure E2A with the current native directory even if output exists")
    args = parser.parse_args()
    benchmark = Path(__file__).resolve().parent / "benchmark_batch.py"
    fixtures = sorted(args.fixture_root.glob("p*/*.json.gz"))
    fixtures = [p for p in fixtures if "position_" in p.name and "graph_config" not in p.name]
    args.measurements_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for fixture in fixtures:
        name = fixture.stem.removesuffix(".json")
        position = int(fixture.name.split("_")[1])
        group = int(fixture.name.split("_")[3].split(".")[0])
        e0_path = args.measurements_dir / f"E0_p{position}_g{group}.json"
        e2_path = args.measurements_dir / f"E2A_p{position}_g{group}.json"
        old_e0 = args.existing_results_dir / f"e0_p{position}_{group}.json" if args.existing_results_dir else None
        old_e2 = args.existing_results_dir / f"e2a_p{position}_{group}.json" if args.existing_results_dir else None
        if e0_path.exists():
            e0 = json.loads(e0_path.read_text(encoding="utf-8"))
        elif old_e0 and old_e0.is_file():
            shutil.copy2(old_e0, e0_path)
            e0 = json.loads(e0_path.read_text(encoding="utf-8"))
        else:
            e0_repeats = 3 if (position == 42 and group == 1468) else 5
            e0 = run_one(benchmark, fixture, args.e0_native_dir, "E0-release",
                         e0_repeats, e0_path)
        if e2_path.exists() and not args.force_e2:
            e2 = json.loads(e2_path.read_text(encoding="utf-8"))
        elif old_e2 and old_e2.is_file() and not args.force_e2:
            shutil.copy2(old_e2, e2_path)
            e2 = json.loads(e2_path.read_text(encoding="utf-8"))
        else:
            e2 = run_one(benchmark, fixture, args.e2_native_dir, "E2A-release", 5, e2_path)
        speedup = e0["median_seconds"] / e2["median_seconds"]
        row = {
            "position": position, "group": group,
            "E0_repeats": len(e0["samples_seconds"]), "E0_warmup_s": e0["warmup_seconds"],
            "E0_median_s": e0["median_seconds"], "E0_min_s": e0["min_seconds"],
            "E0_max_s": e0["max_seconds"],
            "E2A_repeats": len(e2["samples_seconds"]), "E2A_warmup_s": e2["warmup_seconds"],
            "E2A_median_s": e2["median_seconds"], "E2A_min_s": e2["min_seconds"],
            "E2A_max_s": e2["max_seconds"],
            "speedup": speedup,
            "E0_candidates": e0["feasible_candidates"], "E2A_candidates": e2["feasible_candidates"],
            "E0_accelerated": e0["accelerated_candidates_per_call"],
            "E2A_accelerated": e2["accelerated_candidates_per_call"],
            "status": "PASS" if e0["feasible_candidates"] == e2["feasible_candidates"] else "FAIL",
        }
        rows.append(row)
        print(json.dumps({"position": position, "group": group, "E0_s": row["E0_median_s"],
                          "E2A_s": row["E2A_median_s"], "speedup": speedup},
                         separators=(",", ":")), flush=True)
    args.summary_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.summary_csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    result = {"groups": len(rows), "status": "PASS" if all(r["status"] == "PASS" for r in rows) else "FAIL",
              "rows": rows}
    args.summary_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
