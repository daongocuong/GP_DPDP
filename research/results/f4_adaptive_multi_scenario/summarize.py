"""Build paired summaries from completed adaptive and archived runs."""
import csv
import json
import statistics
import zipfile
from pathlib import Path

def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def table(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def summarize(out):
    from adaptive import BASE
    rows=[]
    extension=out/"r04_test25_extension.json"
    extension_scores={r["run_id"]:r for r in load(extension)} if extension.exists() else {}
    archive_path=out.parent/"f4_routing_feature_ablation/evidence.zip"
    with zipfile.ZipFile(archive_path) as archive:
        archived={n:json.loads(archive.read(n).decode("utf-8-sig")) for n in archive.namelist()
                  if n.endswith(("/test25.json","/comparison.json")) and n.startswith(("runs/R13/","vnsme/"))}
    for d in sorted((out/"runs").glob("*_adaptive")):
        if not (d/"test25.json").is_file() or not (d/"adaptive_audit.json").is_file():
            continue
        cfg=load(d/"run_config.json")
        name=d.name.removesuffix("_adaptive")
        winner=load(d/"winner_asts.json")["winner"]
        test=load(d/"test25.json")
        perf=load(d/"performance_summary.json")
        counts=load(d/"adaptive_audit.json")["calls"]
        row=dict(instance=cfg["instance"],seed=cfg["gp_seed"],train_J0=winner["J0"],train_mean_J=winner["train_J"],
                 test_J=float(test["J"]),late_orders=test["late_original_orders"],delay_seconds=test["delay_seconds"],
                 distance_km=test["distance_km"],zero_delay=int(float(test["delay_seconds"])==0),
                 wall_seconds=perf["wall_seconds"],peak_ram_mb=perf["peak_ram"]["peak_process_tree_ram_mb"],
                 actual_rollouts=sum(counts.values()))
        paths={"f4":out.parent/"f4_routing_feature_ablation/runs/R13"/name,
               "full":out.parent/"f4_multi_scenario_fitness_r01/runs"/name}
        for key,folder in paths.items():
            row.update({f"{key}_test_J":"",f"{key}_train_J0":"",f"{key}_delta_J":"",
                        f"{key}_time_ratio":"",f"{key}_rollout_ratio":""})
            test_path=folder/"test25.json"
            ref=load(test_path) if test_path.exists() else archived.get(f"runs/R13/{name}/test25.json") if key=="f4" else None
            if key=="f4" and ref is None:
                ref=extension_scores.get(name)
            if ref is None:
                continue
            if (ref["orders_sha256"],ref["initial_locations_sha256"]) != (test["orders_sha256"],test["initial_locations_sha256"]):
                continue
            origin=BASE/name if key=="f4" else folder
            refwinner=load(origin/"winner_asts.json")["winner"]
            if ref.get("tree_hashes_ordered",[ref.get("hash_s"),ref.get("hash_r")]) != [refwinner["hash_s"],refwinner["hash_r"]]:
                raise ValueError(f"Champion mismatch {folder}")
            if key=="f4":
                row.update(f4_campaign=BASE.name,f4_run_id=name,
                           f4_late_orders=ref["late_original_orders"],f4_delay_seconds=ref["delay_seconds"],
                           f4_distance_km=ref["distance_km"],f4_zero_delay=int(float(ref["delay_seconds"])==0),
                           f4_wall_seconds=load(origin/"performance_summary.json")["wall_seconds"],
                           f4_actual_rollouts=load(origin/"audit_summary.json")["physical_attempts"],
                           f4_workers=load(origin/"performance_summary.json")["workers_requested"],
                           adaptive_workers=perf["workers_requested"])
            row[f"{key}_test_J"]=float(ref.get("J",ref.get("J_recalculated")))
            row[f"{key}_train_J0"]=refwinner["train_J"] if key=="f4" else load(folder/"top5_scenarios.json")[0]["scenarios"][0]["J"]
            row[f"{key}_delta_J"]=row["test_J"]-row[f"{key}_test_J"]
            row[f"{key}_time_ratio"]=row["wall_seconds"]/load(origin/"performance_summary.json")["wall_seconds"]
            ref_audit=load(origin/"audit_summary.json")
            row[f"{key}_rollout_ratio"]=row["actual_rollouts"]/ref_audit["physical_attempts"]
        row.update(vnsme_test_J="",vnsme_delta_J="")
        vnsme_key=f"vnsme/I{cfg['instance']:02d}/test25/comparison.json"
        for ref in [archived[vnsme_key]] if vnsme_key in archived else []:
            if (ref["partition"],ref["orders_sha256"],ref["initial_locations_sha256"]) == ("test25",test["orders_sha256"],test["initial_locations_sha256"]):
                row.update(vnsme_test_J=float(ref["J"]),vnsme_delta_J=row["test_J"]-float(ref["J"]))
        rows.append(row)
    if not rows:
        raise SystemExit("No completed Train/Test pairs.")
    table(out/"paired_results.csv",rows)
    report=["# Adaptive F4 results",f"Completed Train/Test pairs: {len(rows)}/25","","F4 = r04 depth-matched crossover + mixed mutation. See [baseline audit](BASELINE_AUDIT.md) for paired costs and historical M10.",""]
    for i in sorted({r["instance"] for r in rows}):
        group=[r for r in rows if r["instance"]==i]
        report.extend([f"## I{i:02d}","", "| Metric | Mean | Median | Sample SD | Worst |","|---|---:|---:|---:|---:|"])
        for field in ("train_J0","train_mean_J","test_J","f4_train_J0","full_train_J0","f4_test_J","full_test_J","vnsme_test_J"):
            values=[float(r[field]) for r in group if r[field]!=""]
            if values:
                sd=f"{statistics.stdev(values):.4f}" if len(values)>1 else "n/a"
                report.append(f"| {field} | {statistics.mean(values):.4f} | {statistics.median(values):.4f} | {sd} | {max(values):.4f} |")
        report.extend(["",f"Zero delay: {sum(r['zero_delay'] for r in group)}/{len(group)}.",""])
        for key in ("f4","full","vnsme"):
            values=[r[f"{key}_delta_J"] for r in group if r[f"{key}_delta_J"]!=""]
            report.append(f"- {key}: {sum(v<0 for v in values)} improved, {sum(v>0 for v in values)} worse, {sum(v==0 for v in values)} tied, {len(values)} matched.")
        if any(r["f4_time_ratio"]!="" for r in group):
            matched=[r for r in group if r["f4_time_ratio"]!=""]
            report.append(f"- Within 1.5× F4 wall time: {sum(r['f4_time_ratio']<=1.5 for r in matched)}/{len(matched)}.")
        report.extend(["","Seeds with the lowest available F4 Test J that Adaptive worsens (and any other regressions):",""])
        for r in sorted((r for r in group if r["f4_delta_J"]!="" and r["f4_delta_J"]>0),key=lambda r:r["f4_test_J"]):
            report.append(f"- Seed {r['seed']}: F4 Test J {r['f4_test_J']:.4f}, Adaptive {r['test_J']:.4f}, delta {r['f4_delta_J']:+.4f}. Adaptive: {r['late_orders']} late, {r['delay_seconds']} s, {r['distance_km']} km.")
        report.append("")
    (out/"RESULTS.md").write_text("\n".join(report),encoding="utf8")


