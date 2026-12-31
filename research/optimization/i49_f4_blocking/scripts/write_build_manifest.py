"""Record an isolated F4_BLOCKING native build without storing binaries in Git."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
PATCH = ROOT / "research/optimization/i49_f4_blocking/source_diff/F4_blocking.patch"
SOURCE_FILES = (
    "native/f4batch.cpp", "native/segments.inc", "native/gapcheck.inc",
    "native/fast_forecast.pyx", "setup_native.py",
)
BINARY_FILES = ("f4batch.cp313-win_amd64.pyd", "fast_forecast.cp313-win_amd64.pyd")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("capture", "release"), required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--binary-dir", type=Path,
                        help="Optional directory holding the built extension binaries")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--data-root", type=Path,
                        default=Path(r"D:\LA\datasets\huawei-xingtian\benchmark"))
    args = parser.parse_args()
    runtime = args.runtime.resolve()
    binary_dir = args.binary_dir.resolve() if args.binary_dir else runtime
    data_root = args.data_root.resolve()
    macros = {"F4_EXACT_DISTINCT": 1, "F4_GAP_CHECK": 1,
              "F4_OCCUPANCY": 1, "F4_BLOCKING": 1,
              "F4_SEGMENT_REPAIR": 0, "F4_INCREMENTAL": 0,
              "F4_PROFILE": 0, "F4_CAPTURE": int(args.mode == "capture")}
    source = {relative: sha256(runtime / relative) for relative in SOURCE_FILES}
    binaries = {name: sha256(binary_dir / name) for name in BINARY_FILES}
    data_paths = {
        "factory_info.csv": data_root / "factory_info.csv",
        "route_info.csv": data_root / "route_info.csv",
        "instance_49_orders.csv": data_root / "instance_49" / "3000_1.csv",
        "instance_49_vehicle_info.csv": data_root / "instance_49" / "vehicle_info_100.csv",
    }
    data_hashes = {name: {"sha256": sha256(path), "bytes": path.stat().st_size}
                   for name, path in data_paths.items()}
    train_payload = hashlib.sha256()
    with data_paths["instance_49_orders.csv"].open("rb") as stream:
        for index, line in enumerate(stream):
            if index > 2250:
                break
            train_payload.update(line)
    manifest = {
        "schema": "gpdp-i49-f4-blocking-build-manifest-v1",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "base_commit": "ab10cebcbdbffd18003408173f8f51dc36bb5dd9",
        "branch": "benchmark/i49-f4-blocking",
        "mode": args.mode,
        "configuration": {
            "feature_set": "F4", "instance": 49, "train_fraction": 0.75,
            "train_orders": 2250, "gp_seed": 42, "simulator_seed": 0,
            "workers": 12, "rollout_timeout_seconds": 7200,
        },
        "macros": macros,
        "compiler": {
            "name": "MSVC", "version": "19.44.35230",
            "toolset": "14.44.35207",
            "path": r"C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.44.35207\bin\HostX64\x64\cl.exe",
            "windows_sdk": "10.0.22621.0",
        },
        "compile_flags": {"c": ["/O2", "/fp:strict"],
                          "cxx": ["/O2", "/std:c++17", "/fp:strict"],
                          "fast_math": False},
        "python": {"executable": sys.executable, "version": sys.version,
                   "abi": "cp313-win_amd64"},
        "source_sha256": source,
        "binary_sha256": binaries,
        "patch_sha256": sha256(PATCH),
        "data_hashes": data_hashes,
        "train75_source_prefix_sha256": train_payload.hexdigest(),
        "environment": {"os": platform.platform(), "cpu_count": os.cpu_count()},
        "ledger_access": "not opened",
        "training_checkpoint_access": "not opened",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    if args.mode == "release":
        runtime_manifest = {
            "status": "NATIVE_WINDOWS_X64_BUILT",
            "build_variant": "F4_BLOCKING_release",
            "compiler": manifest["compiler"],
            "flags": manifest["compile_flags"],
            "macros": macros,
            "source_hashes": source,
            "binary_hashes": binaries,
        }
        (runtime / "native_build_manifest.json").write_text(
            json.dumps(runtime_manifest, indent=2) + "\n", encoding="utf-8"
        )
    print(json.dumps({"mode": args.mode, "output": str(args.output),
                      "source_sha256": source, "binary_sha256": binaries,
                      "train75_source_prefix_sha256": train_payload.hexdigest()},
                     separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
