"""Aggregate the audited champions and paired routing ablations."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median, stdev
from math import isclose

root = Path(__file__).resolve().parent
rows = []
usage = defaultdict(Counter)
arms = ("R13", "R7", "R8")
instances = (3, 6, 9, 10)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(name, data):
    with (root / name).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def terminals(node):
    if "feature" in node:
        yield node["feature"]
    for child in node.get("args", []):
        yield from terminals(child)


for path in sorted(root.glob("runs/*/*/test25.json")):
    folder = path.parent
    arm = folder.parent.name
    test = read(path)
    train = read(folder / "winner_asts.json")["winner"]
    protocol = read(folder / "protocol.json")
    gp = protocol["gp"]
    schema = gp["feature_sets"]["F4"]
    assert len(schema["S"]) == 13 and len(schema["R"]) == int(arm[1:])
    assert train["audit"] == test["audit"] == test["attempt_status"] == "PASS"
    assert all(train[k] == test[k] for k in ("hash_s", "hash_r", "gp_seed"))
    assert gp["population"] == 100 and gp["generations"] == "G0-G9"
    assert gp["mutation_probability"] == .1 and gp["crossover_probability"] == .8
    assert gp["elitism"] == 2 and gp["tournament"] == 3 and gp["max_depth_root_zero"] == 8
    i = test["instance"]
    for role, key in (("R", "routing"), ("S", "sequencing")):
        counts = Counter(terminals(train[key]["ast"]))
        assert set(counts) <= set(schema[role])
        for feature in schema[role]:
            stats = usage[arm, role, feature]
            stats["champion_nodes"] += counts[feature]
            stats["champions_using"] += int(counts[feature] > 0)
    with (folder / "feature_usage.csv").open(encoding="utf-8-sig") as handle:
        for f in csv.DictReader(handle):
            if f["kind"] == "terminal":
                stats = usage[arm, f["role"], f["name"]]
                stats["population_nodes"] += int(f["tree_occurrences"])
                stats["population_trees_using"] += int(f["trees_with_terminal"])
    row = dict(instance=i, seed=test["gp_seed"], arm=arm, train_J=float(train["train_J"]),
               test_J=float(test["J"]), train_late=train["late_orders"], test_late=int(test["late_original_orders"]),
               train_delay=float(train["total_delay_seconds"]), test_delay=float(test["delay_seconds"]),
               train_km=float(train["km"]), test_km=float(test["distance_km"]),
               train_s=read(folder / "performance_summary.json")["wall_seconds"],
               nodes_s=train["nodes_s"], nodes_r=train["nodes_r"], depth_s=train["depth_s"], depth_r=train["depth_r"],
               slack_r=int("min_old_slack_slots" in set(terminals(train["routing"]["ast"]))),
               test_hash=test["orders_sha256"], train_hash=protocol["data"]["train_payload_sha256"])
    for split in ("train", "test"):
        assert isclose(row[split+"_J"], row[split+"_km"]/5 + row[split+"_delay"]*10000/3600)
        ref = root / "vnsme" / f"I{i:02}" / (split + ("75" if split=="train" else "25")) / "comparison.json"
        if ref.exists():
            v = read(ref)
            assert v["orders_sha256"] == row[split+"_hash"] and v["initial_locations_sha256"] == test["initial_locations_sha256"]
            row[split+"_vs_vnsme"] = row[split+"_J"] - float(v["J"])
        else:
            row[split+"_vs_vnsme"] = ""
    rows.append(row)

index = {(r["instance"],r["seed"],r["arm"]):r for r in rows}
assert len(index) == len(rows) == 60
save("seeds.csv", rows)
save("features.csv", [dict(arm=a, role=r, feature=f, **stats) for (a,r,f),stats in sorted(usage.items())])
summary, pairs = [], []
for i in (*instances, "all"):
    for split in ("train", "test"):
        scores = {}
        for arm in arms:
            group = [index[j,s,arm] for j in instances if i in (j,"all") for s in range(42,47)]
            values = [r[split+"_J"] for r in group]
            scores[arm] = values
            summary.append(dict(instance=i, split=split, arm=arm, n=len(group), mean=mean(values),
                median=median(values), std=stdev(values), worst=max(values),
                late=sum(r[split+"_late"] for r in group), zero=sum(r[split+"_delay"]==0 for r in group),
                km=mean(r[split+"_km"] for r in group), train_s=mean(r["train_s"] for r in group),
                nodes_s=mean(r["nodes_s"] for r in group), nodes_r=mean(r["nodes_r"] for r in group)))
        for a,b in zip(arms,arms[1:]):
            diffs = [y-x for x,y in zip(scores[a],scores[b])]
            pairs.append(dict(instance=i,split=split,change=a+" -> "+b,mean_delta=mean(diffs),
                              median_delta=median(diffs),wins=sum(x<0 for x in diffs),
                              ties=diffs.count(0), losses=sum(x>0 for x in diffs)))
save("summary.csv",summary)
save("paired.csv",pairs)
