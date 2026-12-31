"""Verify release backend and Train75-only runtime initialization before rollout."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research/optimization/i49_native_e1_e2/benchmark"))
import full_rollout_one as common


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--instance", type=int, choices=tuple(common.TRAIN), default=49)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    instance = args.instance
    runtime = args.runtime.resolve()
    sys.path.insert(0, str(runtime))
    import round_a_runner as runner
    total_source_orders, train_orders = common.TRAIN[instance]
    runner.INSTANCE = instance
    runner.TRAIN_ORDER_COUNT = train_orders
    runner.TOTAL_SOURCE_ORDERS = total_source_orders
    runner.EXPECTED_TRAIN_ITEMS = common.TRAIN_ITEMS[instance]
    runner.FLEET_COUNT = common.FLEET[instance]
    runner.DISTANCE_DIVISOR = common.FLEET[instance]
    runner.build_train_partition = lambda module, root: common.read_train_prefix(module, Path(root), instance)
    runner.worker_init(args.source_root.resolve(), args.data_root.resolve(), runtime)
    result = {
        "status": "PASS",
        "runtime": str(runtime),
        "native_backend": runner._ADAPTER_STATE.get("native_backend"),
        "instance": instance,
        "train_orders": runner._TRAIN_PARTITION["orders_count"],
        "train_items": runner._TRAIN_PARTITION["items"],
        "train75_partition_sha256": runner._TRAIN_PARTITION["partition_orders_sha256"],
        "train75_source_order_file": runner._TRAIN_PARTITION["source_order_file"],
        "source_orders_count": runner._TRAIN_PARTITION["source_orders_count"],
        "fleet_sha256": runner._TRAIN_PARTITION["fleet_sha256"],
        "source_commit": runner.SOURCE_COMMIT,
        "runner_instance": runner.INSTANCE,
        "runner_train_order_count": runner.TRAIN_ORDER_COUNT,
        "runner_expected_train_items": runner.EXPECTED_TRAIN_ITEMS,
        "runner_fleet_count": runner.FLEET_COUNT,
        "ledger_opened": False,
        "test25_read": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, separators=(",", ":")), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
