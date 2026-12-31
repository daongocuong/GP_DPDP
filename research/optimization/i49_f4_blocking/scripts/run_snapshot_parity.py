"""Run all saved critical I49 Graph.batch fixtures and stop on first mismatch."""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--native-dir", type=Path, required=True)
    parser.add_argument("--fixture-root", type=Path,
                        default=ROOT / "research/optimization/i49_native_e1_e2/snapshot_replay/snapshots")
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "research/optimization/i49_f4_blocking/parity_tests")
    parser.add_argument("--per-fixture-timeout", type=float, default=1800.0)
    args = parser.parse_args()
    worker = Path(__file__).with_name("snapshot_parity_worker.py")
    fixtures = sorted(args.fixture_root.rglob("position_*_group_*.json.gz"),
                      key=lambda path: (int(path.parent.name[1:]), path.name))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    result_dir = args.output_dir / "results"
    result_dir.mkdir(exist_ok=True)
    rows: list[dict] = []
    overall_start = time.perf_counter()
    for index, fixture in enumerate(fixtures, start=1):
        stem = fixture.stem.removesuffix(".json")
        output = result_dir / f"{stem}.json"
        command = [sys.executable, "-B", str(worker), "--fixture", str(fixture),
                   "--native-dir", str(args.native_dir.resolve()), "--output", str(output)]
        started = time.perf_counter()
        try:
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                       timeout=args.per_fixture_timeout, check=False)
            row = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
            status = row.get("status", "ERROR") if completed.returncode == 0 else row.get("status", "ERROR")
            row.update({"driver_return_code": completed.returncode,
                        "driver_seconds": time.perf_counter() - started,
                        "stderr": completed.stderr[-4000:] if completed.returncode else ""})
            output.write_text(json.dumps(row, indent=2, ensure_ascii=False,
                                         allow_nan=False) + "\n", encoding="utf-8")
        except subprocess.TimeoutExpired as exc:
            status = "INCOMPLETE"
            row = {"status": status, "fixture": str(fixture),
                   "error": f"snapshot parity subprocess exceeded {args.per_fixture_timeout}s",
                   "stdout_tail": (exc.stdout or b"").decode(errors="replace")[-2000:]
                   if isinstance(exc.stdout, bytes) else str(exc.stdout or "")[-2000:]}
            output.write_text(json.dumps(row, indent=2) + "\n", encoding="utf-8")
        if not row.get("position"):
            import gzip
            with gzip.open(fixture, "rt", encoding="utf-8") as stream:
                header = json.load(stream)
            row.setdefault("position", header["position"])
            row.setdefault("group_number", header["group_number"])
        rows.append({"fixture": fixture.relative_to(ROOT).as_posix(),
                     "position": row.get("position"), "group_number": row.get("group_number"),
                     "status": row.get("status", "ERROR"),
                     "result_equal": row.get("result_equal"),
                     "candidate_records_equal": row.get("candidate_records_equal"),
                     "candidate_semantics_equal": row.get("candidate_semantics_equal"),
                     "acceleration_flag_differences": row.get("acceleration_flag_differences"),
                     "baseline_candidate_count": row.get("baseline_candidate_count"),
                     "blocking_candidate_count": row.get("blocking_candidate_count"),
                     "replay_seconds": row.get("replay_seconds"),
                     "driver_return_code": row.get("driver_return_code")})
        print(json.dumps({"fixture_index": index, "fixture_count": len(fixtures),
                          "position": row.get("position"), "group": row.get("group_number"),
                          "status": row.get("status")}, separators=(",", ":")), flush=True)
        if row.get("status") != "PASS":
            break

    csv_path = args.output_dir / "snapshot_parity.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else ["fixture", "status"])
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "schema": "gpdp-i49-f4-blocking-snapshot-parity-v1",
        "native_dir": str(args.native_dir.resolve()),
        "fixtures_available": len(fixtures),
        "fixtures_completed": len(rows),
        "pass": sum(row["status"] == "PASS" for row in rows),
        "mismatch": sum(row["status"] == "MISMATCH" for row in rows),
        "incomplete": sum(row["status"] == "INCOMPLETE" for row in rows),
        "parity_pass": bool(fixtures) and len(rows) == len(fixtures)
                      and all(row["status"] == "PASS" for row in rows),
        "elapsed_seconds": time.perf_counter() - overall_start,
        "csv": str(csv_path),
    }
    (args.output_dir / "snapshot_parity_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, separators=(",", ":")), flush=True)
    return 0 if summary["parity_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
