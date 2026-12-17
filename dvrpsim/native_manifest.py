"""Build and verify the CPython 3.13 native backend without fallback."""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import platform
import shutil
import subprocess
import sys
import sysconfig
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "native_build_manifest.json"
SOURCE_FILES = (
    "native/f4batch.cpp",
    "native/segments.inc",
    "native/fast_forecast.pyx",
    "setup_native.py",
)
EXPECTED_PYTHON = "3.13.17"
EXPECTED_ARCH = "AMD64"
FLAGS = {
    "c": ["/O2", "/fp:strict"],
    "cxx": ["/O2", "/std:c++17", "/fp:strict"],
    "fast_math": False,
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def require_runtime() -> str:
    version = platform.python_version()
    suffix = sysconfig.get_config_var("EXT_SUFFIX") or ""
    if sys.platform != "win32" or platform.machine().upper() not in {"AMD64", "X86_64"}:
        raise RuntimeError("Native backend requires Windows x64.")
    if version != EXPECTED_PYTHON:
        raise RuntimeError(f"Expected CPython {EXPECTED_PYTHON}; found {version}.")
    if suffix != ".cp313-win_amd64.pyd":
        raise RuntimeError(f"Unexpected Python ABI suffix: {suffix!r}.")
    return suffix


def expected_binary_paths() -> dict[str, Path]:
    suffix = require_runtime()
    return {
        f"f4batch{suffix}": ROOT / f"f4batch{suffix}",
        f"fast_forecast{suffix}": ROOT / f"fast_forecast{suffix}",
    }


def verify() -> dict:
    suffix = require_runtime()
    if not MANIFEST.is_file():
        raise RuntimeError(f"Native build manifest is missing: {MANIFEST}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    expected_sources = {name: sha256(ROOT / name) for name in SOURCE_FILES}
    if manifest.get("python_abi") != suffix or manifest.get("python_version") != EXPECTED_PYTHON:
        raise RuntimeError("Native build manifest targets a different Python ABI.")
    if manifest.get("source_hashes") != expected_sources:
        raise RuntimeError("Native build source hashes do not match the manifest.")
    binaries = expected_binary_paths()
    expected_hashes = {name: sha256(path) for name, path in binaries.items() if path.is_file()}
    if len(expected_hashes) != len(binaries):
        missing = sorted(set(binaries) - set(expected_hashes))
        raise RuntimeError(f"Native extension binaries are missing: {missing}")
    if manifest.get("binary_hashes") != expected_hashes:
        raise RuntimeError("Native extension hashes do not match the build manifest.")
    sys.path.insert(0, str(ROOT))
    for name in ("f4batch", "fast_forecast"):
        module = importlib.import_module(name)
        module_path = Path(module.__file__).resolve()
        if module_path.parent != ROOT.resolve():
            raise RuntimeError(f"{name} imported from an unexpected directory: {module_path}")
        if module_path.name not in binaries:
            raise RuntimeError(f"{name} has an unexpected ABI binary: {module_path.name}")
    return manifest


def write_manifest() -> dict:
    suffix = require_runtime()
    binaries = expected_binary_paths()
    missing = [name for name, path in binaries.items() if not path.is_file()]
    if missing:
        raise RuntimeError(f"Build extensions before writing the manifest: {missing}")
    cl_path = shutil.which("cl.exe") or shutil.which("cl")
    if not cl_path:
        raise RuntimeError("MSVC cl.exe is not on PATH; run build_native.ps1.")
    compiler = subprocess.run([cl_path, "/Bv"], capture_output=True, text=True, check=False)
    text = (compiler.stdout + compiler.stderr).replace("\r", "")
    if "19.44.35230" not in text or "14.44.35207" not in Path(cl_path).as_posix():
        raise RuntimeError("Expected MSVC 19.44.35230 / toolset 14.44.35207.")
    manifest = {
        "status": "NATIVE_WINDOWS_X64_BUILT",
        "built_at_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": EXPECTED_PYTHON,
        "python_abi": suffix,
        "python_executable": str(Path(sys.executable).resolve()),
        "architecture": EXPECTED_ARCH,
        "compiler": {
            "name": "MSVC",
            "version": "19.44.35230",
            "toolset": "14.44.35207",
            "path": str(Path(cl_path).resolve()),
            "windows_sdk": "10.0.22621.0",
        },
        "flags": FLAGS,
        "source_hashes": {name: sha256(ROOT / name) for name in SOURCE_FILES},
        "binary_hashes": {name: sha256(path) for name, path in binaries.items()},
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("write", "verify"))
    args = parser.parse_args()
    result = write_manifest() if args.action == "write" else verify()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
