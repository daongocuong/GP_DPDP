"""Run ten isolated GP-E4 experiments using the archived F4 r04 snapshots."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TRAIN = Path(r"D:\LA\experiments\training")
BASE = TRAIN / "F4-DepthMatchedCross-MixedMut-D2-4_I1-I16_M10_r04"
RUNS = TRAIN / "F4-GP-E4_I03-I10_M10_r01"
PIN = HERE.parent / "f4_e4_generalization" / "pinned_e4"
SCORE = HERE.parent / "f4_adaptive_multi_scenario" / "score_test25.py"
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
import resume_f4_depthmatched_i1_i16 as batch


def prepare(source, target):
    snapshot = batch.verify_snapshot(source)
    expected = batch.read(PIN / "PINNED_E4.json")
    for name in ("selection.py", "native/f4batch.cpp", "native/segments.inc", "native/setup.py"):
        if batch.sha(PIN / name) != expected["files"][name]:
            raise RuntimeError(f"E4 source hash mismatch: {name}")
    binary, = (PIN / "native").glob("deadline_batch.cp313-win_amd64.pyd")
    if target.exists():
        batch.verify_snapshot(target)
        if batch.sha(binary) != batch.sha(target / binary.name):
            raise RuntimeError(f"E4 binary changed: {target}")
        return

    with tempfile.TemporaryDirectory(dir=RUNS) as tmp:
        stage = Path(tmp) / target.name
        stage.mkdir()
        for name in snapshot:
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / name, dest)
        shutil.copyfile(PIN / "selection.py", stage / "e4_selection.py")
        shutil.copyfile(binary, stage / binary.name)
        runner = stage / "round_a_runner.py"
        code = runner.read_text(encoding="utf-8-sig")
        anchor = "\ndef worker_rollout(task):"
        if code.count(anchor) != 1:
            raise RuntimeError("Unexpected archived worker layout")
        code = code.replace(anchor, """
    from e4_selection import install
    global _E4_LOGS
    _, priorities, options = install(sys.modules[__name__], "E4")
    _E4_LOGS = priorities, options

def worker_rollout(task):
    try:
        return _worker_rollout(task)
    finally:
        for log in _E4_LOGS:
            log.clear()

def _worker_rollout(task):""")
        runner.write_text(code, encoding="utf-8")
        config_path = stage / "run_config.json"
        config = batch.read(config_path)
        config.update(run_id=target.name, dispatch_selection="E4",
                      e4_commit=expected["base_commit"],
                      e4_selector_sha256=batch.sha(stage / "e4_selection.py"),
                      e4_binary_sha256=batch.sha(stage / binary.name))
        batch.write(config_path, config)
        names = list(snapshot) + ["e4_selection.py", binary.name]
        batch.write(stage / "snapshot.json", {name: batch.sha(stage / name) for name in names})
        stage.rename(target)


def checkpoint_exists(target):
    ledger = target / "ledger.sqlite"
    if not ledger.exists():
        return False
    with sqlite3.connect(ledger.resolve().as_uri() + "?mode=ro", uri=True) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='runs'").fetchone():
            return False
        return bool(db.execute("SELECT 1 FROM runs LIMIT 1").fetchone())


def main():
    RUNS.mkdir(parents=True, exist_ok=True)
    for instance in (3, 10):
        for seed in range(42, 47):
            name = f"F4_DMC_MIXW_D24_I{instance:02d}_seed{seed}_M10"
            target = RUNS / (name + "_GP_E4")
            prepare(BASE / name, target)
            if not batch.completed(target):
                if not (target / "preflight_checks.json").exists():
                    batch.invoke(target, "preflight-only")
                batch.invoke(target, "resume" if checkpoint_exists(target) else "train")
            output = target / "test25.json"
            if not output.exists():
                raw = subprocess.check_output(
                    [sys.executable, "-B", "-c",
                     "import json,sys; sys.path.insert(0,sys.argv[1]); "
                     "from score_test25 import score; print(json.dumps(score(sys.argv[2])))",
                     str(SCORE.parent), target.name],
                    cwd=target, env={**os.environ, "GP_DPDP_TEST25_CAMPAIGN": str(RUNS)},
                    text=True,
                )
                result = json.loads(raw.splitlines()[-1])
                if result["audit"] != "PASS":
                    raise RuntimeError(f"Test25 audit failed: {target.name}")
                temporary = output.with_suffix(".tmp")
                batch.write(temporary, result)
                temporary.rename(output)
            print(f"PASS Train75/Test25: {target.name}", flush=True)


if __name__ == "__main__":
    main()


