"""Matched local contrasts, sidecar resource traces and the single-process follow-up."""
import csv
import re
from statistics import median
import sys

from extract import OUT, COPY, write
from summarize import lines, publish, population, RAW


def switches(pos, rows):
    candidates = []
    for prev, curr in zip(rows, rows[1:]):
        if (prev["route_max"] != curr["route_max"] or not prev["feasible"]
                or prev["accelerated"]/prev["feasible"] < .80 or curr["accelerated"] != 0
                or abs(curr["feasible"]/prev["feasible"]-1) > .10):
            continue
        rec = dict(position=pos,group=population[pos]["group"],route_max=curr["route_max"])
        for label, r in (("before",prev),("after",curr)):
            for name in ("group","epoch","feasible","examined","batch_s","accelerated","port_excess"):
                rec[label+"_"+name]=r.get(name,"NA")
        rec["ratio"] = curr["batch_s"]/prev["batch_s"]
        candidates.append(rec)
    return candidates


contrast = []
resources = []
for pos in population:
    path = RAW/str(pos)/"groups.jsonl"
    if path.exists():
        contrast.extend(switches(pos,list(lines(path))))
write("profiling/adjacent_switches.csv",sorted(contrast,key=lambda r:-r["ratio"]))
for stamp, pos, cpu, rss, read, written in csv.reader((RAW/"resources.csv").open()):
    local_start = COPY/"pair"/pos/"start"
    single = local_start.exists() and int(stamp)/1000 >= local_start.stat().st_mtime
    start = (local_start if single else RAW/pos/"start").stat().st_mtime
    resources.append(dict(position=pos,mode="single" if single else "parallel",wall_approx_s=round(int(stamp)/1000-start,3),
                          process_cpu_lifetime_s=cpu,working_set_bytes=rss,
                          process_read_bytes=read,process_write_bytes=written))
write("profiling/windows_samples.csv",resources)
if "--main-only" in sys.argv:
    sys.exit()
pair = []
for pos in (66,12):
    path = COPY/"pair"/str(pos)
    original = list(lines(RAW/str(pos)/"groups.jsonl"))
    measured = list(lines(path/"groups.jsonl"))
    events = list(lines(path/"events.jsonl"))
    last = events[-1]
    text = (path/"stacks.txt").read_text(errors="replace")
    text = re.sub(r'File ".*[\\/]', 'File "', text)
    text = re.sub(r"Thread 0x[0-9a-fA-F]+","Thread",text)
    stem = OUT/"profiling"/f"single_{pos}"
    stem.with_suffix(".txt").write_text(text,encoding="utf8")
    publish(stem.with_suffix(".groups.jsonl.gz"),measured)
    publish(stem.with_suffix(".events.jsonl.gz"),events)
    if last["kind"]=="pass":
        assert last["signature"] == population[pos]["decision_signature_sha256"]
        assert last["J"] == population[pos]["J"]
    keys = ("epoch","sim","examined","feasible","lifo","capacity","R","accelerated","route_max","squared_stops")
    n = min(len(original),len(measured))
    assert all(all(a[k]==b[k] for k in keys) for a,b in zip(original,measured))
    assert not any(r["accelerated"] and r["port_excess"]>0 for r in measured)
    for start in range(0,n,100):
        end = min(n,start+100)
        old, new = original[start:end], measured[start:end]
        pair.append(dict(position=pos,first=start+1,last=end,counts_match=True,
                         parallel_batch_s=sum(r["batch_s"] for r in old),
                         single_batch_s=sum(r["batch_s"] for r in new),
                         single_port_excess_groups=sum(r["port_excess"]>0 for r in new),
                         single_accelerated=sum(r["accelerated"] for r in new)))
    print(pos,last["kind"],last["wall"],last.get("signature"),n,
          last["counters"]["batch_s"],text.count(" in batch\n"))
    if pos==12:
        write("profiling/single_switches.csv",switches(pos,measured))
write("profiling/single_vs_parallel.csv",pair)
