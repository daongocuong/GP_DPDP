"""Stage minimal, ledger-free runtime copies for variant replays."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pinned-runtime", type=Path, required=True)
    parser.add_argument("--build-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--variant", required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    for path in args.pinned_runtime.iterdir():
        if path.is_file() and path.suffix in {".py", ".json", ".pyd"}:
            if path.name.startswith("checkpoint"):
                continue
            shutil.copy2(path, args.output_dir / path.name)
        elif path.is_dir() and path.name == "source_overlay":
            shutil.copytree(path, args.output_dir / path.name)
    for name in ("f4batch.cp313-win_amd64.pyd", "fast_forecast.cp313-win_amd64.pyd"):
        shutil.copy2(args.build_dir / name, args.output_dir / name)
    manifest_path = args.output_dir / "native_build_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["binary_hashes"] = {
        name: sha256(args.output_dir / name)
        for name in ("f4batch.cp313-win_amd64.pyd", "fast_forecast.cp313-win_amd64.pyd")
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    evidence = {
        "variant": args.variant,
        "source_manifest": str(args.build_dir / "native_build_manifest.json"),
        "native_manifest_sha256": sha256(manifest_path),
        "binaries": manifest["binary_hashes"],
        "ledger_staged": False,
        "checkpoint_staged": False,
    }
    (args.output_dir / "variant_manifest.json").write_text(
        json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
