"""Compare canonical main to the executed source without copying machine paths."""
import difflib
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from importlib.metadata import version

from extract import COPY, ROOT, OUT, dump, write

MAIN = "a9c9fddfe14f0b4a87b948fd4ee645c3e289c9a6"
BASE = OUT.parents[2]
SOURCE = ROOT/"GP-DPDP/GP-DPDP_F4_FixedM20/dvrpsim"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def clean(raw):
    text = raw.decode("utf-8-sig").replace("\r\n","\n")
    text = re.sub(r"(?i)[a-z]:[\\/][^\n\"']*", "<local-path>", text)
    return text.splitlines(keepends=True)


manifest = read(COPY/"input_manifest.json")
native = read(COPY/"native_build_manifest.json")
config = read(COPY/"run_config.json")
rows = []
diff = []
files = {p.relative_to(COPY).as_posix():p for p in COPY.rglob("*.py") if p.parent in (COPY,COPY/"source_overlay")}
for name, digest in manifest["source_hashes"].items():
    assert sha((SOURCE/name).read_bytes()) == digest
    files[name] = SOURCE/name
for name, digest in native["source_hashes"].items():
    files[name] = SOURCE/name
for name, digest in native["binary_hashes"].items():
    assert sha((COPY/name).read_bytes()) == digest
for name, path in sorted(files.items()):
    ref = "dvrpsim/"+name
    original = subprocess.run(["git","-C",str(BASE),"show",MAIN+":"+ref],capture_output=True)
    data = path.read_bytes()
    before, after = clean(original.stdout), clean(data)
    comparison = "absent" if original.returncode else "identical" if original.stdout==data else (
        "text_equal_after_normalization" if before==after else "different")
    rows.append(dict(path=name, main_path=ref, comparison=comparison, actual_sha256=sha(data),
                     main_sha256=sha(original.stdout) if not original.returncode else "NA",
                     build_manifest_sha256=native["source_hashes"].get(name,"NA")))
    if before != after:
        diff.extend(difflib.unified_diff(before,after,fromfile="main/"+ref,tofile="executed/"+name,n=0))
write("source_diff/files.csv",rows)
(OUT/"source_diff/main_to_fixedm20.diff").write_text("".join(diff), encoding="utf8")
dump("environment.json",dict(main=MAIN, source_commit=manifest["source_commit"],
    config={k:v for k,v in config.items() if not k.startswith("test")},
    system=platform.system(), release=platform.release(), build=platform.version(),
    machine=platform.machine(), python=sys.version.split()[0], logical_cpus=os.cpu_count(),
    recorded_windows_host=dict(cpu="Intel Core i5-12500H",physical_cores=12,ram_bytes=16782307328),
    packages={p:version(p) for p in ("simpy","orjson")}, training_limits_s=[600,3600],
    diagnostic_limit_s=300, max_workers=12, retries=0,
    native={k:native[k] for k in ("binary_hashes","source_hashes","flags","python_abi","built_at_utc")},
    compiler={k:v for k,v in native["compiler"].items() if k!="path"}))
