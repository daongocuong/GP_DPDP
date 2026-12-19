"""Isolated adaptive evaluation using the pinned F4 r04 Windows runner."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import sqlite3
import statistics
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

OUT = Path(__file__).resolve().parent
REPO = OUT.parents[2]
WS = REPO.parent
BASE = WS / "experiments/training/F4-DepthMatchedCross-MixedMut-D2-4_I1-I16_M10_r04"
RUNS = WS / "experiments/training/f4_adaptive_multi_scenario"
SOURCE = WS / "reports/benchmarks/new10_windows_release/work/source"
DATA = WS / "datasets/huawei-xingtian/benchmark"
sys.path.insert(0, str(OUT.parent / "f4_multi_scenario_fitness_r01"))
from scenario import rollout, mean

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def write(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2), encoding="utf8")
    tmp.replace(path)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def shortlist(rows):
    """Input pairs of ordered AST hashes and Decimal J0."""
    unique = {}
    for hashes, j in rows:
        if hashes in unique and unique[hashes] != j:
            raise ValueError("Inconsistent J0 for duplicate AST")
        unique[hashes] = j
    ordered = sorted(unique, key=lambda hashes: (unique[hashes], hashes))
    if len(ordered) <= 10:
        return ordered
    cutoff = unique[ordered[9]]
    return [h for h in ordered[:15] if unique[h] <= cutoff]

def mean_rank(record):
    result = record["result"]
    return (Decimal(result["fitness_mean_J"]), Decimal(result["fitness_mean_delay_seconds"]),
            record["info"]["total_nodes"], *record["hashes"])

def elites(records):
    unique = {r["hashes"]: r for r in records if r["result"].get("scenarios")}
    return sorted(unique.values(), key=mean_rank)[:2]

def batch(a, pool, db, entries, partition, kind, *args):
    def member(entry, seed):
        identity = dict(entry["identity"], simulator_seed=seed, adaptive_member=True)
        key = a.sha_bytes(a.canon(identity).encode())
        task = dict(entry["task"], eval_key=key, simulator_seed=seed, adaptive_member=True)
        return dict(entry, key=key, identity=identity, task=task)
    zero, fresh, hits, retries, times, wall = a.run_eval_batch(
        pool, db, [member(e, 0) for e in entries], partition, kind, *args)
    selected = shortlist((tuple(e["hashes"]), Decimal(r["J_recalculated"])) for e,r in zip(entries,zero))
    entries_by_hash = {tuple(e["hashes"]): e for e in entries}
    extra, added, cached, retry2, times2, wall2 = a.run_eval_batch(pool, db,
        [member(entries_by_hash[h], s) for h in selected for s in (1,2)],
        partition, kind, *args)
    from collections import Counter
    extras = {h: extra[i*2:i*2+2] for i,h in enumerate(selected)}
    results = []
    for e,z in zip(entries,zero):
        result = dict(z, eval_key=e["key"])
        h = tuple(e["hashes"])
        if h in extras:
            group = [z,*extras[h]]
            result["scenarios"] = [
                dict(seed=r["simulator_seed"], J=r["J_recalculated"], delay=r["total_delay_seconds"],
                     location=r["initial_locations_sha256"], eval_key=r["eval_key"]) for r in group]
            if tuple(r["simulator_seed"] for r in group) != (0,1,2) or len({r["initial_locations_sha256"] for r in group}) != 3:
                raise RuntimeError("Scenario audit failed")
            result["fitness_mean_J"] = str(mean([r["J_recalculated"] for r in group]))
            result["fitness_mean_delay_seconds"] = str(mean([r["total_delay_seconds"] for r in group]))
            db.execute("DELETE FROM evaluations WHERE eval_key=?", (e["key"],))
        a.save_eval_result(db,e,result,"adaptive_pair")
        results.append(result)
    generation = args[0]["generation"]
    db.execute("CREATE TABLE IF NOT EXISTS adaptive_generation(generation INTEGER PRIMARY KEY, selected TEXT NOT NULL)")
    db.execute("INSERT OR REPLACE INTO adaptive_generation VALUES (?,?)", (generation,json.dumps(selected)))
    db.commit()
    return results, fresh+added, hits+cached, Counter(retries)+Counter(retry2), times+times2, wall+wall2

def replace(path, old, new):
    body = path.read_text(encoding="utf-8-sig")
    if body.count(old) != 1:
        raise RuntimeError(f"Snapshot anchor changed in {path.name}: {old}")
    path.write_text(body.replace(old,new), encoding="utf8")

def prepare(base, dest, workers, smoke):
    cfg = dict(read(base/"run_config.json"), run_id=dest.name, workers=workers,
               adaptive=True, simulator_seeds=[0,1,2], baseline_snapshot_sha256=sha(base/"snapshot.json"))
    if dest.exists():
        if read(dest/"run_config.json") != cfg:
            raise RuntimeError("Existing run configuration differs. Resume with the original worker count.")
        for name,digest in read(dest/"snapshot.json").items():
            if sha(dest/name) != digest:
                raise RuntimeError(f"Changed snapshot: {name}")
        return
    snapshot = read(base/"snapshot.json")
    control = read(base/"run_control_manifest.json")
    if read(base/"complete.json")["manifest_sha256"] != sha(base/"manifest.json"):
        raise RuntimeError("Invalid baseline completion")
    for name,digest in control["source_hashes"].items():
        if sha(SOURCE/name) != digest:
            raise RuntimeError(f"Pinned evaluator mismatch: {name}")
    stage = dest.with_suffix(".preparing")
    stage.mkdir(parents=True)
    for name,digest in snapshot.items():
        if sha(base/name) != digest:
            raise RuntimeError(f"Baseline snapshot mismatch: {name}")
        target = stage/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(base/name,target)
    for name,src in {"adaptive.py":Path(__file__), "scenario.py":OUT.parent/"f4_multi_scenario_fitness_r01/scenario.py"}.items():
        shutil.copyfile(src,stage/name)
    write(stage/"run_config.json",cfg)
    r = stage/"round_a_runner.py"
    p = stage/"run.py"
    replace(r,'    result=_E04.run_rollout(task)','    import adaptive\n    result=adaptive.rollout(sys.modules[__name__],task)')
    replace(r,'    by_key={x["key"]:x for x in entries}', '''    if source_kind == "train" and entries and not entries[0]["task"].get("adaptive_member"):
        import adaptive
        return adaptive.batch(sys.modules[__name__],pool,db,entries,partition,source_kind,
            progress_state,progress_sampler,ram_monitor,workers,run_wall_start,progress_rows,progress_path)
    by_key={x["key"]:x for x in entries}''')
    replace(r,'    for parent in ranked[:ELITISM]:','    from adaptive import elites\n    for parent in elites(ranked):')
    replace(r,'        gen_winner=min(records,key=rank_key)\n        if best is None or rank_key(gen_winner)<rank_key(best): best=gen_winner\n        summary,best= _population_metrics(records,generation,best)', '''        from adaptive import elites, mean_rank
        gen_winner=elites(records)[0]
        if best is None or mean_rank(gen_winner)<mean_rank(best): best=gen_winner
        summary,_= _population_metrics(records,generation,None)
        summary["best_so_far_J"]=str(min(Decimal(summary["best_J"]),Decimal(cp.get("best_J0",summary["best_J"]))))
        summary["best_mean_J"]=gen_winner["result"]["fitness_mean_J"]
        summary["best_so_far_mean_J"]=best["result"]["fitness_mean_J"]
        summary["scenario_requests"]=new+cache_hits''')
    for indent, suffix in [('            ','GENERATIONS,pairs'),('        ','generation+1,next_pairs')]:
        anchor=f'{indent}cp=make_checkpoint(run_id,feature_set,gp_seed,{suffix},rng,best,config_hash)'
        replace(r,anchor,anchor+f'\n{indent}cp["best_J0"]=summary["best_so_far_J"]')
    replace(r,'    return min(candidates.values(),key=rank_key),len(candidates)',
            '    from adaptive import mean_rank\n    eligible=[r for r in candidates.values() if r["result"].get("scenarios")]\n    return min(eligible,key=mean_rank),len(candidates)')
    replace(r,'MAX_LOCAL_BYTES = 20 * 1024 * 1024','MAX_LOCAL_BYTES = 100 * 1024 * 1024')
    replace(p,'    ranked=sorted(candidates.values(),key=a.rank_key)[:5]',
            '    from adaptive import mean_rank\n    ranked=sorted((r for r in candidates.values() if r["result"].get("scenarios")),key=mean_rank)[:5]')
    replace(p,'"train_J":str(rec["J"]),','"train_J":result["fitness_mean_J"],"J0":str(rec["J"]),"scenarios":result["scenarios"],')
    replace(p,'"train_J":str(champ["J"]),','"train_J":champ["result"]["fitness_mean_J"],"J0":str(champ["J"]),"scenarios":champ["result"]["scenarios"],')
    replace(p,'    if x.workers != 12: raise ValueError("workers must be exactly 12")','    if not 1 <= x.workers <= 16: raise ValueError("workers must be between 1 and 16")')
    replace(p,'a.MAX_WORKERS_ACTUAL=12;', 'a.MAX_WORKERS_ACTUAL=settings["workers"];')
    replace(p,'"cache_hits":a.MAX_TRAIN_POSITIONS-int(calls[1] or 0)', '"cache_hits":sum(int(x["scenario_requests"]) for x in stats)-int(calls[1] or 0)')
    replace(p,'"stage":"TOTAL","requests":a.MAX_TRAIN_POSITIONS,','"stage":"TOTAL","requests":sum(int(x["scenario_requests"]) for x in stats),')
    replace(p,'        p["gp"]["run_fitness"]=f"minimize Train75% J = total_distance_km / {a.DISTANCE_DIVISOR} + total_tardiness_seconds * 10000 / 3600"',
              '        p["gp"]["run_fitness"]="Tournament J0; elite and champion Mean J over seeds 0, 1, 2 among shortlisted pairs"')
    for old,new in [('(J, delay seconds, total nodes, S hash, R hash)','(Mean J, mean delay seconds, total nodes, S hash, R hash)'),
                    ('(J, total delay seconds, total nodes, S hash, R hash)','(Mean J, mean delay seconds, total nodes, S hash, R hash)')]:
        body=p.read_text(encoding="utf8")
        p.write_text(body.replace(old,new),encoding="utf8")
    if smoke:
        replace(p,'    a.GENERATIONS=10;', '    a.GENERATIONS=2;')
        replace(r,'POPULATION = 100','POPULATION = 16')
        replace(r,'if len(pairs)!=POPULATION:','if len(pairs)<POPULATION:')
        replace(r,'    return pairs,rng,rows','    return pairs[:POPULATION],rng,rows')
        replace(p,'if len(p1)!=100 or h1!=h2:', 'if len(p1)!=a.POPULATION or h1!=h2:')
    write(stage/"snapshot.json",{name:sha(stage/name) for name in (*snapshot,"adaptive.py","scenario.py")})
    stage.rename(dest)

def export(d):
    import round_a_runner as a
    out = Path(sys.argv[3])
    out.mkdir(parents=True,exist_ok=True)
    if sha(d/"manifest.json") != read(d/"complete.json")["manifest_sha256"]:
        raise RuntimeError("Invalid train completion")
    with sqlite3.connect(d/"ledger.sqlite") as db:
        selections = {g:{tuple(h) for h in json.loads(v)} for g,v in db.execute("SELECT * FROM adaptive_generation")}
        rows = []
        results = {}
        for g,p,k,ph in db.execute("SELECT generation,position,eval_key,pair_hash FROM positions ORDER BY generation,position"):
            r = results[k] if k in results else a.fetch_eval(db,k)
            results[k] = r
            hs,hr = r["tree_hashes_ordered"]
            selected = (hs,hr) in selections[g]
            s = r.get("scenarios",[]) if selected else []
            rows.append(dict(generation=g,position=p,pair_hash=ph,hash_s=hs,hash_r=hr,J0=r["J_recalculated"],
                shortlisted=selected,J1=s[1]["J"] if s else "",J2=s[2]["J"] if s else "",
                mean_J=r["fitness_mean_J"] if selected else ""))
        for g,selected in selections.items():
            expected = shortlist(((r["hash_s"],r["hash_r"]),Decimal(r["J0"])) for r in rows if r["generation"]==g)
            if selected != set(expected):
                raise RuntimeError("Shortlist audit failed")
        if any(mean([r["J0"],r["J1"],r["J2"]]) != Decimal(r["mean_J"]) for r in rows if r["shortlisted"]):
            raise RuntimeError("Mean audit failed")
        calls=dict(db.execute("SELECT status,COUNT(*) FROM rollout_calls GROUP BY status"))
        members = []
        for (key,) in db.execute("SELECT eval_key FROM evaluations WHERE source_kind='train' ORDER BY eval_key"):
            r=a.fetch_eval(db,key)
            members.append(dict(eval_key=key,simulator_seed=r["simulator_seed"],hash_s=r["tree_hashes_ordered"][0],
                hash_r=r["tree_hashes_ordered"][1],J=r["J_recalculated"],audit=r["audit_status"],
                orders_sha256=r["orders_sha256"],initial_locations_sha256=r["initial_locations_sha256"]))
    a.write_csv(out/"population.csv",rows,list(rows[0]))
    with sqlite3.connect(d/"ledger.sqlite") as db:
        trees = [dict(role=role,hash=tree_hash,ast=a.blob_json(blob))
                 for role,tree_hash,blob in db.execute(
                     "SELECT role,tree_hash,data_z FROM active_trees ORDER BY role,tree_hash")]
    write(out/"population_asts.json",trees)
    with (d/"generation_stats.csv").open(encoding="utf-8-sig",newline="") as f:
        convergence = [dict(generation=r["generation"],best_J0=r["best_J"],
                           best_so_far_J0=r["best_so_far_J"],best_mean_J=r["best_mean_J"],
                           best_so_far_mean_J=r["best_so_far_mean_J"]) for r in csv.DictReader(f)]
    a.write_csv(out/"convergence.csv",convergence,list(convergence[0]))
    if len(members)!=calls.get("PASS",0) or any(r["audit"]!="PASS" for r in members):
        raise RuntimeError("Physical scenario accounting mismatch")
    a.write_csv(out/"scenario_rollouts.csv",members,list(members[0]))
    for n in ("run_config.json","protocol.json","snapshot.json","manifest.json","complete.json","winner_asts.json",
              "top5_pairs.json","generation_stats.csv","performance_summary.json","performance.csv","accounting.csv","audit_summary.json","selection_lock.json"):
        if (d/n).is_file():
            shutil.copyfile(d/n,out/n)
    write(out/"adaptive_audit.json",dict(status="PASS",positions=len(rows),calls=calls,
          shortlist_sizes={g:len(s) for g,s in selections.items()}))

def run_case(instance, seed, workers, smoke=False):
    import msvcrt
    name=f"F4_DMC_MIXW_D24_I{instance:02d}_seed{seed}_M10"
    base=BASE/name
    dest=RUNS/(name+("_smoke" if smoke else "_adaptive"))
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.with_suffix(".lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        prepare(base,dest,workers,smoke)
        env=dict(os.environ,GP_DPDP_SOURCE_ROOT=str(SOURCE),GP_DPDP_DATA_ROOT=str(DATA),
                 GP_DPDP_WORKSPACE_ROOT=str(WS), GP_DPDP_TEST25_CAMPAIGN=str(dest.parent))
        args=["--workers",str(workers)]
        with (dest/"execution.log").open("a",encoding="utf8") as log:
            def call(*command):
                print(dest.name,*command,flush=True)
                subprocess.run([sys.executable,"-B","-u",*command],cwd=dest,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
            if not (dest/"complete.json").is_file():
                if not (dest/"preflight_checks.json").is_file():
                    call("run.py","--mode","preflight-only",*args)
                with sqlite3.connect(dest/"ledger.sqlite") as db:
                    started=db.execute("SELECT 1 FROM runs LIMIT 1").fetchone()
                call("run.py","--mode","resume" if started else "train",*args)
            out=OUT/"runs"/dest.name if not smoke else dest/"evidence"
            call("adaptive.py","export",str(dest),str(out))
            if not smoke and not (out/"test25.json").is_file():
                scorer=OUT/"score_test25.py"
                raw=subprocess.check_output([sys.executable,"-B",scorer,dest.name],cwd=dest,env=env,text=True)
                write(out/"test25.json",json.loads(raw.splitlines()[-1]))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("run","resume","all","status","summarize","smoke"))
    p.add_argument("--instance",type=int,choices=(3,10))
    p.add_argument("--seed",type=int,choices=range(42,47))
    p.add_argument("--workers",type=int,choices=range(1,17))
    x=p.parse_args()
    if x.mode in ("run","smoke") and (x.instance is None or x.seed is None):
        p.error("run and smoke require --instance and --seed; use all for the matrix")
    if x.mode=="status":
        for d in sorted(RUNS.glob("*_adaptive")):
            progress=d/"progress.csv"
            tail=progress.read_text().splitlines()[-1] if progress.exists() else "waiting for progress"
            log=d/"execution.log"
            last=log.read_text(encoding="utf8",errors="replace").splitlines()[-1] if log.exists() and log.stat().st_size else ""
            print(d.name,"TRAIN PASS" if (d/"complete.json").exists() else tail,last)
        return
    if x.mode=="summarize":
        from summarize import summarize
        summarize(OUT)
        return
    for i in ([x.instance] if x.instance else (3,10)):
        for s in ([x.seed] if x.seed else range(42,47)):
            suffix="_smoke" if x.mode=="smoke" else "_adaptive"
            cfg=RUNS/f"F4_DMC_MIXW_D24_I{i:02d}_seed{s}_M10{suffix}/run_config.json"
            workers=x.workers or (read(cfg)["workers"] if cfg.exists() else 12)
            run_case(i,s,workers,x.mode=="smoke")

if __name__=="__main__":
    if sys.argv[1:2]==["export"]:
        export(Path(sys.argv[2]))
    else:
        main()



