"""Run the same saved Graph.batch snapshot in N independent worker processes."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--native-dir", type=Path, required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args()
    if args.workers < 1:
        raise ValueError("workers must be positive")
    batch_script = Path(__file__).resolve().parent / "benchmark_batch.py"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    processes = []
    start = time.perf_counter()
    for index in range(args.workers):
        output = args.output_dir / f"worker_{index:02d}.json"
        command = [sys.executable, "-B", str(batch_script),
                   "--fixture", str(args.fixture), "--native-dir", str(args.native_dir),
                   "--variant", args.variant, "--repeats", "1", "--warmup",
                   "--output", str(output)]
        processes.append((index, output, subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)))

    rows = []
    for index, output, proc in processes:
        stdout, stderr = proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(f"worker {index} failed ({proc.returncode}): {stderr}\n{stdout}")
        row = json.loads(output.read_text(encoding="utf-8"))
        row["worker_index"] = index
        rows.append(row)
    wall = time.perf_counter() - start
    candidate_count = int(rows[0]["feasible_candidates"])
    if any(int(row["feasible_candidates"]) != candidate_count for row in rows):
        raise RuntimeError("worker candidate counts differ")
    summary = {
        "variant": args.variant,
        "workers": args.workers,
        "fixture": str(args.fixture),
        "wall_seconds": wall,
        "worker_batch_median_seconds": sorted(row["median_seconds"] for row in rows)[len(rows)//2],
        "worker_batch_samples_seconds": [row["median_seconds"] for row in rows],
        "total_feasible_candidate_evaluations": candidate_count * args.workers,
        "candidate_throughput_per_second": candidate_count * args.workers / wall,
        "aggregate_worker_cpu_seconds": sum(row["process_cpu_seconds"] for row in rows),
        "sum_of_per_process_peak_working_sets_mb": sum(row["peak_working_set_mb"] or 0 for row in rows),
        "max_per_process_peak_working_set_mb": max(row["peak_working_set_mb"] or 0 for row in rows),
        "note": "12 independent processes replay the same immutable snapshot; no training or ledger access",
    }
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, separators=(",", ":")), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
