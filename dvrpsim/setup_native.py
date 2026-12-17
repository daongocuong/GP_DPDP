import sys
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
        depends=[str(NATIVE / "segments.inc")],
        include_dirs=[pybind11.get_include(), str(NATIVE)],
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
