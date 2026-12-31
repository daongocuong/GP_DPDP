"""Verify and freeze the saved I49 seed-42 tree pairs for F4_BLOCKING replay."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
PRIORITY_EXTRA = {12, 17, 38, 41, 42, 54, 86}


def sha_tree(tree: dict) -> str:
    payload = json.dumps(tree, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def prior_result(path: Path, expected_hashes: list[str]) -> dict:
    if not path.is_file():
        return {"status": "NO_SAVED_RESULT"}
    try:
        outer = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"status": "UNREADABLE", "error": str(exc)}
    value = outer.get("result", outer)
    status = value.get("status", outer.get("status", "UNKNOWN"))
    hashes = value.get("tree_hashes_ordered")
    if hashes is not None and hashes != expected_hashes:
        raise ValueError(f"saved result tree hash mismatch: {path}")
    return {
        "status": status,
        "runtime_seconds": value.get("elapsed_seconds", value.get("parent_wall_seconds")),
        "tree_hashes_verified": hashes == expected_hashes if hashes is not None else None,
        "native_f4batch_sha256": value.get("native_backend", {}).get("f4batch_sha256"),
        "audit_status": value.get("audit_status"),
        "decision_signature_sha256": value.get("decision_signature_sha256"),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", type=Path, default=ROOT)
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "research/optimization/i49_f4_blocking")
    args = parser.parse_args()
    repo = args.repository.resolve()
    out = args.output_dir.resolve()
    diagnostics = repo / "research/diagnostics/i49_seed42_timeout"
    with (diagnostics / "population_g0.csv").open(encoding="utf-8-sig", newline="") as stream:
        population = {int(row["position"]): row for row in csv.DictReader(stream)}
    trees = json.loads((diagnostics / "trees_g0.json").read_text(encoding="utf-8-sig"))
    failed = {position for position, row in population.items() if row["status"] == "FAIL"}
    if len(failed) != 17:
        raise ValueError(f"expected 17 G0 timeout positions, found {len(failed)}")
    positions = sorted(failed | PRIORITY_EXTRA)
    if len(positions) != 20:
        raise ValueError(f"expected 20 unique selected positions, found {len(positions)}")

    old_root = repo / "research/optimization/i49_native_e1_e2/benchmark/full_rollout"
    rows: list[dict] = []
    seen_pairs: dict[str, int] = {}
    for position in positions:
        member = population[position]
        tree_row = trees[position]
        if tree_row.get("position") != position:
            raise ValueError(f"tree JSON position mismatch at P{position:02d}")
        if tree_row.get("pair_hash") != member["pair_hash"]:
            raise ValueError(f"pair_hash mismatch at P{position:02d}")
        if tree_row.get("eval_key") != member["eval_key"]:
            raise ValueError(f"original eval_key mismatch at P{position:02d}")

        tree_hashes = [sha_tree(tree_row["S"]), sha_tree(tree_row["R"])]
        replay_eval_key = hashlib.sha256(
            f"I49:F4:seed42:G0:p{position}:{member['pair_hash']}".encode("utf-8")
        ).hexdigest()
        if member["pair_hash"] in seen_pairs:
            raise ValueError(
                f"duplicate tree pair: P{position:02d} duplicates P{seen_pairs[member['pair_hash']]:02d}"
            )
        seen_pairs[member["pair_hash"]] = position

        old: dict[str, dict] = {}
        for variant in ("E0", "E2A"):
            old[variant] = prior_result(
                old_root / variant / "results" / f"I49_p{position:02d}.json", tree_hashes
            )

        labels = []
        if position in failed:
            labels.append("3600s_timeout_G0")
        if position in PRIORITY_EXTRA:
            labels.append("explicit_priority")
        rank = (0 if position == 42 else
                1 + sorted(failed - {42}).index(position) if position in failed else
                100 + sorted(PRIORITY_EXTRA - failed).index(position))
        rows.append({
            "priority_rank": rank,
            "instance": 49,
            "position": position,
            "selection_reason": ";".join(labels),
            "g0_group": member["group"],
            "g0_history": member["history"],
            "original_eval_key": member["eval_key"],
            "replay_eval_key": replay_eval_key,
            "pair_hash": member["pair_hash"],
            "S_tree_sha256": tree_hashes[0],
            "R_tree_sha256": tree_hashes[1],
            "S_expression": member["S_expression"],
            "R_expression": member["R_expression"],
            "old_E0_status": old["E0"]["status"],
            "old_E0_runtime_seconds": old["E0"].get("runtime_seconds"),
            "old_E0_native_f4batch_sha256": old["E0"].get("native_f4batch_sha256"),
            "old_E0_audit_status": old["E0"].get("audit_status"),
            "old_E0_decision_signature_sha256": old["E0"].get("decision_signature_sha256"),
            "old_E2A_status": old["E2A"]["status"],
            "old_E2A_runtime_seconds": old["E2A"].get("runtime_seconds"),
            "old_E2A_native_f4batch_sha256": old["E2A"].get("native_f4batch_sha256"),
            "old_E2A_audit_status": old["E2A"].get("audit_status"),
            "old_E2A_decision_signature_sha256": old["E2A"].get("decision_signature_sha256"),
        })

    rows.sort(key=lambda row: row["priority_rank"])
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "priority_cases.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (out / "priority_cases.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({"timeout_g0_count": len(failed), "unique_selected_count": len(rows),
                      "priority_positions": [row["position"] for row in rows],
                      "csv": str(csv_path)}, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
