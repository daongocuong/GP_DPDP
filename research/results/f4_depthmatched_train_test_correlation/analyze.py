"""Audit and summarize saved F4 depth-matched Train75/Test25 results."""
import csv
import json
import math
import re
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRAIN = Path(__file__).resolve().parents[4] / "experiments/training/F4-DepthMatched-D2-4_r01"
REPORTS = Path(__file__).resolve().parents[3] / "reports/f4_depthmatched_20261218/multinstance_test25"
TRAIN_CSV = REPORTS / "train_results.csv"
TEST_CSV = REPORTS / "results.csv"
KEYS = ("instance", "mutation", "gp_seed")
EXPECTED = {(i, m, s) for i in range(1, 17) for m in (.05, .10) for s in range(42, 47)}


def csv_read(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(name, rows):
    if not rows:
        return
    with (ROOT / name).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def key(row):
    return (int(row["instance"]), round(float(row["mutation"]), 2), int(row["gp_seed"]))


def average_ranks(values):
    ordered = sorted(enumerate(values), key=lambda pair: pair[1])
    ranks = [0.0] * len(values)
    start = 0
    while start < len(ordered):
        end = start + 1
        while end < len(ordered) and ordered[end][1] == ordered[start][1]:
            end += 1
        average = ((start + 1) + end) / 2
        for position in range(start, end):
            ranks[ordered[position][0]] = average
        start = end
    return ranks


def correlation(x, y):
    n = len(x)
    if n < 3:
        return (None, None)
    def pearson(a, b):
        ma, mb = statistics.mean(a), statistics.mean(b)
        da = [v - ma for v in a]
        db = [v - mb for v in b]
        denom = math.sqrt(sum(v*v for v in da) * sum(v*v for v in db))
        return sum(a*b for a, b in zip(da, db)) / denom if denom else None
    return pearson(x, y), pearson(average_ranks(x), average_ranks(y))


def fmt(value):
    return "" if value is None else f"{value:.8f}"


train_rows = csv_read(TRAIN_CSV)
test_rows = csv_read(TEST_CSV)
train = {key(r): r for r in train_rows}
test = {key(r): r for r in test_rows}
if len(train) != 160 or len(test) != 160 or set(train) != EXPECTED or set(test) != EXPECTED:
    raise ValueError(f"Unexpected coverage train={len(train)} test={len(test)}")
records = []
for k in sorted(EXPECTED):
    tr, te = train[k], test[k]
    if tr["audit"] != "PASS" or te["audit"] != "PASS" or te["attempt_status"] != "PASS":
        raise ValueError(f"Audit failure for {k}")
    if tr["hash_s"] != te["hash_s"] or tr["hash_r"] != te["hash_r"]:
        raise ValueError(f"Champion identity mismatch for {k}")
    instance, mutation, seed = k
    train_j = float(tr["train_J"])
    train_km, train_delay = float(tr["km"]), float(tr["total_delay_seconds"])
    train_distance = train_km / 5
    train_delay_score = train_delay * 10000 / 3600
    test_j = float(te["J"])
    test_distance = float(te["distance_score"])
    test_delay_score = float(te["delay_score"])
    if not math.isclose(train_j, train_distance + train_delay_score, rel_tol=1e-9, abs_tol=1e-7):
        raise ValueError(f"Train objective mismatch {k}")
    if not math.isclose(test_j, test_distance + test_delay_score, rel_tol=1e-9, abs_tol=1e-7):
        raise ValueError(f"Test objective mismatch {k}")
    records.append(dict(instance=instance, mutation=mutation, seed=seed,
        run_id=tr["run_id"], train_J=train_j, test_J=test_j,
        train_distance_score=train_distance, train_delay_score=train_delay_score,
        train_km=train_km, train_delay_seconds=train_delay, train_late=int(tr["late_orders"]),
        test_distance_score=test_distance, test_delay_score=test_delay_score,
        test_km=float(te["distance_km"]), test_delay_seconds=float(te["delay_seconds"]),
        test_late=int(te["late_original_orders"]), test_orders=int(te["test_orders"]),
        test_items=int(te["test_items"]), first_generation=int(tr["first_generation"]),
        nodes_s=int(tr["nodes_s"]), nodes_r=int(tr["nodes_r"]),
        test_audit=te["audit"], test_hash=te["orders_sha256"], champion_hash_s=tr["hash_s"],
        champion_hash_r=tr["hash_r"]))
write_csv("run_metrics.csv", records)

# Preserve all available Top5 training records, with explicit validation/test flags from each lock.
top5_rows = []
top5_run_summary = []
for record in records:
    i, m, s = record["instance"], record["mutation"], record["seed"]
    run_dir = TRAIN / record["run_id"]
    lock = json.loads((run_dir / "top5_selection_lock.json").read_text(encoding="utf-8-sig"))
    if lock.get("validation_used") is not False or lock.get("test25_used") is not False:
        raise ValueError(f"Top5 lock reports held-out access: {record['run_id']}")
    entries = lock["entries"]
    if len(entries) != 5 or entries[0]["hash_s"] != record["champion_hash_s"] or entries[0]["hash_r"] != record["champion_hash_r"]:
        raise ValueError(f"Top5 does not include the saved champion at rank 1: {record['run_id']}")
    top5_run_summary.append(dict(instance=i, mutation=m, seed=s, run_id=record["run_id"],
        top5_rows=len(entries), unique_pair_count=lock["unique_pair_count"],
        train_J_min=float(entries[0]["train_J"]),
        train_J_max=float(entries[-1]["train_J"]),
        train_J_unique=len(set(float(e["train_J"]) for e in entries)),
        rank1_to_rank5_train_J_delta=float(entries[-1]["train_J"])-float(entries[0]["train_J"]),
        validation_used=lock["validation_used"], test25_used=lock["test25_used"]))
    for entry in entries:
        top5_rows.append(dict(instance=i, mutation=m, seed=s, run_id=record["run_id"],
            rank=entry["rank"], first_generation=entry["first_generation"], train_J=float(entry["train_J"]),
            distance_km=float(entry["distance_km"]), delay_seconds=float(entry["delay_seconds"]),
            late_orders=int(entry["late_orders"]), nodes_s=entry["nodes_s"], nodes_r=entry["nodes_r"],
            hash_s=entry["hash_s"], hash_r=entry["hash_r"], pair_hash=entry["pair_hash"],
            validation_used=False, test25_scored=False))
write_csv("top5_train_candidates.csv", top5_rows)
write_csv("top5_run_summary.csv", top5_run_summary)

corr_rows = []
def add_corr(scope, label, subset, x_name="train_J", y_name="test_J"):
    x = [r[x_name] for r in subset]
    y = [r[y_name] for r in subset]
    p, s = correlation(x, y)
    corr_rows.append(dict(scope=scope, group=label, n=len(subset), metric_x=x_name,
        metric_y=y_name, pearson=fmt(p), spearman=fmt(s)))

add_corr("overall", "all", records)
for instance in range(1, 17):
    subset = [r for r in records if r["instance"] == instance]
    add_corr("instance", f"I{instance:02d}", subset)
for mutation in (.05, .10):
    subset = [r for r in records if r["mutation"] == mutation]
    add_corr("mutation", f"{mutation:.0%}", subset)
for seed in range(42, 47):
    subset = [r for r in records if r["seed"] == seed]
    add_corr("seed", str(seed), subset)
for instance in range(1, 17):
    for mutation in (.05, .10):
        subset = [r for r in records if r["instance"] == instance and r["mutation"] == mutation]
        add_corr("instance_mutation", f"I{instance:02d}_{mutation:.0%}", subset)
for mutation in (.05, .10):
    for seed in range(42, 47):
        subset = [r for r in records if r["mutation"] == mutation and r["seed"] == seed]
        add_corr("mutation_seed", f"{mutation:.0%}_seed{seed}", subset)
# Remove instance and mutation cell means to reduce score-scale confounding.
cell_means = {}
for instance in range(1, 17):
    for mutation in (.05, .10):
        cell = [r for r in records if r["instance"] == instance and r["mutation"] == mutation]
        cell_means[instance, mutation] = (statistics.mean(r["train_J"] for r in cell),
            statistics.mean(r["test_J"] for r in cell))
centered = [dict(r, train_J=r["train_J"]-cell_means[r["instance"],r["mutation"]][0],
    test_J=r["test_J"]-cell_means[r["instance"],r["mutation"]][1]) for r in records]
add_corr("within_instance_mutation_centered", "cell_mean_removed", centered)
for mutation in (.05, .10):
    subset = [r for r in centered if r["mutation"] == mutation]
    add_corr("within_instance_mutation_centered_by_mutation", f"{mutation:.0%}", subset)
write_csv("correlations.csv", corr_rows)

component_rows = []
for scope, groups in (
    ("overall", [("all", records)]),
    ("mutation", [(f"{m:.0%}", [r for r in records if r["mutation"] == m]) for m in (.05,.10)]),
):
    for label, subset in groups:
        for x,y in (
            ("train_J","test_J"),
            ("train_J","test_distance_score"),
            ("train_J","test_delay_score"),
            ("train_distance_score","test_distance_score"),
            ("train_delay_score","test_delay_score"),
            ("train_distance_score","test_delay_score"),
            ("train_delay_score","test_distance_score"),
        ):
            p,s=correlation([r[x] for r in subset],[r[y] for r in subset])
            component_rows.append(dict(scope=scope,group=label,n=len(subset),train_metric=x,test_metric=y,
                pearson=fmt(p),spearman=fmt(s)))
write_csv("component_correlations.csv",component_rows)

# Paired ranks across seeds in each instance/mutation cell, lower J is better.
rank_rows=[]
hit_rows=[]
for mutation in (.05,.10,"all"):
    subsets=[]
    for instance in range(1,17):
        subset=[r for r in records if r["instance"]==instance and (mutation=="all" or r["mutation"]==mutation)]
        subsets.append((instance,subset))
    for instance,subset in subsets:
        if mutation=="all":
            continue
        trank=average_ranks([r["train_J"] for r in subset])
        terank=average_ranks([r["test_J"] for r in subset])
        for r,a,b in zip(subset,trank,terank):
            rank_rows.append(dict(instance=instance,mutation=mutation,seed=r["seed"],
                train_rank=a,test_rank=b,rank_delta=b-a,train_J=r["train_J"],test_J=r["test_J"]))
        train_best=min(r["train_J"] for r in subset)
        test_best=min(r["test_J"] for r in subset)
        train_best_seeds=[r["seed"] for r in subset if r["train_J"]==train_best]
        test_best_seeds=[r["seed"] for r in subset if r["test_J"]==test_best]
        overlap=set(train_best_seeds)&set(test_best_seeds)
        hit_rows.append(dict(instance=instance,mutation=mutation,n=5,train_best_seeds=";".join(map(str,train_best_seeds)),
            test_best_seeds=";".join(map(str,test_best_seeds)),train_test_best_overlap=";".join(map(str,sorted(overlap))),
            tie_aware_hit=int(bool(overlap)),strict_unique_hit=int(len(train_best_seeds)==1 and train_best_seeds==test_best_seeds)))
write_csv("seed_ranks.csv",rank_rows)
write_csv("champion_selection_hits.csv",hit_rows)

rank_summary=[]
for mutation in (.05,.10):
    grp=[r for r in hit_rows if r["mutation"]==mutation]
    rank_summary.append(dict(mutation=f"{mutation:.0%}",groups=len(grp),
        tie_aware_hits=sum(r["tie_aware_hit"] for r in grp),tie_aware_rate=sum(r["tie_aware_hit"] for r in grp)/len(grp),
        strict_unique_hits=sum(r["strict_unique_hit"] for r in grp),
        train_min_tied_groups=sum(";" in r["train_best_seeds"] for r in grp)))
rank_summary.append(dict(mutation="all_32",groups=len(hit_rows),
    tie_aware_hits=sum(r["tie_aware_hit"] for r in hit_rows),
    tie_aware_rate=sum(r["tie_aware_hit"] for r in hit_rows)/len(hit_rows),
    strict_unique_hits=sum(r["strict_unique_hit"] for r in hit_rows),
    train_min_tied_groups=sum(";" in r["train_best_seeds"] for r in hit_rows)))
write_csv("champion_hit_summary.csv",rank_summary)

# Cell-level descriptive summaries.
cell_rows=[]
for instance in range(1,17):
    for mutation in (.05,.10):
        subset=[r for r in records if r["instance"]==instance and r["mutation"]==mutation]
        p,s=correlation([r["train_J"] for r in subset],[r["test_J"] for r in subset])
        cell_rows.append(dict(instance=instance,mutation=mutation,n=len(subset),pearson=fmt(p),spearman=fmt(s),
            train_J_mean=statistics.mean(r["train_J"] for r in subset),test_J_mean=statistics.mean(r["test_J"] for r in subset),
            train_J_sd=statistics.stdev(r["train_J"] for r in subset),test_J_sd=statistics.stdev(r["test_J"] for r in subset)))
write_csv("instance_mutation_summary.csv",cell_rows)
print(json.dumps(dict(run_count=len(records),top5_runs=len(top5_run_summary),top5_candidates=len(top5_rows),
    corr_rows=len(corr_rows),rank_cells=len(hit_rows)),indent=2))

