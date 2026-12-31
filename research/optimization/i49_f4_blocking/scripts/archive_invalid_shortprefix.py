"""Preserve and invalidate the first 225-order pilot before the correct rerun."""
from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
RUN = ROOT / "research/optimization/i49_f4_blocking/benchmark/F4_BLOCKING"
ARCHIVE = RUN / "invalid_attempts/initial_wrong_train_order_count_225"


def atomic_json(path: Path, value: dict) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")
    temporary.replace(path)


def main() -> int:
    with (ROOT / "research/optimization/i49_f4_blocking/priority_cases.csv").open(
            encoding="utf-8-sig", newline="") as stream:
        positions = [int(row["position"]) for row in csv.DictReader(stream)]
    archive_results = ARCHIVE / "results"
    archive_logs = ARCHIVE / "logs"
    archive_results.mkdir(parents=True, exist_ok=False)
    archive_logs.mkdir(parents=True, exist_ok=True)
    progress = RUN / "progress.json"
    if progress.is_file():
        shutil.copy2(progress, ARCHIVE / "initial_progress.json")
    for position in positions:
        key = f"P{position:02d}"
        result_path = RUN / "results" / f"{key}.json"
        value = json.loads(result_path.read_text(encoding="utf-8"))
        if (value.get("status") != "PASS" or int(value.get("orders", -1)) != 225
                or int(value.get("items", -1)) != 447):
            raise ValueError(f"unexpected initial pilot data in {result_path}")
        shutil.copy2(result_path, archive_results / result_path.name)
        log_path = RUN / "logs" / f"{key}.log"
        if log_path.is_file():
            shutil.copy2(log_path, archive_logs / log_path.name)
        atomic_json(result_path, {
            "status": "INVALID_CONFIGURATION", "position": position,
            "invalid_reason": "initial worker inherited I17 defaults and evaluated 225 orders/447 items instead of I49 Train75 2,250 orders/4,796 items",
            "fitness_assigned": False,
            "archived_result": f"invalid_attempts/initial_wrong_train_order_count_225/results/{key}.json",
        })
    (ARCHIVE / "README.md").write_text(
        "# Invalid short-prefix pilot\n\n"
        "The first scheduler attempt failed the I49 workload configuration check after results showed 225 orders and 447 items, the I17 defaults. These JSON files are preserved as invalid diagnostics only. They are not fitness values, are not included in the F4_BLOCKING summary, and must not be used as I49 full-rollout evidence. The worker was corrected to pin I49/Train75/100 vehicles and assert 2,250 orders, 4,796 items, and the expected Train75 hash before/after rollout.\n",
        encoding="utf-8")
    print(json.dumps({"archived_invalid_attempts": len(positions),
                      "invalid_status_written": len(positions),
                      "archive": str(ARCHIVE)}, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
