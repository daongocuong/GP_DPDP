# F4 mixed-mutation campaigns

Campaign CSVs report the same frozen champion under E0 and E4, selected on the chronological training split with E0 and simulator seed 0. GP seeds are 42 through 46 for the completed campaigns. Depth-matched crossover has probability 0.80. Mixed mutation uses feature, constant and subtree weights of 0.30, 0.20 and 0.50. Filing a result here requires an audit PASS.

The launchers in `scripts/` use the Windows research workspace layout, with this repository under `GP_DPDP` and the prior campaign snapshots, archived evaluator, benchmark data and native binaries in sibling workspace directories. For example, from the workspace root:

```powershell
& .\environments\gp_dpdp\Scripts\python.exe -B .\GP_DPDP\scripts\run_f4_i17_i24_m10.py run
```

The I56 launcher uses GP seed 42. The comparison files retain the distinct M10/M15 and Top5 study scopes. Top5 Test25 rankings are retrospective.
