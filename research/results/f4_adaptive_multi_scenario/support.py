"""Read-only helpers for the archived Test25 scorer."""
import hashlib
import json
from pathlib import Path

WS = Path(__file__).resolve().parents[4]
ROOT = WS / "experiments/training/f4_adaptive_multi_scenario"
SOURCE = WS / "reports/benchmarks/new10_windows_release/work/source"
DATA = WS / "datasets/huawei-xingtian/benchmark"

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def digest(data):
    return hashlib.sha256(data).hexdigest()

def sha(path):
    return digest(path.read_bytes())

def completed(path):
    record = read(path / "complete.json")
    return record["audit"] == "PASS" and record["manifest_sha256"] == sha(path / "manifest.json")

def verify_snapshot(path):
    for name, checksum in read(path / "snapshot.json").items():
        if sha(path / name) != checksum:
            raise RuntimeError(f"Snapshot mismatch: {name}")

def count_items(rows):
    return sum(int(row[k]) for row in rows for k in ("q_standard", "q_small", "q_box"))
