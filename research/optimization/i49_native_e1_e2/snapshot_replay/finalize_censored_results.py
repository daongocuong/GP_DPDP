"""Normalize watchdog-censored category-C rollout records and summary CSV."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--censor-limit", type=float, default=300.0)
    args = parser.parse_args()
    paths = sorted(args.output_dir.glob("position_*.json"))
    rows = []
    for path in paths:
        row = json.loads(path.read_text(encoding="utf-8"))
        if row.get("status") == "TIMEOUT":
            elapsed = row.get("elapsed_seconds")
            if elapsed is None or abs(float(elapsed) - args.censor_limit) > 2.0:
                raise ValueError(f"timeout is not at requested censor limit: {path}")
            row["censor_limit_s"] = args.censor_limit
            row["completed_runtime_seconds"] = None
            row["right_censored"] = True
            path.write_text(json.dumps(row, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        else:
            row["right_censored"] = False
            row["completed_runtime_seconds"] = row.get("elapsed_seconds")
        rows.append(row)

    if not rows:
        raise ValueError(f"no position_*.json files in {args.output_dir}")
    fields = sorted({key for row in rows for key in row})
    with (args.output_dir / "rollouts.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    summary_path = args.output_dir / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["completed_rollouts"] = sum(not row["right_censored"] for row in rows)
    summary["right_censored"] = sum(row["right_censored"] for row in rows)
    summary["censor_limit_s"] = args.censor_limit
    summary["completed_runtime_seconds_recorded_for_censored"] = False
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
