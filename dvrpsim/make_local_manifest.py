"""Seal and verify the native NEW10 benchmark inputs."""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.metadata
import importlib.machinery
import json
import os
import platform
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "local_build_manifest.json"
ADAPTERS = ("base_adapter.py", "next_adapter.py", "streaming_audit.py", "fast_forecast.pyx")
FILES = ADAPTERS + (
    "adapter_hashes.json", "source_overlay/dpdp_gp.py", "input_manifest.json",
    "input_git_metadata.json", "round_a_runner.py", "resume_guard1800.py",
    "e04_support.py", "gp2t_core.py", "setup.py", "make_local_manifest.py",
)


def sha(path):
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def expected_binary():
    if sys.platform != "win32" or struct.calcsize("P") != 8:
        raise RuntimeError("Use native 64-bit Windows Python")
    return "fast_forecast" + importlib.machinery.EXTENSION_SUFFIXES[0]


def runtime():
    return {
        "python": sys.version,
        "platform": sys.platform,
        "python_sha256": sha(sys._base_executable),
        "cython": importlib.metadata.version("Cython"),
        "simpy": importlib.metadata.version("simpy"),
    }


def verify():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    binary = expected_binary()
    if manifest["binary"] != binary or manifest["runtime"] != runtime():
        raise RuntimeError("Windows build manifest does not match this Python runtime")
    if set(manifest["files"]) != {*FILES, binary}:
        raise RuntimeError("Windows build manifest does not cover all required files")
    for name, digest in manifest["files"].items():
        if sha(ROOT / name) != digest:
            raise RuntimeError(f"Windows build SHA-256 mismatch: {name}")
    return manifest


def import_binary(binary):
    spec = importlib.machinery.PathFinder.find_spec("fast_forecast", [str(ROOT)])
    path = ROOT / binary
    if spec is None or Path(spec.origin).resolve() != path.resolve():
        raise RuntimeError(f"Cannot resolve the expected Windows extension: {path}")
    module = importlib.import_module("fast_forecast")
    if Path(module.__file__).resolve() != path.resolve():
        raise RuntimeError("Imported fast_forecast from an unexpected path")
    for function in ("compact", "forecast", "account", "old_stats"):
        if not callable(getattr(module, function, None)):
            raise RuntimeError(f"Missing fast_forecast function: {function}")
    return module


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--compiler-version", required=True)
    parser.add_argument("--build-command", required=True)
    args = parser.parse_args()
    binary = expected_binary()
    files = {name: sha(ROOT / name) for name in (*FILES, binary)}
    original = json.loads((ROOT / "adapter_hashes.json").read_text(encoding="utf-8"))
    for name in ADAPTERS:
        if files[name] != original[name]:
            raise RuntimeError(f"NEW10 adapter/source does not match the reference: {name}")
    import_binary(binary)
    manifest = {
        "binary": binary,
        "runtime": runtime(),
        "compiler": {
            "path": str(args.compiler.resolve()),
            "version": args.compiler_version,
            "sha256": sha(args.compiler),
            "floating_point": "/fp:strict",
        },
        "build": {
            "built_at_utc": datetime.now(timezone.utc).isoformat(),
            "command": args.build_command,
            "python_abi": sys.implementation.cache_tag,
            "python_extension_suffix": importlib.machinery.EXTENSION_SUFFIXES[0],
            "target_architecture": platform.machine(),
            "msvc_toolset_version": os.environ.get("VCToolsVersion"),
            "msvc_install_dir": os.environ.get("VCToolsInstallDir"),
            "windows_sdk_version": os.environ.get("WindowsSDKVersion"),
            "windows_sdk_dir": os.environ.get("WindowsSdkDir"),
        },
        "files": files,
    }
    temporary = MANIFEST.with_suffix(".tmp")
    temporary.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    temporary.replace(MANIFEST)
    print(f"Verified import of {binary}, SHA-256 {files[binary]}")


if __name__ == "__main__":
    main()
