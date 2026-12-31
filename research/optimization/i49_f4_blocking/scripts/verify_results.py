"""Audit F4_BLOCKING rollout outputs against the pinned manifest and build."""
from __future__ import annotations

import argparse
import csv
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
EXPERIMENT = ROOT / "research/optimization/i49_f4_blocking"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def decimal(value):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-dir", type=Path, default=EXPERIMENT)
    args = parser.parse_args()
    exp = args.experiment_dir.resolve()
    manifest = read_json(exp / "builds/F4_BLOCKING_release.json")
    expected_orders_hash = manifest.get("train75_source_prefix_sha256")
    expected_backend = manifest.get("binary_sha256", {}).get("f4batch.cp313-win_amd64.pyd")
    with (exp / "priority_cases.csv").open(encoding="utf-8-sig", newline="") as stream:
        cases = list(csv.DictReader(stream))

    failures: list[dict] = []
    checked = []
    for case in cases:
        position = int(case["position"])
        key = f"P{position:02d}"
        path = exp / "benchmark/F4_BLOCKING/results" / f"{key}.json"
        try:
            result = read_json(path)
        except (OSError, json.JSONDecodeError) as exc:
            failures.append({"case": key, "check": "result_json", "actual": str(exc)})
            continue

        checks = {
            "status_pass": result.get("status") == "PASS",
            "instance_49": result.get("instance") == 49,
            "position_matches": result.get("position") == position,
            "partition_train": result.get("partition") == "train",
            "orders_2250": result.get("orders") == 2250,
            "items_4796": result.get("items") == 4796,
            "simulator_seed_0": result.get("simulator_seed") == 0,
            "gp_seed_42": result.get("seed_gp") == 42,
            "pair_hash_matches": result.get("pair_hash") == case["pair_hash"],
            "s_tree_hash_matches": (result.get("tree_hashes_ordered", [None, None])[0]
                                     == case["S_tree_sha256"]),
            "r_tree_hash_matches": (result.get("tree_hashes_ordered", [None, None])[1]
                                     == case["R_tree_sha256"]),
            "original_eval_key_matches": result.get("original_eval_key") == case["original_eval_key"],
            "replay_eval_key_matches": result.get("eval_key") == case["replay_eval_key"],
            "train75_hash_matches": (result.get("orders_sha256") == expected_orders_hash
                                     and result.get("partition_orders_sha256") == expected_orders_hash),
            "native_hash_matches": result.get("native_backend", {}).get("f4batch_sha256") == expected_backend,
            "audit_pass": result.get("audit_status") == "PASS",
            "j_recalculated_exact": (decimal(result.get("J_reported")) is not None
                                      and decimal(result.get("J_reported"))
                                      == decimal(result.get("J_recalculated"))
                                      and decimal(result.get("J_error")) == Decimal(0)),
            "fitness_assigned": result.get("fitness_assigned") is True,
            "worker_limit_12": result.get("benchmark_worker_pool_limit") == 12,
            "single_rollout_process": result.get("workers") == 1,
        }
        checked.append({"case": key, "checks": checks,
                        "runtime_seconds": result.get("runtime_seconds"),
                        "rollout_wall_seconds": result.get("rollout_wall_seconds"),
                        "process_cpu_seconds": result.get("process_cpu_seconds"),
                        "audit_status": result.get("audit_status"),
                        "decision_signature_sha256": result.get("decision_signature_sha256")})
        failures.extend({"case": key, "check": name, "actual": result.get(name)}
                        for name, passed in checks.items() if not passed)

    summary = {
        "schema": "gpdp-i49-f4-blocking-result-integrity-v1",
        "expected_case_count": 20,
        "cases_in_manifest": len(cases),
        "results_checked": len(checked),
        "passed": not failures and len(checked) == 20 and len(cases) == 20,
        "failures": failures,
        "checks_per_case": checked,
        "ledger_or_checkpoint_accessed": False,
    }
    output = exp / "benchmark/result_integrity.json"
    output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": summary["passed"], "results_checked": len(checked),
                      "failure_count": len(failures), "output": str(output)}, separators=(",", ":")))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
