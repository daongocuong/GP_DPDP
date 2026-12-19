# GP-E4 training

From PowerShell in the repository:

```powershell
& 'D:\LA\environments\gp_dpdp\Scripts\python.exe' -B -u .\research\results\f4_gp_e4_training\run.py
```

The launcher uses the native E4 binary built for the prior E4 generalization run. It runs I03 and I10, seeds 42–46, sequentially with 12 training workers per run. Fresh runs start at G0 with the F4 r04 configuration and independent SQLite ledgers. E4 runs at S and R in each evaluation worker. The held-out scorer uses the same E4 worker and runs only after the Train75 champion is frozen.

Run the same command after an interruption to resume from the run-local checkpoint. Outputs are under D:\LA\experiments\training\F4-GP-E4_I03-I10_M10_r01. Each completed case contains training artifacts and a separate test25.json. Existing F4 r04 results and replay E4 results serve as the A and B references.

I03 and I10 were used to develop E4. These results measure development performance.
