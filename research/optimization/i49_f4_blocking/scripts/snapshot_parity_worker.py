"""Replay one saved E2-A Graph.batch fixture with the F4_BLOCKING MSVC build."""
from __future__ import annotations

import argparse
import gzip
import json
import sys
import time
from pathlib import Path


def json_value(value):
    if isinstance(value, tuple):
        return [json_value(item) for item in value]
    if isinstance(value, list):
        return [json_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): json_value(item) for key, item in value.items()}
    return value


def first_difference(left, right, path="$", limit=20):
    if type(left) is not type(right):
        return {"path": path, "expected_type": type(left).__name__,
                "actual_type": type(right).__name__}
    if isinstance(left, dict):
        if left.keys() != right.keys():
            return {"path": path, "expected_keys": sorted(left), "actual_keys": sorted(right)}
        for key in left:
            value = first_difference(left[key], right[key], f"{path}.{key}", limit)
            if value:
                return value
    elif isinstance(left, list):
        if len(left) != len(right):
            return {"path": path, "expected_length": len(left), "actual_length": len(right)}
        for index, (a, b) in enumerate(zip(left, right)):
            value = first_difference(a, b, f"{path}[{index}]", limit)
            if value:
                return value
    elif left != right:
        return {"path": path, "expected": left, "actual": right}
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--native-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    fixture_path = args.fixture.resolve()
    with gzip.open(fixture_path, "rt", encoding="utf-8") as stream:
        fixture = json.load(stream)
    config_path = fixture_path.parent / fixture["graph_config_file"]
    with gzip.open(config_path, "rt", encoding="utf-8") as stream:
        config = json.load(stream)
    sys.path.insert(0, str(args.native_dir.resolve()))
    import f4batch

    graph = f4batch.Graph(config["caps"], config["travel"], config["dist"])
    if not hasattr(graph, "capture_candidates") or not hasattr(graph, "candidate_records"):
        raise RuntimeError("parity build lacks candidate capture; F4_CAPTURE must be enabled")
    graph.capture_candidates = True
    started = time.perf_counter()
    actual_result = json_value(graph.batch(*fixture["graph_batch_args"]))
    elapsed = time.perf_counter() - started
    actual_candidates = json_value(graph.candidate_records)
    expected_result = json_value(fixture["baseline_result"])
    expected_candidates = json_value(fixture["baseline_candidate_records"])
    result_diff = first_difference(expected_result, actual_result)
    candidate_diff = first_difference(expected_candidates, actual_candidates)
    expected_semantics = [row[:3] + row[4:] for row in expected_candidates]
    actual_semantics = [row[:3] + row[4:] for row in actual_candidates]
    semantic_diff = first_difference(expected_semantics, actual_semantics)
    acceleration_flag_differences = (
        sum(bool(left[3]) != bool(right[3])
            for left, right in zip(expected_candidates, actual_candidates))
        if len(expected_candidates) == len(actual_candidates) else None
    )
    payload = {
        "status": "PASS" if result_diff is None and semantic_diff is None else "MISMATCH",
        "variant": "F4_BLOCKING_capture",
        "position": fixture["position"],
        "group_number": fixture["group_number"],
        "eval_key": fixture["eval_key"],
        "fixture": str(fixture_path),
        "baseline_reference": "saved E2-A release/capture Graph.batch result",
        "result_equal": result_diff is None,
        "candidate_records_equal": candidate_diff is None,
        "candidate_semantics_equal": semantic_diff is None,
        "acceleration_flag_differences": acceleration_flag_differences,
        "baseline_candidate_count": len(expected_candidates),
        "blocking_candidate_count": len(actual_candidates),
        "baseline_feasible": int(fixture["baseline_result"][1]),
        "blocking_feasible": int(actual_result[1]),
        "baseline_lifo_rejected": int(fixture["baseline_result"][2]),
        "blocking_lifo_rejected": int(actual_result[2]),
        "baseline_capacity_rejected": int(fixture["baseline_result"][3]),
        "blocking_capacity_rejected": int(actual_result[3]),
        "blocking_accelerated_candidates": sum(bool(row[3]) for row in actual_candidates),
        "replay_seconds": elapsed,
        "result_first_difference": result_diff,
        "candidate_first_difference": candidate_diff,
        "candidate_semantic_first_difference": semantic_diff,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False,
                                      allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({key: payload[key] for key in (
        "status", "position", "group_number", "result_equal",
        "candidate_semantics_equal", "acceleration_flag_differences", "baseline_candidate_count",
        "blocking_candidate_count", "replay_seconds")}, separators=(",", ":")), flush=True)
    return 0 if payload["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
