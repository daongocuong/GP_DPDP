"""Compare completed F4_BLOCKING rollouts with matching saved E0/E2-A runs."""
from __future__ import annotations

import argparse
import csv
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
EXPERIMENT = ROOT / "research/optimization/i49_f4_blocking"
SEMANTIC_FIELDS = (
    "J_reported", "J_recalculated", "total_distance_km", "total_delay_seconds",
    "late_original_orders", "audit_status", "decision_signature_sha256",
)
CONFIG_FIELDS = ("instance", "partition", "orders", "items", "simulator_seed", "seed_gp")


def read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def same_value(left, right) -> bool:
    if left is None or right is None:
        return left == right
    try:
        return Decimal(str(left)) == Decimal(str(right))
    except (InvalidOperation, ValueError):
        return left == right


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-dir", type=Path, default=EXPERIMENT)
    parser.add_argument("--historical-root", type=Path, required=True,
                        help="Saved E0/E2A full_rollout directory")
    args = parser.parse_args()
    exp = args.experiment_dir.resolve()
    historical = args.historical_root.resolve()
    with (exp / "priority_cases.csv").open(encoding="utf-8-sig", newline="") as stream:
        cases = list(csv.DictReader(stream))

    rows = []
    for case in cases:
        position = int(case["position"])
        key = f"P{position:02d}"
        current = read_json(exp / "benchmark/F4_BLOCKING/results" / f"{key}.json") or {}
        for variant in ("E0", "E2A"):
            old_path = historical / variant / "results" / f"I49_p{position}.json"
            old = read_json(old_path)
            row = {
                "position": position,
                "pair_hash": case["pair_hash"],
                "variant": variant,
                "F4_BLOCKING_status": current.get("status"),
                "historical_status": old.get("status") if old else "NO_SAVED_RESULT",
                "historical_pair_hash": old.get("pair_hash") if old else None,
                "identity_match": None,
                "semantic_parity": "NO_SAVED_RESULT",
                "mismatch_fields": "",
                "F4_BLOCKING_runtime_seconds": current.get("runtime_seconds"),
                "historical_elapsed_seconds": None,
                "contextual_ratio_only": None,
                "historical_worker_pool_limit": old.get("benchmark_worker_pool_limit") if old else None,
                "historical_native_sha256": old.get("native_backend", {}).get("f4batch_sha256") if old else None,
                "F4_BLOCKING_decision_signature_sha256": current.get("decision_signature_sha256"),
                "historical_decision_signature_sha256": old.get("decision_signature_sha256") if old else None,
            }
            for field in SEMANTIC_FIELDS:
                row[f"F4_BLOCKING_{field}"] = current.get(field)
                row[f"historical_{field}"] = old.get(field) if old else None
            if old:
                row["historical_elapsed_seconds"] = old.get("elapsed_seconds")
                row["identity_match"] = (
                    old.get("pair_hash") == current.get("pair_hash")
                    and old.get("tree_hashes_ordered") == current.get("tree_hashes_ordered")
                    and all(old.get(field) == current.get(field) for field in CONFIG_FIELDS)
                )
                if old.get("status") == "PASS" and current.get("status") == "PASS" and row["identity_match"]:
                    mismatches = [field for field in SEMANTIC_FIELDS
                                  if not same_value(old.get(field), current.get(field))]
                    row["mismatch_fields"] = ";".join(mismatches)
                    row["semantic_parity"] = "PASS" if not mismatches else "FAIL"
                    old_seconds = old.get("elapsed_seconds")
                    new_seconds = current.get("runtime_seconds")
                    if old_seconds and new_seconds:
                        row["contextual_ratio_only"] = float(old_seconds) / float(new_seconds)
                elif old.get("status") != "PASS":
                    row["semantic_parity"] = "INCOMPLETE_REFERENCE"
                elif not row["identity_match"]:
                    row["semantic_parity"] = "UNCOMPARABLE_IDENTITY"
                else:
                    row["semantic_parity"] = "INCOMPLETE_F4_BLOCKING"
            rows.append(row)

    csv_path = exp / "benchmark/rollout_parity.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else ["position", "variant", "semantic_parity"]
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    counts: dict[str, int] = {}
    for row in rows:
        counts[row["semantic_parity"]] = counts.get(row["semantic_parity"], 0) + 1
    summary = {
        "schema": "gpdp-i49-f4-blocking-historical-parity-v1",
        "historical_root_label": "E0/E2A saved full_rollout results supplied at execution",
        "comparisons": len(rows),
        "counts": counts,
        "semantic_fields": list(SEMANTIC_FIELDS),
        "identity_fields": ["pair_hash", "tree_hashes_ordered", *CONFIG_FIELDS],
        "runtime_ratios_are_official_speedups": False,
        "runtime_ratio_caveat": "Historical results used a 16-worker pool limit; F4_BLOCKING used 12. Ratios are contextual only.",
        "csv": str(csv_path),
    }
    (exp / "benchmark/rollout_parity_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, separators=(",", ":")), flush=True)
    return 1 if counts.get("FAIL", 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())
