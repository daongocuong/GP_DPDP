# F4 Adaptive Multi-scenario Evaluation

The experiment uses the F4 M10 r04 snapshot and the native simulator seed adapter from commit `7b7b94d`.
For each generation, evaluate the entire population on seed 0. Rank unique ordered S/R pairs by J0 and then by S/R hashes. Include ties at tenth place up to 15 pairs. Run seeds 1 and 2 only for that shortlist. The original F4 tournament key still starts with J0. Elite and run champion ranks start with Mean J, followed by mean delay, node count and hashes. Test25 uses seed 0 and the frozen champion.

## Windows commands

Run from the GP_DPDP checkout. The runner expects the existing r04 snapshots, evaluator export, benchmark and Python 3.13 environment under the parent workspace.

```powershell
Set-Location D:\LA\GP_DPDP
$py = 'D:\LA\environments\gp_dpdp\Scripts\python.exe'
$study = '.\research\results\f4_adaptive_multi_scenario\adaptive.py'
& $py -B -u $study run --instance 3 --seed 42 --workers 8
& $py -B -u $study all --workers 8
& $py -B $study status
& $py -B -u $study resume --instance 3 --seed 42
& $py -B -u $study resume
& $py -B $study summarize
```

Use one training command at a time to avoid competing for CPU and RAM. Use 1–16 workers for new runs. Resume uses each run's saved worker count when the flag is omitted. The CLI runs in the terminal independently of Codex. For background execution, launch from the workspace:

```powershell
Start-Process $py -WindowStyle Hidden -ArgumentList '-B','-u',$study,'all','--workers','8' -WorkingDirectory 'D:\LA\GP_DPDP' -RedirectStandardOutput 'D:\LA\adaptive.stdout.log' -RedirectStandardError 'D:\LA\adaptive.stderr.log'
```

Per-run logs, checkpoints and SQLite ledgers live under `D:\LA\experiments\training\f4_adaptive_multi_scenario`. Exported train and Test25 results go to `runs/`. The generation CSV separates seed-0 population convergence from the shortlist Mean J. Use paired Test25 J for the cross-method comparison. The 1.5× wall time target is measured after training and depends on cache reuse and worker count.

## Verification

I03, GP seed 42, population 16, G0–G1 and four native workers. The smoke run audited 32 population positions and 61 successful physical train rollouts, reused 11 scenario requests and shortlisted ten unique pairs per generation. Each selected pair had three distinct starting-location hashes and the same Train75 payload. The frozen champion was scored once on Test25 after the train audit. See `verification/` for the evidence. The inherited runner may print the production G0–G9 label in smoke messages. The smoke evidence records two generations.

No production runs were launched.
