"""Run the paired F4 routing-terminal ablation from verified r04 snapshots."""
import csv
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
REPO = OUT.parents[2]
WORKSPACE = REPO.parent
sys.path.insert(0, str(REPO / "scripts"))
import resume_f4_depthmatched_i1_i16 as batch

BASE = batch.ROOT.with_name("F4-DepthMatchedCross-MixedMut-D2-4_I1-I16_M10_r04")
RUNS = WORKSPACE / "experiments/training/f4_routing_feature_ablation_r01"
INSTANCES = (3, 6, 9, 10)
SEEDS = range(42, 47)
R7 = (
    "delta_tardiness_seconds", "delta_distance_km", "remaining_work_slots",
    "finish_extension_slots", "new_order_slack_seconds", "min_residual_capacity",
    "assigned_unfinished_order_count",
)
SLACK = "min_old_slack_slots"


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected one snapshot anchor: {old}")
    return text.replace(old, new, 1)


def prepare(base, arm):
    snapshot = batch.verify_snapshot(base)
    config = batch.read(base / "run_config.json")
    schema = R7 + ((SLACK,) if arm == "R8" else ())
    config = dict(config, run_id=f"{base.name}_{arm}", routing_ablation=arm, routing_schema=schema,
                  baseline_snapshot_sha256=batch.sha(base / "snapshot.json"))
    dest = RUNS / config["run_id"]
    if dest.exists():
        batch.verify_snapshot(dest)
        if batch.read(dest / "run_config.json") != json.loads(json.dumps(config)):
            raise ValueError(f"Prepared config differs: {dest}")
        return dest
    staging = dest.with_suffix(".preparing")
    staging.mkdir(parents=True)
    for relative in snapshot:
        target = staging / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(base / relative, target)
    core = staging / "gp2t_core.py"
    core.write_text(replace_once(core.read_text(encoding="utf-8"),
        '    elif feature_set == "F4":\n        names += list(PRIVATE[role][:8])',
        f'    elif feature_set == "F4":\n        if role == "R":\n            return {schema!r}\n        names += list(PRIVATE[role][:8])'), encoding="utf-8")
    speed = staging / "speed.py"
    text = replace_once(speed.read_text(encoding="utf-8"), "R=core.schema_for('F4','R')",
                        "R=core.schema_for('F4','R')\nR13=core.COMMON[:5]+core.R_NAMES[:8]")
    text = replace_once(text, "            rr=dict(zip(R,vals))",
                        "            all_r=dict(zip(R13,vals,strict=True))\n"
                        "            all_r['min_old_slack_slots']=raw[S.index('min_old_slack_slots')]\n"
                        "            rr={name:all_r[name] for name in R}")
    speed.write_text(text, encoding="utf-8")
    entry = staging / "run.py"
    text = replace_once(entry.read_text(encoding="utf-8"),
        '"F4_R_schema":rF.get("R")==tF.get("R"),',
        '"F4_R_schema":tF.get("R")==cfg()[0]["routing_schema"],')
    entry.write_text(text, encoding="utf-8")
    tests = staging / "test_gp2t_features.py"
    text = replace_once(tests.read_text(encoding="utf-8"),
        '        assert core.schema_for("F4", "R")[-6:] == core.R_NAMES[2:8]',
        f'        assert core.schema_for("F4", "R") == {schema!r}\n'
        '        stats = core._old_order_statistics((("old", 5000),),\n'
        '            {"latest": {"old": 4000}}, {"latest": {"old": 6200}})\n'
        '        assert stats["min_old_slack_slots"] == -2\n'
        '        assert core.scale_features({"min_old_slack_slots": -2},\n'
        '            "R", "F4", 15)["min_old_slack_slots"] == -2')
    tests.write_text(text, encoding="utf-8")
    batch.write(staging / "run_config.json", config)
    batch.write(staging / "snapshot.json", {name: batch.sha(staging / name) for name in snapshot})
    staging.rename(dest)
    return dest


def cases():
    for instance in INSTANCES:
        for seed in SEEDS:
            origin = BASE / f"F4_DMC_MIXW_D24_I{instance:02d}_seed{seed}_M10"
            batch.verify_snapshot(origin)
            if not batch.completed(origin):
                raise ValueError(f"Missing audited R13 completion: {origin}")
            control = batch.read(origin / "run_control_manifest.json")
            for name, sha in control["source_hashes"].items():
                if batch.sha(batch.SOURCE / name) != sha:
                    raise ValueError(f"Evaluator source differs: {name}")
            yield "R13", origin
            yield "R7", prepare(origin, "R7")
            yield "R8", prepare(origin, "R8")


def train(directory):
    if batch.completed(directory):
        return
    preflight = directory / "preflight_checks.json"
    if not preflight.exists() or batch.read(preflight)["status"] != "PASS":
        batch.invoke(directory, "preflight-only")
    with sqlite3.connect(directory / "ledger.sqlite") as db:
        started = db.execute("SELECT 1 FROM runs LIMIT 1").fetchone()
    batch.invoke(directory, "resume" if started else "train")


def measure(arm, directory):
    evidence = OUT / "runs" / arm / directory.name
    evidence.mkdir(parents=True, exist_ok=True)
    for name in (
        "run_config.json", "snapshot.json", "protocol.json", "run_control_manifest.json",
        "manifest.json", "complete.json", "preflight_checks.json", "winner_asts.json",
        "champions.csv", "feature_usage.csv", "candidate_feature_stats.csv", "initialization.csv",
        "tree_complexity.csv", "generation_stats.csv", "genetic_operator_stats.csv",
        "performance_summary.json", "accounting.csv", "audit_summary.json",
    ):
        source = directory / name
        if source.is_file():
            shutil.copyfile(source, evidence / name)
    result = evidence / "test25.json"
    if not result.exists():
        raw = subprocess.check_output(
            [sys.executable, "-B", REPO / "scripts/score_f4_depthmatched_test25.py", directory.name],
            env={**os.environ, "GP_DPDP_TEST25_CAMPAIGN": str(directory.parent)}, text=True)
        batch.write(result, json.loads(raw.splitlines()[-1]))


def main():
    for arm, directory in cases():
        if arm != "R13":
            train(directory)
        measure(arm, directory)
        print(f"{arm} {directory.name}: audited Train75 and Test25 saved", flush=True)


if __name__ == "__main__":
    main()
