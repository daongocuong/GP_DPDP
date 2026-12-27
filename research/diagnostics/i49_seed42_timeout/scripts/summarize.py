"""Publish only telemetry, without paths, order IDs, traces of raw orders or model objects."""
import csv
import gzip
import json
import re
import sys
from collections import Counter
from statistics import median

import orjson
from extract import COPY, OUT, write

RAW = COPY/"raw"
DEST = OUT/"diagnostic_replay"
population = {int(r["position"]):r for r in csv.DictReader((OUT/"population_g0.csv").open())}
summary, matched, stacks, periods = [], [], [], []
counters = ("examined feasible rejected capacity lifo forecast_candidates S R groups no_winner "
            "deferred_groups accelerated batch_s group_s encode_s decision_s enumeration_s "
            "R_score_s metrics_s forecast_s predict_s snapshot_s check_s feature_inclusive_s "
            "trace_write_s event_s audit_s verify_s").split()


def lines(path):
    with path.open("rb") as stream:
        for line in stream:
            if line.endswith(b"\n"):
                yield orjson.loads(line)


def publish(path, records):
    with path.open("wb") as f, gzip.GzipFile(filename="",mode="wb",fileobj=f,mtime=0,compresslevel=4) as stream:
        for record in records:
            if "error" in record:
                record["error"] = record["error"].strip().splitlines()[-1]
            stream.write(orjson.dumps(record)+b"\n")


def measure(row):
    c = Counter(row["counters"])
    return dict(wall=row["wall"],cpu=row["cpu"],epoch=row["epoch"],sim=row["sim"],
                arrived=row.get("appeared","NA"),delivered=row.get("delivered","NA"),
                accepted=row.get("accepted","NA"),deferred=row.get("deferred","NA"),
                route_max=row.get("route_max","NA"),load_sd=row.get("load_sd","NA"),
                active_vehicles=row.get("active_vehicles","NA"),
                batch_fraction=c["batch_s"]/row["wall"],
                us_per_feasible=c["batch_s"]*1e6/c["feasible"] if c["feasible"] else "NA",
                accelerated_fraction=c["accelerated"]/c["feasible"] if c["feasible"] else "NA",
                **{k:c[k] for k in counters})


def profile(directory):
    pos = int(directory.name)
    key = dict(position=pos,group=population[pos]["group"])
    events = list(lines(directory/"events.jsonl"))
    groups = list(lines(directory/"groups.jsonl"))
    decisions = [e for e in events if e["kind"]=="decision"]
    if not decisions:
        return
    last = events[-1]
    status = {"error":"metadata_error","pass":"completed","censored":"censored_300"}.get(last["kind"],"censored_300")
    if last["kind"]=="error":
        assert "partition_orders_sha256" in last["error"]
    if status=="completed":
        assert last["signature"]==population[pos]["decision_signature_sha256"]
        assert last["J"]==population[pos]["J"]
    assert all(g["examined"]==g["feasible"]+g["capacity"]+g["lifo"] for g in groups)
    suffix = f"{pos:02}"
    publish(DEST/f"events_{suffix}.jsonl.gz",events)
    publish(DEST/f"groups_{suffix}.jsonl.gz",groups)
    text = (directory/"stacks.txt").read_text(errors="replace")
    text = re.sub(r'File ".*[\\/]', 'File "', text)
    text = re.sub(r"Thread 0x[0-9a-fA-F]+","Thread",text)
    (OUT/"profiling"/f"stacks_{suffix}.txt").write_text(text,encoding="utf-8")
    heads = Counter()
    for sample in text.split("Timeout (")[1:]:
        frame = re.search(r'File "([^"]+)", line .*? in ([^\n]+)',sample)
        heads[".".join(frame.groups()) if frame else "NA"] += 1
    for frame,n in heads.items():
        stacks.append(dict(**key,frame=frame,samples=n))
    ram = [r["rss_mb"] for r in events if r.get("rss_mb")]
    holds = [r for r in decisions if r.get("hold")]
    summary.append(dict(**key,status=status,**measure(last),samples=sum(heads.values()),
                        top_batch=heads["replay.py.batch"],ram_max_mb=max(ram,default="NA"),
                        hold_epochs=len(holds),hold_callback_s=sum(r["decision_s"] for r in holds),
                        last_decision=decisions[-1]["epoch"],decision_count=len(decisions),
                        last_group=groups[-1]["group"],signature_check="match" if status=="completed" else "NA"))
    for axis, targets in (("wall",[10,30,50,120,240,290]),("sim",[6000,12000,18000,21000,24000,30000,36000])):
        for target in targets:
            eligible = [r for r in (decisions if axis=="sim" else events) if r[axis]<=target]
            if eligible and last[axis]>=target and (axis=="wall" or eligible[-1]["sim"]==target):
                matched.append(dict(**key,axis=axis,target=target,**measure(eligible[-1])))
    for begin in range(0,len(groups),100):
        block = groups[begin:begin+100]
        total = lambda k: sum(g[k] for g in block)
        feasible = total("feasible")
        periods.append(dict(**key,first=begin+1,last=begin+len(block),
                    wall=block[-1]["wall"],sim=block[-1]["sim"],
                    max_route=max(g["route_max"] for g in block),
                    squared_stops=median(g["squared_stops"] for g in block),
                    examined=total("examined"),feasible=feasible,
                    accelerated=total("accelerated"),batch_s=total("batch_s"),
                    group_s=total("group_s"),us_per_feasible=total("batch_s")*1e6/feasible if feasible else "NA"))


for pos in json.loads((DEST/"selection.json").read_text()):
    directory = RAW/str(pos)
    if (directory/"events.jsonl").exists():
        profile(directory)
if "--partial" not in sys.argv:
    assert len(summary)==27
write("profiling/rollouts.csv",summary)
write("profiling/stack_samples.csv",stacks)
write("profiling/group_windows.csv",periods)
write("profiling/matched.csv",matched)
aggregates=[]
for axis,target in sorted(set((r["axis"],r["target"]) for r in matched)):
    for group in "ABC":
        samples=[r for r in matched if r["axis"]==axis and r["target"]==target and r["group"]==group]
        if not samples:
            continue
        row=dict(axis=axis,target=target,group=group,n=len(samples))
        for k in list(samples[0])[4:]:
            numbers=[r[k] for r in samples if r[k]!="NA"]
            row[k]=median(numbers) if numbers else "NA"
        aggregates.append(row)
write("profiling/matched_medians.csv",aggregates)
print(Counter(r["status"] for r in summary))
