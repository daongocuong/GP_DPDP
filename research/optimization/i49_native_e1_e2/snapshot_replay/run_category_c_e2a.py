"""Ledger-free E2-A full Train75 rollouts for the original category-C trees."""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--trees-json", type=Path, required=True)
    parser.add_argument("--population-csv", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    if args.workers < 1 or args.workers > 12:
        raise ValueError("workers must be between 1 and 12")
    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        raise FileExistsError(f"preserving existing output directory: {args.output_dir}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with args.population_csv.open(encoding="utf-8-sig", newline="") as stream:
        population = list(csv.DictReader(stream))
    positions = [int(row["position"]) for row in population if row["group"] == "C"]
    child_script = Path(__file__).resolve().with_name("rollout_parity.py")
    pending = list(positions)
    running: dict[int, tuple[subprocess.Popen, object, Path]] = {}
    started = time.perf_counter()
    progress_path = args.output_dir / "progress.json"

    while pending or running:
        while pending and len(running) < args.workers:
            position = pending.pop(0)
            output = args.output_dir / f"position_{position:03d}.json"
            log_path = args.output_dir / f"position_{position:03d}.log"
            log = log_path.open("wb")
            command = [sys.executable, "-B", str(child_script),
                       "--runtime-root", str(args.runtime_root),
                       "--source-root", str(args.source_root),
                       "--data-root", str(args.data_root),
                       "--trees-json", str(args.trees_json),
                       "--position", str(position), "--variant", "E2A-category-C",
                       "--output", str(output)]
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
            running[position] = (process, log, output)
        for position, (process, log, output) in list(running.items()):
            if process.poll() is not None:
                log.close()
                running.pop(position)
                state = json.loads(output.read_text(encoding="utf-8")) if output.exists() else {
                    "status": "PROCESS_ERROR", "position": position,
                    "return_code": process.returncode,
                }
                print(json.dumps({"position": position, "status": state.get("status"),
                                  "elapsed_seconds": state.get("elapsed_seconds")},
                                 separators=(",", ":")), flush=True)
        rows = []
        for position in positions:
            path = args.output_dir / f"position_{position:03d}.json"
            if path.is_file():
                try:
                    rows.append(json.loads(path.read_text(encoding="utf-8")))
                except (OSError, json.JSONDecodeError):
                    pass
        progress = {"category": "C", "total": len(positions), "completed": len(rows),
                    "pass": sum(row.get("status") == "PASS" for row in rows),
                    "remaining": len(positions) - len(rows),
                    "wall_seconds": time.perf_counter() - started}
        progress_path.write_text(json.dumps(progress, indent=2) + "\n", encoding="utf-8")
        if running:
            time.sleep(0.5)

    rows = [json.loads((args.output_dir / f"position_{position:03d}.json").read_text(encoding="utf-8"))
            if (args.output_dir / f"position_{position:03d}.json").is_file()
            else {"status": "PROCESS_ERROR", "position": position}
            for position in positions]
    fields = sorted({key for row in rows for key in row})
    with (args.output_dir / "rollouts.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summary = {"category": "C", "requested": len(positions),
               "pass": sum(row.get("status") == "PASS" for row in rows),
               "timeout": sum(row.get("status") == "TIMEOUT" for row in rows),
               "error": sum(row.get("status") == "ERROR" for row in rows),
               "process_error": sum(row.get("status") == "PROCESS_ERROR" for row in rows),
               "workers": args.workers, "wall_seconds": time.perf_counter() - started,
               "ledger_access": False, "training": False}
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n",
                                                 encoding="utf-8")
    print(json.dumps(summary, separators=(",", ":")), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
