"""Descriptive statistics. Completion times and censored bounds are separate."""
import csv
import json
import math
from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean, median, pstdev, correlation

from extract import OUT, write

rows = list(csv.DictReader((OUT/"population_g0.csv").open()))
trees = json.loads((OUT/"trees_g0.json").read_text())
groups = {g:[r for r in rows if r["group"]==g] for g in "ABC"}
assert [len(g) for g in groups.values()] == [60,23,17]


def quantile(values,q):
    data = sorted(values)
    index = (len(data)-1)*q
    return data[int(index)] + (index-int(index))*(data[math.ceil(index)]-data[int(index)])


def summary(values):
    if not values:
        return dict(n=0,minimum="NA",p10="NA",p25="NA",median="NA",p75="NA",p90="NA",maximum="NA",mean="NA",sd="NA")
    return dict(n=len(values),minimum=min(values),p10=quantile(values,.1),p25=quantile(values,.25),
                median=median(values),p75=quantile(values,.75),p90=quantile(values,.9),
                maximum=max(values),mean=mean(values),sd=pstdev(values))


def ranks(x):
    ordered = sorted(x)
    counts = Counter(x)
    return [ordered.index(v)+(counts[v]-1)/2 for v in x]


def spearman(x,y):
    if min(len(set(x)),len(set(y)))<2:
        return "NA"
    return correlation(ranks(x),ranks(y))


def fragments(node, bag):
    if "args" not in node:
        return "constant" if "const" in node else "f"
    left, right = [fragments(child,bag) for child in node["args"]]
    bag[json.dumps(node,sort_keys=True)] += 1
    return f"({left}{node['op']}{right})"


def similarity(a,b):
    union = sum((a|b).values())
    return sum((a&b).values())/union if union else "NA"


bags = {}
for r,t in zip(rows,trees):
    assert int(r["position"])==t["position"]
    for role in "SR":
        bag = Counter()
        r[role+"_shape"] = fragments(t[role],bag)
        bags[r["position"],role] = bag
        for name in ("feature","operators","const"):
            r[role+"_"+name+"_count"] = sum(json.loads(r[role+"_"+name]).values())
similar = []
for a,b in combinations(rows,2):
    row = dict(first=a["position"],second=b["position"],groups="".join(sorted([a["group"],b["group"]])))
    for role in "SR":
        row[role+"_same_ast"] = int(a[role+"_expression"]==b[role+"_expression"])
        row[role+"_same_shape"] = int(a[role+"_shape"]==b[role+"_shape"])
        row[role+"_subtree_jaccard"] = similarity(bags[a["position"],role],bags[b["position"],role])
    similar.append(row)
write("tree_similarity.csv",similar)
metrics = ["S_nodes","R_nodes","S_depth","R_depth","J","distance","tardiness_seconds","late_orders",
           "runtime","candidate_count","sequencing_evaluations","routing_evaluations",
           "feature_extraction_seconds"]+[r+"_"+k+"_count" for r in "SR" for k in ("feature","operators","const")]
stats, frequencies, relationships = [],[],[]
for name, group in {**groups,"AB":groups["A"]+groups["B"],"ABC":rows}.items():
    for field in metrics:
        values = [float(r[field]) for r in group if r[field]!="NA"]
        stats.append(dict(group=name,metric=field,**summary(values)))
        if name!="ABC":
            pairs = [(float(r[field]),float(r["runtime"])) for r in group if r[field]!="NA" and r["runtime"]!="NA"]
            relationships.append(dict(group=name,metric=field,target="completed_runtime_s",n=len(pairs),
                                      spearman=spearman([x for x,y in pairs],[y for x,y in pairs])))
        elif len(values)==100:
            relationships.append(dict(group=name,metric=field,target="timeout_at_3600",n=100,
                                      spearman=spearman(values,[int(r["group"]=="C") for r in rows])))
    if len(name)>1:
        continue
    for role in "SR":
        for kind in ("feature","operators","const","shape"):
            def counts(row):
                return Counter({row[role+"_shape"]:1}) if kind=="shape" else Counter(json.loads(row[role+"_"+kind]))
            all_names = sorted({key for row in rows for key in counts(row)})
            for key in all_names:
                values = [counts(row)[key] for row in group]
                frequencies.append(dict(group=name,role=role,kind=kind,value=key,trees_with=sum(v>0 for v in values),
                                        prevalence=sum(v>0 for v in values)/len(group),occurrences=sum(values),per_tree=mean(values)))
write("group_statistics.csv",stats)
write("feature_frequency.csv",frequencies)
write("runtime_analysis.csv",relationships)
# Piecewise product-limit description, one final observation per position.
observations = sorted([(3600 if r["group"]=="C" else float(r["runtime"]),r["group"]!="C") for r in rows])
survival, at_risk, table = 1,100,[]
for t in sorted({t for t,_ in observations}):
    events = observations.count((t,True))
    censored = observations.count((t,False))
    survival *= 1-events/at_risk
    table.append(dict(seconds=t,at_risk=at_risk,completions=events,censored=censored,survival=survival))
    at_risk -= events+censored
write("runtime_survival.csv",table)
for r in stats:
    if len(r["group"])==1 and r["metric"] in metrics[:13]:
        print(r["group"],r["metric"],r["median"])
for r in relationships:
    if r["group"] in ("AB","ABC"):
        print(r["group"],r["metric"],r["spearman"])
