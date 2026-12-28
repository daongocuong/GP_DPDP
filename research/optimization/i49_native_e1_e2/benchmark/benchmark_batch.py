"""Replay one saved Graph.batch input against one isolated native build."""
from __future__ import annotations

import argparse
import ctypes
import gzip
import json
import statistics
import sys
import time
from pathlib import Path


def peak_working_set_mb() -> float | None:
    if sys.platform != "win32":
        return None
    class ProcessMemoryCountersEx(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
            ("PrivateUsage", ctypes.c_size_t),
        ]
    counters = ProcessMemoryCountersEx()
    counters.cb = ctypes.sizeof(counters)
    ok = ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.c_void_p(-1), ctypes.byref(counters), counters.cb)
    return round(counters.PeakWorkingSetSize / 1048576, 3) if ok else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--native-dir", type=Path, required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--warmup", action="store_true")
    parser.add_argument("--force-full", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.repeats < 1:
        raise ValueError("repeats must be positive")
    process_cpu_start = time.process_time()
    with gzip.open(args.fixture, "rt", encoding="utf-8") as stream:
        fixture = json.load(stream)
    config_path = args.fixture.parent / fixture["graph_config_file"]
    with gzip.open(config_path, "rt", encoding="utf-8") as stream:
        config = json.load(stream)
    sys.path.insert(0, str(args.native_dir.resolve()))
    import f4batch

    graph = f4batch.Graph(config["caps"], config["travel"], config["dist"])
    graph.force_full = args.force_full
    if hasattr(graph, "capture_candidates"):
        graph.capture_candidates = True
    batch_args = fixture["graph_batch_args"]

    def call():
        start = time.perf_counter()
        result = graph.batch(*batch_args)
        return time.perf_counter() - start, result

    warmup_seconds = None
    if args.warmup:
        warmup_seconds, _ = call()
    samples = []
    last_result = None
    last_candidates = None
    last_profile = None
    accelerated_before = int(graph.accelerated)
    for _ in range(args.repeats):
        seconds, last_result = call()
        samples.append(seconds)
        if hasattr(graph, "candidate_records"):
            last_candidates = graph.candidate_records
        if hasattr(graph, "last_profile"):
            last_profile = graph.last_profile
    accelerated_delta = int(graph.accelerated) - accelerated_before
    winners, feasible, lifo, capacity, lows, highs, zeros, divs, sats = last_result
    payload = {
        "variant": args.variant,
        "fixture": str(args.fixture),
        "position": fixture["position"],
        "group_number": fixture["group_number"],
        "warmup_seconds": warmup_seconds,
        "samples_seconds": samples,
        "median_seconds": statistics.median(samples),
        "min_seconds": min(samples),
        "max_seconds": max(samples),
        "feasible_candidates": int(feasible),
        "lifo_rejected": int(lifo),
        "capacity_rejected": int(capacity),
        "examined_candidates": int(feasible + lifo + capacity),
        "accelerated_candidates_per_call": accelerated_delta // args.repeats,
        "winners": winners,
        "global_min": lows,
        "global_max": highs,
        "zeros": zeros,
        "protected_divisions": int(divs),
        "saturations": int(sats),
        "candidate_records": last_candidates,
        "native_profile": last_profile,
        "force_full": args.force_full,
        "process_cpu_seconds": time.process_time() - process_cpu_start,
        "peak_working_set_mb": peak_working_set_mb(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False) + "\n",
                           encoding="utf-8")
    print(json.dumps({key: payload[key] for key in (
        "variant", "position", "group_number", "warmup_seconds", "samples_seconds",
        "feasible_candidates", "examined_candidates", "accelerated_candidates_per_call")},
        separators=(",", ":")), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
