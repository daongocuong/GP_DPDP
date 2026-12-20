"""Check native batches after replacing rollout-local order indexes."""
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RESULT_FIELDS = (
    "decision_signature_sha256", "initial_locations_sha256", "total_distance_km",
    "total_delay_seconds", "J_recalculated", "audit_status", "audit_decisions",
    "physical_deliveries", "orders", "items",
)
DIAGNOSTIC_FIELDS = (
    "candidate_count", "sequencing_evaluations", "routing_evaluations",
    "terminal_values", "candidate_sets",
)


def load(folder, instance):
    path = next((ROOT / folder).glob(f"I{instance}_*.json"))
    return json.loads(path.read_text(encoding="utf-8"))


def equal(left, right):
    return json.dumps(left, sort_keys=True, separators=(",", ":")) == json.dumps(
        right, sort_keys=True, separators=(",", ":")
    )


def main():
    rows = []
    for instance in (41, 49, 57):
        baseline = load("semantic2_new10_G0_P7", instance)
        experiment = load("semantic2_fast2a_G0_P7", instance)
        left, right = baseline["batch_frames"], experiment["batch_frames"]
        row = {
            "instance": instance,
            "tree_hashes_match": baseline["trees"] == experiment["trees"],
            "partition_match": baseline["partition_sha256"] == experiment["partition_sha256"],
            "batch_count_new10": len(left),
            "batch_count_fast2a": len(right),
            "raw_argument_differences": sum(a[0] != b[0] for a, b in zip(left, right)),
            "batch_result_differences": sum(a[1] != b[1] for a, b in zip(left, right)),
            "canonical_batch_differences": sum(a[2] != b[2] for a, b in zip(left, right)),
            "canonical_batch_stream_match": baseline.get("batch_canonical_trace_sha256")
            == experiment.get("batch_canonical_trace_sha256"),
            "batch_result_stream_match": baseline.get("batch_result_trace_sha256")
            == experiment.get("batch_result_trace_sha256"),
            "rank_trace_match": baseline.get("rank_trace_sha256") == experiment.get("rank_trace_sha256"),
            "result_fields_match": all(
                equal(baseline["result"].get(field), experiment["result"].get(field))
                for field in RESULT_FIELDS
            ),
            "diagnostic_fields_match": all(
                equal(baseline["diagnostics"].get(field), experiment["diagnostics"].get(field))
                for field in DIAGNOSTIC_FIELDS
            ),
            "audit_pass": baseline["result"].get("audit_status") == "PASS"
            and experiment["result"].get("audit_status") == "PASS",
        }
        row["semantic_parity"] = all(
            row[field]
            for field in (
                "tree_hashes_match", "partition_match", "rank_trace_match",
                "result_fields_match", "diagnostic_fields_match", "audit_pass",
                "canonical_batch_stream_match", "batch_result_stream_match",
            )
        ) and row["batch_count_new10"] == row["batch_count_fast2a"] \
            and row["batch_result_differences"] == 0 \
            and row["canonical_batch_differences"] == 0
        rows.append(row)
    destination = ROOT / "semantic_batch_parity.json"
    destination.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rows, indent=2))
    if not all(row["semantic_parity"] for row in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
