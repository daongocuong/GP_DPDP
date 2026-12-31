"""Freeze the requested saved-tree replay set for I41 and I57."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
EXPERIMENT = ROOT / "research/optimization/i49_f4_blocking"
DIAGNOSTICS = ROOT / "research/diagnostics/i49_seed42_timeout"
REQUESTED = [(41, 38), (41, 12), (41, 42),
             (57, 12), (57, 17), (57, 86), (57, 54), (57, 87)]
EXPECTED = {
    41: {"source_orders": 2000, "train_orders": 1500, "train_items": 3271, "fleet": 50},
    57: {"source_orders": 4000, "train_orders": 3000, "train_items": 6155, "fleet": 100},
}


def tree_sha256(tree: dict) -> str:
    payload = json.dumps(tree, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def main() -> int:
    with (DIAGNOSTICS / "population_g0.csv").open(encoding="utf-8-sig", newline="") as stream:
        population = {int(row["position"]): row for row in csv.DictReader(stream)}
    trees_path = DIAGNOSTICS / "trees_g0.json"
    trees = json.loads(trees_path.read_text(encoding="utf-8-sig"))

    rows = []
    seen: set[tuple[int, int]] = set()
    for instance, position in REQUESTED:
        if (instance, position) in seen:
            raise ValueError(f"duplicate requested instance/position I{instance} P{position}")
        seen.add((instance, position))
        member = population[position]
        tree = trees[position]
        if tree.get("position") != position or tree.get("pair_hash") != member["pair_hash"]:
            raise ValueError(f"saved tree/population identity mismatch at P{position:02d}")
        if tree.get("eval_key") != member["eval_key"]:
            raise ValueError(f"original G0 eval_key mismatch at P{position:02d}")
        pair_hash = member["pair_hash"]
        hashes = [tree_sha256(tree["S"]), tree_sha256(tree["R"])]
        replay_key = hashlib.sha256(
            f"I{instance}:F4:seed42:G0:p{position}:{pair_hash}".encode("utf-8")
        ).hexdigest()
        rows.append({
            "instance": instance,
            "position": position,
            "case_key": f"I{instance}_P{position:02d}",
            "selection_reason": "I41_slow_case_extension" if instance == 41 else "I57_slow_case_extension",
            "original_eval_key": member["eval_key"],
            "replay_eval_key": replay_key,
            "pair_hash": pair_hash,
            "S_tree_sha256": hashes[0],
            "R_tree_sha256": hashes[1],
            "source_orders": EXPECTED[instance]["source_orders"],
            "train_orders": EXPECTED[instance]["train_orders"],
            "expected_train_items": EXPECTED[instance]["train_items"],
            "fleet_count": EXPECTED[instance]["fleet"],
        })

    out = EXPERIMENT / "benchmark/cross_instance"
    out.mkdir(parents=True, exist_ok=True)
    with (out / "cases.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    manifest = {
        "schema": "gpdp-i41-i57-f4-blocking-replay-manifest-v1",
        "variant": "F4_BLOCKING",
        "base_commit": "ab10cebcbdbffd18003408173f8f51dc36bb5dd9",
        "configuration": {"feature_set": "F4", "gp_seed": 42, "simulator_seed": 0,
                          "train_fraction": 0.75, "worker_limit": 12,
                          "rollout_timeout_seconds": 7200},
        "source_trees": str(trees_path),
        "source_trees_sha256": hashlib.sha256(trees_path.read_bytes()).hexdigest(),
        "selected_case_count": len(rows),
        "cases": rows,
        "ledger_access": "not opened",
        "test25_read": False,
    }
    (out / "case_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"case_count": len(rows), "cases": [r["case_key"] for r in rows],
                      "manifest": str(out / "case_manifest.json")}, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
