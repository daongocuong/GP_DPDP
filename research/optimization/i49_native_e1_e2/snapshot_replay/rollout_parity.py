"""Run one ledger-free full Train75 rollout with a staged native build."""
from __future__ import annotations

import argparse
import csv
import io
import itertools
import json
import sys
import time
from pathlib import Path


def train_only(_e04, data_root: Path, runner):
    payload_path = data_root / "instance_49" / "3000_1.csv"
    with payload_path.open("rb") as stream:
        payload = b"".join(itertools.islice(stream, 2251))
    digest = runner.sha_bytes(payload)
    if digest != runner.EXPECTED_TRAIN_PAYLOAD_SHA256:
        raise RuntimeError("Train75 source payload SHA-256 mismatch")
    orders = list(csv.DictReader(io.StringIO(payload.decode("utf-8-sig"))))
    return {"payload": payload, "orders": orders,
            "partition_orders_sha256": digest}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--trees-json", type=Path, required=True)
    parser.add_argument("--position", type=int, required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    sys.path.insert(0, str(args.runtime_root.resolve()))
    import round_a_runner as runner
    runner.build_train_partition = lambda e04, data: train_only(e04, data, runner)
    runner.worker_init(args.source_root, args.data_root, args.runtime_root)
    tree = next(row for row in json.loads(args.trees_json.read_text(encoding="utf-8"))
                if row["position"] == args.position)
    task = {
        "eval_key": tree["eval_key"], "seed_gp": 42,
        "trees": [tree["S"], tree["R"]], "architecture": "Q1p",
        "instance": 49, "partition": "train", "feature_set": "F4",
        "capture_decisions": True,
    }
    started = time.perf_counter()
    try:
        result = runner.worker_rollout(task)
        payload = {
            "status": "PASS",
            "variant": args.variant,
            "position": args.position,
            "eval_key": tree["eval_key"],
            "elapsed_seconds": time.perf_counter() - started,
            "J_reported": result.get("J_reported"),
            "J_recalculated": result.get("J_recalculated"),
            "distance_km": result.get("total_distance_km"),
            "tardiness_seconds": result.get("total_delay_seconds"),
            "late_orders": result.get("late_original_orders"),
            "audit_status": result.get("audit_status"),
            "decision_signature_sha256": result.get("decision_signature_sha256"),
            "native_backend": result.get("native_backend"),
        }
    except Exception as error:
        payload = {
            "status": "TIMEOUT" if isinstance(error, TimeoutError) else "ERROR",
            "variant": args.variant,
            "position": args.position,
            "eval_key": tree["eval_key"],
            "elapsed_seconds": time.perf_counter() - started,
            "error_type": type(error).__name__,
            "error": str(error),
            "native_backend": runner._ADAPTER_STATE.get("native_backend"),
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                           encoding="utf-8")
    print(json.dumps(payload, separators=(",", ":")), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
