"""Exact candidate and group parity check for one captured Graph.batch call."""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path


def same_candidate(a, b):
    # accelerated is an implementation-path bit and may differ; all decision
    # inputs, features and scores must match exactly.
    return a[:3] == b[:3] and a[4:] == b[4:]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--variant-result", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with gzip.open(args.fixture, "rt", encoding="utf-8") as stream:
        fixture = json.load(stream)
    result = json.loads(args.variant_result.read_text(encoding="utf-8"))
    baseline_candidates = fixture["baseline_candidate_records"]
    variant_candidates = result["candidate_records"]
    mismatches = []
    if len(baseline_candidates) != len(variant_candidates):
        mismatches.append({"kind": "candidate_count", "baseline": len(baseline_candidates),
                           "variant": len(variant_candidates)})
    for index, (baseline, variant) in enumerate(zip(baseline_candidates, variant_candidates)):
        if not same_candidate(baseline, variant):
            mismatches.append({"kind": "candidate", "index": index,
                               "baseline": baseline, "variant": variant})
            break
    baseline_result = fixture["baseline_result"]
    variant_result = [result["winners"], result["feasible_candidates"], result["lifo_rejected"],
                      result["capacity_rejected"], result["global_min"], result["global_max"],
                      result["zeros"], result["protected_divisions"], result["saturations"]]
    if baseline_result != variant_result:
        mismatches.append({"kind": "group_result", "baseline": baseline_result,
                           "variant": variant_result})
    recovered = sum(bool(row[3]) and not bool(base[3])
                    for base, row in zip(baseline_candidates, variant_candidates))
    summary = {
        "position": fixture["position"],
        "group_number": fixture["group_number"],
        "baseline_candidates": len(baseline_candidates),
        "variant_candidates": len(variant_candidates),
        "baseline_accelerated": sum(bool(row[3]) for row in baseline_candidates),
        "variant_accelerated": sum(bool(row[3]) for row in variant_candidates),
        "recovered_accelerated_candidates": recovered,
        "candidate_order_and_scores_exact": not any(x["kind"] == "candidate" for x in mismatches)
            and len(baseline_candidates) == len(variant_candidates),
        "group_result_exact": baseline_result == variant_result,
        "status": "PASS" if not mismatches else "FAIL",
        "first_mismatch": mismatches[0] if mismatches else None,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, separators=(",", ":")), flush=True)
    return 0 if not mismatches else 1


if __name__ == "__main__":
    raise SystemExit(main())
