"""Build the immutable binary64-array R batch evaluator into a staging folder."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    source = Path(__file__).resolve().parents[3] / "dvrpsim" / "native" / "f4rbatch.cpp"
    shutil.copy2(source, output / "f4rbatch.cpp")
    setup = """from setuptools import Extension, setup
import pybind11
setup(name='f4rbatch', ext_modules=[Extension(
    'f4rbatch', ['f4rbatch.cpp'], language='c++',
    include_dirs=[pybind11.get_include()],
    extra_compile_args=['/O2', '/std:c++17', '/fp:strict'],
)])
"""
    (output / "setup.py").write_text(setup, encoding="utf-8")
    program_files = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    vswhere = Path(program_files) / "Microsoft Visual Studio" / "Installer" / "vswhere.exe"
    if not vswhere.is_file():
        raise RuntimeError(f"vswhere.exe not found: {vswhere}")
    install = subprocess.check_output(
        [str(vswhere), "-latest", "-products", "*", "-property", "installationPath"],
        text=True,
    ).strip()
    if not install:
        raise RuntimeError("Visual Studio installation not found")
    install_path = Path(install)
    devcmd = install_path / "Common7" / "Tools" / "VsDevCmd.bat"
    compiler = install_path / "VC" / "Tools" / "MSVC" / "14.44.35207" / "bin" / "Hostx64" / "x64" / "cl.exe"
    if not devcmd.is_file() or not compiler.is_file():
        raise RuntimeError("Expected MSVC toolset 14.44.35207 was not found")
    build_cmd = output / "build_fast2c_native.cmd"
    lines = [
        "@echo off",
        f'call "{devcmd}" -arch=x64 -host_arch=x64 -vcvars_ver=14.44.35207 -winsdk=10.0.22621.0',
        "if errorlevel 1 exit /b %errorlevel%",
        "set DISTUTILS_USE_SDK=1",
        "set MSSdk=1",
        f'cd /d "{output}"',
        f'"{sys.executable}" setup.py build_ext --inplace --force',
        "exit /b %errorlevel%",
    ]
    build_cmd.write_text("\r\n".join(lines) + "\r\n", encoding="ascii")
    result = subprocess.run(
        [os.environ.get("ComSpec", "cmd.exe"), "/d", "/c", str(build_cmd)],
        cwd=output, capture_output=True, text=True,
    )
    (output / "build.log").write_text(result.stdout + result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"FAST2-C native build failed; inspect {output / 'build.log'}")


if __name__ == "__main__":
    main()
