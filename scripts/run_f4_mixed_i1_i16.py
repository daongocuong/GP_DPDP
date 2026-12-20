"""Prepare, run, resume and score the F4 mixed mutation campaign."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import resume_f4_depthmatched_i1_i16 as batch

TEMPLATE_ROOT = batch.ROOT
ROOT = TEMPLATE_ROOT.with_name("F4-DepthMatchedCross-MixedMut-D2-4_I1-I16_M10_r04")
RATES = (.10,)
OPERATOR = Path(__file__).with_name("f4_mixed_operator.py")


def prepare():
    matrix_path = ROOT / "matrix.json"
    if matrix_path.exists():
        return
    ROOT.mkdir(exist_ok=True)
    matrix = []
    for old in batch.read(TEMPLATE_ROOT / "matrix.json"):
        if old["mutation"] not in RATES:
            continue
        run_id = old["run_id"].replace("F4_DMD24_", "F4_DMC_MIXW_D24_", 1)
        source = TEMPLATE_ROOT / old["run_id"]
        checksums = batch.verify_snapshot(source)
        directory = ROOT / run_id
        config = dict(old, run_id=run_id, crossover_operator="depth_matched_subtree",
                      crossover_probability=.80, mutation_operator="mixed",
                      mutation_mix={"feature": .30, "constant": .20, "subtree": .50},
                      subtree_mutation_operator="standard_subtree",
                      mutation_unavailable_policy="renormalize", crossover_attempts=10,
                      crossover_reject_identical=True)
        if directory.exists():
            batch.verify_snapshot(directory)
            if batch.read(directory / "run_config.json") != config:
                raise RuntimeError(f"Configuration mismatch: {directory}")
        else:
            staging = directory.with_suffix(".preparing")
            staging.mkdir()
            for name in checksums:
                target = staging / name
                target.parent.mkdir(exist_ok=True)
                shutil.copyfile(source / name, target)
            operators = staging / "f4_depthmatched_operator.py"
            original = operators.read_text().split("\ndef mutate(", 1)[0]
            operators.write_text(original + "\n\n" + OPERATOR.read_text(), encoding="utf-8")
            runner = staging / "round_a_runner.py"
            code = runner.read_text(encoding="utf-8-sig").replace(
                "gp.crossover(rng,child[role]", "depthmatched.crossover(gp,rng,child[role]"
            ).replace(
                '"mutation":depthmatched.MUTATION_DESCRIPTION,',
                '"mutation":depthmatched.MUTATION_DESCRIPTION,"crossover":depthmatched.CROSSOVER_DESCRIPTION,'
            ).replace(
                'ops.append("mutation:"+role_name)',
                'ops.append("mutation:"+role_name+":"+gpstats["kind"])'
            )
            code = code.replace('"rejected_nodes","fallback"', '"rejected_nodes","rejected_identical","fallback"')
            code = code.replace(
                '            if gpstats.get("changed",0):\n                child[role]=crossed',
                '            stat["rejected_identical"]+=gpstats.get("rejected_identical",0)\n'
                '            if gpstats.get("changed",0):\n                child[role]=crossed'
            )
            runner.write_text(code, encoding="utf-8")
            control = staging / "run.py"
            code = control.read_text(encoding="utf-8-sig").replace(
                "Crossover 0.80, Depth-matched mutation",
                "Depth-matched crossover 0.80, mixed mutation"
            )
            control.write_text(code, encoding="utf-8")
            batch.write(staging / "run_config.json", config)
            batch.write(staging / "snapshot.json", {name: batch.sha(staging / name) for name in checksums})
            staging.rename(directory)
        matrix.append(config)
    if len(matrix) != 80:
        raise RuntimeError("Expected 80 I1-I16 configurations")
    temporary = matrix_path.with_suffix(".tmp")
    batch.write(temporary, matrix)
    temporary.replace(matrix_path)


def main():
    prepare()
    batch.ROOT = ROOT
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode != "test25":
        batch.main(rates=RATES, instance_pause_seconds=180)
    if mode == "test25" or (mode == "run" and len(sys.argv) == 2):
        subprocess.run([sys.executable, "-B", Path(__file__).with_name("score_f4_depthmatched_test25.py")],
                       env={**os.environ, "GP_DPDP_TEST25_CAMPAIGN": str(ROOT)}, check=True)


if __name__ == "__main__":
    main()
