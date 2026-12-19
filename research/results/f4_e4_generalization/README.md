# F4 E4 generalization runbook

This folder is prepared for a manual paired replay. It does not train GP. The 25 F4 r04 champions are in the campaign recorded by `preflight.json`; each is replayed once with original E0 selection and once with the E4 selector pinned to commit `a4262f0`.

The Top5 Test25 campaign used a different DMD24 AST for these run IDs, so those scores are not substituted for E0. E0 is replayed for each r04 champion. I06 has saved R13 results with matching champion and payload hashes; those provide an additional E0 parity check.

## Run

Open PowerShell at `D:\LA\GP_DPDP` and run:

```powershell
.\research\results\f4_e4_generalization\run.ps1
```

The script compiles the pinned E4 extension with MSVC 14.44, then starts 12 workers. It writes each audited replay to `runs\E0` or `runs\E4`, appends progress to `progress.jsonl`, and creates the summary only after all 50 replays pass. If interrupted, run the same command again; valid completed rollouts are checked and reused. Existing per-run or final outputs are never overwritten.

To check the champions and source paths without starting simulations:

```powershell
$env:F4_E4_TRAINING_ROOT = 'D:\LA\experiments\training'
$env:F4_E4_RESEARCH_ROOT = 'D:\LA\GP_DPDP\research\results'
& 'D:\LA\environments\gp_dpdp\Scripts\python.exe' -B .\research\results\f4_e4_generalization\study.py --workers 12 --preflight-only
```

Final outputs include E0/E4 rollout metrics, paired per-seed results, per-order lateness, new-late cases, decision traces, audit summary, and Markdown report. No official champion is changed.
