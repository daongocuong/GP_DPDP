"""Read an offline backup. Optional verify mode fingerprints the original read-only."""
import csv, hashlib, json, shutil, sqlite3, sys, zlib
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[3]
COPY = ROOT / "diag49_private"
RUN = ROOT / "experiments/training/F4_DMC_MIXW_D24_I49_seed42_M20"


def write(name, rows):
    with (OUT/name).open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def dump(name, value):
    (OUT/name).write_text(json.dumps(value, indent=2, sort_keys=True)+"\n", encoding="utf8")


def unpack(blob):
    return json.loads(zlib.decompress(blob))


def fingerprint(db, path):
    result = {"integrity": db.execute("pragma integrity_check").fetchone()[0]}
    for table in ("evaluations", "checkpoint", "run_checkpoints", "positions", "rollout_calls"):
        digest = hashlib.sha256()
        rows = list(db.execute(f"select * from {table} order by 1,2"))
        for row in rows:
            digest.update(repr(tuple(row)).encode())
        result[table] = [len(rows), digest.hexdigest()]
    result["checkpoint_json"] = hashlib.sha256((path/"checkpoint_F4_seed42.json").read_bytes()).hexdigest()
    result["fitness_count"] = result["evaluations"][0]
    assert result["integrity"] == "ok" and result["fitness_count"] == 83
    return result


def stage():
    """Copy execution files only, using the backup API for a consistent SQLite image."""
    COPY.mkdir(exist_ok=False)
    db = sqlite3.connect((RUN/"ledger.sqlite").as_uri()+"?mode=ro",uri=True)
    try:
        before = fingerprint(db,RUN)
        with sqlite3.connect(COPY/"copy.db") as backup:
            db.backup(backup)
    finally:
        db.close()
    for path in RUN.iterdir():
        if path.suffix in (".py",".pyd",".json"):
            shutil.copy2(path,COPY/path.name)
    for name in ("source_overlay","runtime"):
        shutil.copytree(RUN/name,COPY/name)
    dump("integrity_before.json",before)


def describe(tree, counts):
    if "args" in tree:
        op = tree["op"]
        counts["operators"][op] += 1
        a, b = [describe(t, counts) for t in tree["args"]]
        return f"({a} {op} {b})"
    kind, value = next(iter(tree.items()))
    counts[kind][str(value)] += 1
    return str(value)


def extract(db):
    trees = {(r["role"],r["tree_hash"]):unpack(r["data_z"]) for r in db.execute("select * from active_trees")}
    completed = {r["eval_key"]: dict(unpack(r["result_z"]), **unpack(r["diagnostics_z"]))
                 for r in db.execute("select * from evaluations")}
    measured = {}
    for path in (COPY/"runtime").glob("worker_*.jsonl"):
        for line in path.read_text().splitlines():
            row = json.loads(line)
            if row["status"] != "START":
                measured[row["eval_key"]] = row
    attempts = defaultdict(list)
    positions = list(db.execute("select * from positions join pairs using(run_id,pair_hash) order by position"))
    index = {r["eval_key"]:r["position"] for r in positions}
    assert len(index) == 100 and len(measured) == 40
    for row in db.execute("select * from rollout_calls order by id"):
        key = row["eval_key"]
        passed = row["status"] == "PASS"
        new = row["attempt"] == 4
        extra = measured[key] if new else {}
        runtime = extra.get("runtime_seconds",row["elapsed_seconds"] if passed else "NA")
        residual = row["elapsed_seconds"]-runtime if not passed and new else "NA"
        attempts[key].append(dict(position=index[key], **{k:v if v is not None else "NA" for k,v in dict(row).items()},
            budget_s=3600 if new else 600, runtime_s=runtime, queue_s="NA",queue_and_overhead_s=residual,
            elapsed_basis="rollout" if passed else "submit_to_collection",
            actual_worker_pid=extra.get("worker_pid",row["worker_pid"] or "NA"),
            worker_start_utc=extra.get("started_utc","NA"), right_censored=row["error_type"]=="TimeoutError"))
    write("rollout_attempts.csv", sorted(sum(attempts.values(),[]), key=lambda x:x["id"]))
    population, pairs = [], []
    for pos in positions:
        key = pos["eval_key"]
        calls = attempts[key]
        last = calls[-1]
        result = completed.get(key,{})
        group = "A" if len(calls)==1 else "B" if result else "C"
        record = {k:pos[k] for k in ("position","eval_key","pair_hash")}
        pair = dict(record)
        record.update(group=group, status=last["status"], attempts=len(calls),
            history="|".join(str(c["budget_s"])+"-"+(c["error_type"] if c["status"]=="FAIL" else "PASS") for c in calls))
        for role in "SR":
            suffix = role.lower()
            tree = trees[role,pos["hash_"+suffix]]
            pair[role] = tree
            counts = {k:Counter() for k in ("feature","operators","const")}
            record[role+"_nodes"] = pos["nodes_"+suffix]
            record[role+"_depth"] = pos["depth_"+suffix]
            record[role+"_expression"] = describe(tree,counts)
            for kind, values in counts.items():
                record[role+"_"+kind] = json.dumps(values, sort_keys=True)
        for col, source in dict(J="J_recalculated", distance="total_distance_km", tardiness_seconds="total_delay_seconds",
                late_orders="late_original_orders", runtime="elapsed_seconds",candidate_count="candidate_count",
                sequencing_evaluations="sequencing_evaluations",routing_evaluations="routing_evaluations",
                feature_extraction_seconds="feature_extraction_seconds",audit_status="audit_status",
                decision_signature_sha256="decision_signature_sha256",decision_signature="decision_signature").items():
            record[col] = result.get(source,"NA")
        record.update(right_censored=group=="C",censor_limit_s=3600 if group=="C" else "NA",
                      last_worker_s=last["runtime_s"])
        pairs.append(pair)
        population.append(record)
    write("population_g0.csv",population)
    dump("trees_g0.json",pairs)
    selected = []
    for group in "ABC":
        members = [r for r in population if r["group"]==group]
        if group != "C":
            members.sort(key=lambda r:float(r["runtime"]))
            members = [members[round((len(members)-1)*q)] for q in (0,.25,.5,.75,1)]
        selected.extend(r["position"] for r in members)
    dump("diagnostic_replay/selection.json", selected)
    print(selected)


if __name__ == "__main__":
    if "--stage" in sys.argv:
        stage()
    verify = "--verify" in sys.argv
    path = RUN if verify else COPY
    db = sqlite3.connect((path/("ledger.sqlite" if verify else "copy.db")).as_uri()+"?mode=ro",uri=True)
    db.row_factory = sqlite3.Row
    current = fingerprint(db,path)
    if verify:
        assert current == json.loads((OUT/"integrity_before.json").read_text())
        dump("integrity_after.json",current)
    else:
        initial = OUT/"integrity_before.json"
        if initial.exists():
            assert current == json.loads(initial.read_text())
        else:
            dump(initial.name,current)
        extract(db)
    db.close()
