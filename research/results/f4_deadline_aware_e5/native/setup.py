from pathlib import Path
from setuptools import setup, Extension
import pybind11

root = Path(__file__).resolve().parent
setup(name="f4-deadline-e5-batch", version="1.0", py_modules=[],
      ext_modules=[Extension("deadline_e5_batch", ["e5batch.cpp"],
                            depends=["segments.inc"], include_dirs=[pybind11.get_include()],
                            language="c++", extra_compile_args=["/O2", "/std:c++17", "/fp:strict"])])
