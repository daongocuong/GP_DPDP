import importlib.metadata as metadata
import json
import platform
import sys
import sysconfig

packages = {name: metadata.version(name) for name in ("Cython", "orjson", "psutil", "pybind11", "setuptools", "simpy")}
print(json.dumps({
    "version": platform.python_version(),
    "machine": platform.machine(),
    "implementation": sys.implementation.name,
    "abi": sysconfig.get_config_var("EXT_SUFFIX"),
    "packages": packages,
}, sort_keys=True))