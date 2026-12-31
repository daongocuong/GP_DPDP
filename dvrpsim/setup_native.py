import sys
import os
from pathlib import Path

if sys.platform != "win32":
    raise SystemExit("The supported native build target is Windows x64.")

from Cython.Build import cythonize
from setuptools import Extension, setup
import pybind11

ROOT = Path(__file__).resolve().parent
NATIVE = ROOT / "native"
C_FLAGS = ["/O2", "/fp:strict"]
CPP_FLAGS = ["/O2", "/std:c++17", "/fp:strict"]
F4_MACROS = []
if os.environ.get("F4_PROFILE") == "1":
    F4_MACROS.append(("F4_PROFILE", "1"))
if os.environ.get("F4_EXACT_DISTINCT") == "1":
    F4_MACROS.append(("F4_EXACT_DISTINCT", "1"))
if os.environ.get("F4_GAP_CHECK") == "1":
    F4_MACROS.append(("F4_GAP_CHECK", "1"))
if os.environ.get("F4_OCCUPANCY") == "1":
    F4_MACROS.append(("F4_OCCUPANCY", "1"))
if os.environ.get("F4_BLOCKING") == "1":
    F4_MACROS.append(("F4_BLOCKING", "1"))
if os.environ.get("F4_CAPTURE") == "1":
    F4_MACROS.append(("F4_CAPTURE", "1"))

extensions = [
    Extension(
        "fast_forecast",
        [str(NATIVE / "fast_forecast.pyx")],
        language="c",
        extra_compile_args=C_FLAGS,
    ),
    Extension(
        "f4batch",
        [str(NATIVE / "f4batch.cpp")],
        depends=[str(NATIVE / "segments.inc"), str(NATIVE / "gapcheck.inc")],
        include_dirs=[pybind11.get_include(), str(NATIVE)],
        define_macros=F4_MACROS,
        language="c++",
        extra_compile_args=CPP_FLAGS,
    ),
]

setup(
    name="gp-dpdp-native",
    version="1.0.0",
    packages=[],
    package_dir={"": ""},
    ext_modules=cythonize(extensions, compiler_directives={"language_level": 3}),
)
