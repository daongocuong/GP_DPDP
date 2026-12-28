"""Compare completed full-rollout E0/E2-A summaries and saved ledger signatures."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--population-csv", type=Path, required=True)
    parser.add_argument("--result-dir", type=Path, required=True)
    parser.add_argument("--positions", default="66,71")
    parser.add_argument("--output-csv", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    args = parser.parse_args()
    population = list(csv.DictReader(args.population_csv.open(encoding="utf-8-sig", newline="")))
    fields = ("J_reported", "J_recalculated", "distance_km", "tardiness_seconds",
              "late_orders", "audit_status", "decision_signature_sha256")
    rows = []
    for position in (int(value) for value in args.positions.split(",")):
        e0 = json.loads((args.result_dir / f"rollout_e0_p{position}.json").read_text(encoding="utf-8"))
        e2 = json.loads((args.result_dir / f"rollout_e2a_p{position}.json").read_text(encoding="utf-8"))
        expected = population[position]
        exact = all(e0.get(key) == e2.get(key) for key in fields)
        expected_signature = expected["decision_signature_sha256"]
        expected_j = expected["J"]
        ledger_match = (e0.get("decision_signature_sha256") == expected_signature
                        and e2.get("decision_signature_sha256") == expected_signature
                        and e0.get("J_recalculated") == expected_j
                        and e2.get("J_recalculated") == expected_j)
        rows.append({
            "position": position, "category": expected["group"],
            "E0_seconds": e0["elapsed_seconds"], "E2A_seconds": e2["elapsed_seconds"],
            "rollout_speedup": e0["elapsed_seconds"] / e2["elapsed_seconds"],
            "E0_audit": e0["audit_status"], "E2A_audit": e2["audit_status"],
            "decision_signature_exact": exact,
            "ledger_signature_and_J_match": ledger_match,
            "J": e2["J_recalculated"], "distance_km": e2.get("distance_km"),
            "tardiness_seconds": e2.get("tardiness_seconds"), "late_orders": e2.get("late_orders"),
            "status": "PASS" if exact and ledger_match and e0["audit_status"] == e2["audit_status"] == "PASS" else "FAIL",
        })
    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    result = {"rollouts": len(rows), "passed": sum(row["status"] == "PASS" for row in rows),
              "failed": sum(row["status"] != "PASS" for row in rows), "rows": rows}
    args.output_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("rollouts", "passed", "failed")},
                     separators=(",", ":")))
    return 0 if not result["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
