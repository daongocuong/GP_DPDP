"""Validate keys, counts, checkpoint equality and release hygiene."""
import csv
import gzip
import hashlib
import json
import re
from collections import Counter
from extract import OUT


def rows(name):
    with (OUT/name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def audit_ast(tree):
    if "args" not in tree:
        return 1,0
    sizes = [audit_ast(t) for t in tree["args"]]
    return 1+sum(n for n,d in sizes), 1+max(d for n,d in sizes)


pop = rows("population_g0.csv")
trees = json.loads((OUT/"trees_g0.json").read_text())
assert len(trees)==len(pop)==100
assert len(set(r["eval_key"] for r in pop))==100
assert Counter(r["group"] for r in pop)=={"A":60,"B":23,"C":17}
calls = rows("rollout_attempts.csv")
assert len(calls)==220
for i,(r,pair) in enumerate(zip(pop,trees)):
    assert i==pair["position"]==int(r["position"])
    assert r["eval_key"]==pair["eval_key"]
    assert digest([digest(pair["S"]),digest(pair["R"])])==pair["pair_hash"]==r["pair_hash"]
    for role in "SR":
        assert audit_ast(pair[role])==(int(r[role+"_nodes"]),int(r[role+"_depth"]))
    history = [a for a in calls if a["eval_key"]==r["eval_key"]]
    assert len(history)==int(r["attempts"])
    if r["group"]=="C":
        assert r["runtime"]==r["J"]=="NA" and history[-1]["error_type"]=="TimeoutError"
    else:
        assert history[-1]["status"]==r["audit_status"]=="PASS"
        assert abs(float(r["J"])-float(r["distance"])/100-float(r["tardiness_seconds"])*10000/3600)<.001
assert len(rows("tree_similarity.csv"))==4950
assert (OUT/"integrity_before.json").read_bytes()==(OUT/"integrity_after.json").read_bytes()
records = rows("profiling/rollouts.csv")
assert len(records)==27 and Counter(r["group"] for r in records)=={"A":5,"B":5,"C":17}
assert sorted(int(r["position"]) for r in records if r["group"]=="C")==[int(r["position"]) for r in pop if r["group"]=="C"]
for path in OUT.rglob("*"):
    if not path.is_file():
        continue
    assert path.suffix in (".csv",".md",".json",".gz",".txt",".py",".diff",".ps1"),path
    data = gzip.decompress(path.read_bytes()) if path.suffix==".gz" else path.read_bytes()
    if path.suffix==".gz":
        for line in data.splitlines():
            row = json.loads(line)
            if "stops" in row:
                assert len(row["stops"])==len(row["orders"])==100
    assert not re.search(rb"(?i)[a-z]:[\\/]users[\\/]|gh[pousr]_[a-zA-Z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----",data),path
print("Verified 100 AST pair hashes, 83 scores, 220 attempts, 27 replay records and integrity.")
