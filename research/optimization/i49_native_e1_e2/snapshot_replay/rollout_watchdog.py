"""Censor overlong isolated rollouts at a fixed wall cap without retrying them."""
from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import psutil


def output_argument(command: list[str]) -> str | None:
    try:
        return command[command.index("--output") + 1]
    except (ValueError, IndexError):
        return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--population-csv", type=Path, required=True)
    parser.add_argument("--max-seconds", type=float, default=300.0)
    args = parser.parse_args()
    with args.population_csv.open(encoding="utf-8-sig", newline="") as stream:
        positions = [int(row["position"]) for row in csv.DictReader(stream) if row["group"] == "C"]
    while True:
        missing = [pos for pos in positions
                   if not (args.output_dir / f"position_{pos:03d}.json").is_file()]
        if not missing:
            return 0
        by_output: dict[str, list[psutil.Process]] = {}
        for process in psutil.process_iter(("pid", "name", "cmdline", "create_time")):
            try:
                command = process.info.get("cmdline") or []
                if not any("rollout_parity.py" in item for item in command):
                    continue
                output = output_argument(command)
                if output is None:
                    continue
                normalized = str(Path(output).resolve()).casefold()
                if str(args.output_dir.resolve()).casefold() not in normalized:
                    continue
                by_output.setdefault(normalized, []).append(process)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        now = time.time()
        for position in missing:
            output = args.output_dir / f"position_{position:03d}.json"
            normalized = str(output.resolve()).casefold()
            processes = by_output.get(normalized, [])
            if not processes or output.exists():
                continue
            earliest = min(process.create_time() for process in processes)
            elapsed = now - earliest
            if elapsed < args.max_seconds:
                continue
            row = {
                "status": "TIMEOUT", "variant": "E2A-category-C",
                "position": position, "elapsed_seconds": elapsed,
                "right_censored": True, "censor_limit_s": args.max_seconds,
                "completed_runtime_seconds": None,
                "error_type": "DiagnosticWallCap",
                "error": f"isolated replay reached the {args.max_seconds:g}s diagnostic wall cap; right-censored, not a completed runtime",
                "retry": False,
            }
            if output.exists():
                continue
            output.write_text(json.dumps(row, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            for process in processes:
                try:
                    process.terminate()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            for process in processes:
                try:
                    process.wait(timeout=3)
                except (psutil.NoSuchProcess, psutil.TimeoutExpired):
                    try:
                        process.kill()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
            print(json.dumps({"position": position, "status": "TIMEOUT",
                              "elapsed_seconds": elapsed}, separators=(",", ":")), flush=True)
        time.sleep(0.5)


if __name__ == "__main__":
    raise SystemExit(main())
