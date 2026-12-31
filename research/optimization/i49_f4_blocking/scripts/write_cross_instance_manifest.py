"""Combine frozen I41/I57 cases, preflights and release binary identity."""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
EXPERIMENT = ROOT / "research/optimization/i49_f4_blocking"
OUT = EXPERIMENT / "benchmark/cross_instance"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    cases = read_json(OUT / "case_manifest.json")
    build = read_json(EXPERIMENT / "builds/F4_BLOCKING_release.json")
    preflights = {instance: read_json(EXPERIMENT / f"builds/preflight_I{instance}.json")
                  for instance in (41, 57)}
    for instance, preflight in preflights.items():
        if preflight.get("status") != "PASS" or preflight.get("instance") != instance:
            raise ValueError(f"I{instance} preflight did not pass")

    for case in cases["cases"]:
        case["train75_partition_sha256"] = preflights[case["instance"]]["train75_partition_sha256"]
        case["fleet_sha256"] = preflights[case["instance"]]["fleet_sha256"]
        case["train75_source_order_file"] = preflights[case["instance"]]["train75_source_order_file"]

    manifest = {
        "schema": "gpdp-i41-i57-f4-blocking-manifest-v1",
        "base_commit": build.get("base_commit"),
        "variant": "F4_BLOCKING",
        "build_mode": build.get("mode"),
        "native_binary_sha256": build.get("binary_sha256"),
        "macros": build.get("macros"),
        "compiler": build.get("compiler"),
        "configuration": {
            "feature_set": "F4", "gp_seed": 42, "simulator_seed": 0,
            "train_fraction": 0.75, "worker_limit": 12,
            "timeout_seconds_per_rollout": 7200,
        },
        "instance_preflights": {
            str(instance): {
                "source_commit": preflight["source_commit"],
                "train_orders": preflight["train_orders"],
                "train_items": preflight["train_items"],
                "source_orders_count": preflight["source_orders_count"],
                "fleet_count": preflight["runner_fleet_count"],
                "train75_partition_sha256": preflight["train75_partition_sha256"],
                "fleet_sha256": preflight["fleet_sha256"],
                "train75_source_order_file": preflight["train75_source_order_file"],
                "ledger_opened": preflight["ledger_opened"],
                "test25_read": preflight["test25_read"],
            }
            for instance, preflight in preflights.items()
        },
        "source_trees_sha256": cases["source_trees_sha256"],
        "selected_case_count": cases["selected_case_count"],
        "cases": cases["cases"],
        "ledger_access": "not opened",
        "test25_read": False,
    }
    path = OUT / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "cases": len(manifest["cases"]),
                      "manifest": str(path)}, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
