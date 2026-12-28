"""Run E2-A once on every captured group and compare exact candidate records."""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture-root", type=Path, required=True)
    parser.add_argument("--native-dir", type=Path, required=True)
    parser.add_argument("--output-csv", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    benchmark = here.parent / "benchmark" / "benchmark_batch.py"
    fixtures = sorted(args.fixture_root.glob("p*/*.json.gz"))
    fixtures = [p for p in fixtures if "position_" in p.name and "graph_config" not in p.name]
    rows = []
    with tempfile.TemporaryDirectory(prefix="i49_e2_parity_") as temporary:
        temporary_root = Path(temporary)
        for index, fixture_path in enumerate(fixtures):
            result_path = temporary_root / f"result_{index}.json"
            command = [sys.executable, "-B", str(benchmark), "--fixture", str(fixture_path),
                       "--native-dir", str(args.native_dir), "--variant", "E2A-capture",
                       "--repeats", "1", "--output", str(result_path)]
            subprocess.run(command, check=True, capture_output=True, text=True)
            with gzip.open(fixture_path, "rt", encoding="utf-8") as stream:
                fixture = json.load(stream)
            variant = json.loads(result_path.read_text(encoding="utf-8"))
            baseline = fixture["baseline_candidate_records"]
            current = variant["candidate_records"]
            candidate_order_exact = len(baseline) == len(current) and all(
                a[:3] == b[:3] and a[4:] == b[4:] for a, b in zip(baseline, current))
            baseline_result = fixture["baseline_result"]
            current_result = [variant["winners"], variant["feasible_candidates"],
                              variant["lifo_rejected"], variant["capacity_rejected"],
                              variant["global_min"], variant["global_max"], variant["zeros"],
                              variant["protected_divisions"], variant["saturations"]]
            group_exact = baseline_result == current_result
            recovered = sum(bool(a[3]) == 0 and bool(b[3]) == 1
                            for a, b in zip(baseline, current))
            row = {
                "position": fixture["position"], "group": fixture["group_number"],
                "candidates_baseline": len(baseline), "candidates_e2a": len(current),
                "accelerated_baseline": sum(bool(x[3]) for x in baseline),
                "accelerated_e2a": sum(bool(x[3]) for x in current),
                "recovered_accelerated": recovered,
                "e2a_batch_seconds": variant["median_seconds"],
                "candidate_order_features_scores_exact": candidate_order_exact,
                "group_result_exact": group_exact,
                "status": "PASS" if candidate_order_exact and group_exact else "FAIL",
            }
            rows.append(row)
            if not candidate_order_exact or not group_exact:
                (args.output_json.parent / "first_mismatch.json").write_text(
                    json.dumps({"fixture": str(fixture_path), "baseline": baseline,
                                "variant": current, "baseline_result": baseline_result,
                                "variant_result": current_result}, indent=2) + "\n",
                    encoding="utf-8")
    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else ["position", "group", "status"]
    with args.output_csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    result = {"fixtures": len(rows), "passed": sum(r["status"] == "PASS" for r in rows),
              "failed": sum(r["status"] != "PASS" for r in rows), "rows": rows}
    args.output_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("fixtures", "passed", "failed")}, separators=(",", ":")))
    return 0 if not result["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
