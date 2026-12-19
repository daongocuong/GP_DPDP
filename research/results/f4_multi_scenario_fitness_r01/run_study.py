import json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
WS = OUT.parents[3]
BASE = WS / 'experiments/training/F4-DepthMatchedCross-MixedMut-D2-4_I1-I16_M10_r04'
RUNS = WS / 'experiments/training/f4_multi_scenario_fitness_r01'
SOURCE = WS / 'reports/benchmarks/new10_windows_release/work/source'
DATA = WS / 'datasets/huawei-xingtian/benchmark'

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def put(p, data):
    temp = p.with_suffix('.tmp')
    temp.write_text(json.dumps(data, indent=2), encoding='utf8')
    temp.replace(p)

def patch(p, old, new):
    text = p.read_text(encoding='utf-8-sig')
    if text.count(old) != 1:
        raise ValueError((p, old))
    p.write_text(text.replace(old, new), encoding='utf8')

def prepare(base):
    import hashlib
    def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
    snapshot = read(base/'snapshot.json')
    for name, digest in snapshot.items():
        if sha(base/name) != digest:
            raise ValueError(name)
    dest = RUNS/base.name
    if dest.exists():
        for name, digest in read(dest/'snapshot.json').items():
            if sha(dest/name) != digest:
                raise ValueError(name)
        if sha(dest/'scenario.py') != sha(OUT/'scenario.py'):
            raise ValueError('Scenario implementation differs from prepared copy')
        return dest
    stage = dest.with_suffix('.preparing')
    stage.mkdir(parents=True)
    for name in snapshot:
        target = stage/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(base/name, target)
    shutil.copyfile(OUT/'scenario.py', stage/'scenario.py')
    config = read(stage/'run_config.json')
    config.update(simulator_seeds=[0,1,2], fitness='arithmetic mean of Train75 J', baseline_snapshot_sha256=sha(base/'snapshot.json'))
    put(stage/'run_config.json', config)
    r = stage/'round_a_runner.py'
    patch(r, '    result=_E04.run_rollout(task)', '    import scenario\n    result=scenario.rollout(sys.modules[__name__], task)')
    patch(r, '    j=decimal(result["J_recalculated"])', '    j=decimal(result.get("fitness_mean_J", result["J_recalculated"]))')
    patch(r, '    delay=decimal(result["total_delay_seconds"])', '    delay=decimal(result.get("fitness_mean_delay_seconds", result["total_delay_seconds"]))')
    patch(r, '    by_key={x["key"]:x for x in entries}', '''    if source_kind == "train" and entries and not entries[0]["task"].get("scenario_member"):
        import scenario
        return scenario.batch(sys.modules[__name__], pool, db, entries, partition,
            source_kind, progress_state, progress_sampler, ram_monitor, workers,
            run_wall_start, progress_rows, progress_path)
    by_key={x["key"]:x for x in entries}''')
    patch(r, 'MAX_LOCAL_BYTES = 20 * 1024 * 1024', 'MAX_LOCAL_BYTES = 100 * 1024 * 1024')
    p = stage/'run.py'
    patch(p, '    a.registered_protocol=protocol', '''    def scenario_protocol(*args, **kwargs):
        p=protocol(*args, **kwargs)
        p["simulator"]["training_seeds"]=[0,1,2]
        p["gp"]["run_fitness"]="Arithmetic mean of Train75 J over seeds 0, 1, 2"
        p["selection_for_run"]["rank"]="(Mean J, mean delay seconds, total nodes, S hash, R hash)"
        return p
    a.registered_protocol=scenario_protocol''')
    patch(p, 'a.MAX_TRAIN_POSITIONS-int(calls[1] or 0)', '3*a.MAX_TRAIN_POSITIONS-int(calls[1] or 0)')
    patch(p, '"stage":"TOTAL","requests":a.MAX_TRAIN_POSITIONS', '"stage":"TOTAL","requests":3*a.MAX_TRAIN_POSITIONS')
    patch(p, '    integrity=db.execute("PRAGMA integrity_check").fetchone()[0]', '    integrity=db.execute("PRAGMA integrity_check").fetchone()[0]') if False else None
    put(stage/'snapshot.json', {name: sha(stage/name) for name in (*snapshot,'scenario.py')})
    stage.rename(dest)
    return dest

def main():
    import msvcrt
    RUNS.mkdir(parents=True, exist_ok=True)
    with (RUNS/'campaign.lock').open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        campaign()

def campaign():
    env = dict(os.environ, GP_DPDP_SOURCE_ROOT=str(SOURCE), GP_DPDP_DATA_ROOT=str(DATA), GP_DPDP_WORKSPACE_ROOT=str(WS))
    for instance in (3,10):
        for seed in range(42,47):
            base = BASE/f'F4_DMC_MIXW_D24_I{instance:02d}_seed{seed}_M10'
            d = prepare(base)
            def call(script, *args):
                subprocess.run([sys.executable,'-B','-u',script,*args],cwd=d,env=env,check=True)
            if seed==42 and not (d/'smoke.json').exists():
                call(d/'scenario.py','smoke',str(base))
            if not (d/'complete.json').exists():
                if not (d/'preflight_checks.json').exists():
                    call(d/'run.py','--mode','preflight-only')
                with sqlite3.connect(d/'ledger.sqlite') as db:
                    started = db.execute('SELECT 1 FROM runs LIMIT 1').fetchone()
                call(d/'run.py','--mode','resume' if started else 'train')
            call(d/'scenario.py','export',str(base),str(OUT/'runs'/d.name))
            print(f'{d.name} PASS', flush=True)

if __name__ == '__main__':
    main()

