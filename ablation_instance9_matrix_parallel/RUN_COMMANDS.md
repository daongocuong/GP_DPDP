> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Reproduction commands

Campaign ??c l?p: D:\LA\ablation_instance9_matrix_parallel. Kh?ng s?a ho?c resume campaign serial c?. C?c l?nh d??i ch? ch?y th? c?ng; kh?ng c? auto-next-training.

```powershell
$taskPython='D:\LA\ablation_instance9_e1\e0_isolated\NEW\.venv\Scripts\python.exe'
$taskCampaign='D:\LA\ablation_instance9_matrix_parallel'
& $taskPython -B "$taskCampaign\parallel_driver.py" smoke
& $taskPython -B "$taskCampaign\offline_prepare_checks.py"
& $taskPython -B "$taskCampaign\test_parallel_driver.py"
```

Offline checks y?u c?u namespace v?n ch?a ch?y (cursor 0/cache empty). Synthetic tests s? d?ng temporary fixtures, kh?ng simulation. ConfigA1..C2 t?iw1 v?A1w2/4/8/16 ??prepare. Chu?n b?c?u h?nh kh?c/m?c kh?c khi namespace ch?a t?n t?i:

Kh?ng prepare l?i namespace c?s?n. Kh?ng s?a source/spec/worker sau protocol lock. N?u ??iimplementation c?nversion/campaign m?i, kh?ng s?a checksum.

**C?c l?nh sau ch?y rollout; CH?A ch?y trong nhi?m v? n?y. C?n quy?n ri?ng, preflight process/Windows/WSL/locks/resources v?kh?a attemptbudget theo PARALLEL_PILOT_PLAN tr??c khi g?i.**

```powershell
# First invocation: five additional requests per namespace.
& "$taskCampaign\resume_ablation.ps1" -RunId A1 -Workers 1 -MaxTrainMembers 5 -Execute
& "$taskCampaign\resume_ablation.ps1" -RunId A1 -Workers 2 -MaxTrainMembers 5 -Execute
# New processes: another five each; expected cumulative cursor 10.
& "$taskCampaign\resume_ablation.ps1" -RunId A1 -Workers 1 -MaxTrainMembers 5 -Execute
& "$taskCampaign\resume_ablation.ps1" -RunId A1 -Workers 2 -MaxTrainMembers 5 -Execute
```

D?ng khi l?i k? thu?t ho?c mismatchedfitness; kh?ng t? ti?n sang full Training. `--max-train-members` l? requests b? sung; retries kh?ng t?nh l? member request m?i. Python resume kh?ng ??tmax s? c?kh? n?ng ch?yfull Training r?iTest: kh?ng d?ng l?nh kh?nglimit trongpilot. Wrapper PowerShell m?c??nhlimit5, default ch?check n?u kh?ng-Execute. Driver kh?ngautoqu?t trainer kh?c; operatorpreflight b?tbu?c. Kh?ng benchmark b?ngfulltrainer; resourcebenchmark c?nfixed-workload harness v?budgetguard ri?ng.
