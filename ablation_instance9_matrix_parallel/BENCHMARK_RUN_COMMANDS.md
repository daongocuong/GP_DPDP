# Benchmark commands and evidence

Executed on 2026-11-30 with isolated NEW Python. No GP evolution or Test.

```powershell
$taskPython='D:\LA\ablation_instance9_e1\e0_isolated\NEW\.venv\Scripts\python.exe'
$taskCampaign='D:\LA\ablation_instance9_matrix_parallel'
# Initial preparation, before any rollout; refuses an existing benchmark root.
& $taskPython -B "$taskCampaign\benchmark_harness.py" initialize
# Serial pilot, then a NEW process resumes the same locked workload.
& $taskPython -B "$taskCampaign\benchmark_harness.py" level --workers 1 --limit 4
& $taskPython -B "$taskCampaign\benchmark_harness.py" level --workers 1 --limit 12
# Each parallel level starts only after its resource gate passes.
& $taskPython -B "$taskCampaign\benchmark_resource_gate.py" --workers 2
if ($LASTEXITCODE -eq 0) {
    & $taskPython -B "$taskCampaign\benchmark_harness.py" level --workers 2 --limit 16
}
& $taskPython -B "$taskCampaign\benchmark_resource_gate.py" --workers 4
if ($LASTEXITCODE -eq 0) {
    & $taskPython -B "$taskCampaign\benchmark_harness.py" level --workers 4 --limit 16
}
# These read-only gates failed the RAM reserve; NO rollout was launched.
& $taskPython -B "$taskCampaign\benchmark_resource_gate.py" --workers 8
& $taskPython -B "$taskCampaign\benchmark_resource_gate.py" --workers 16
# Reproduce postprocessing, without simulation:
& $taskPython -B "$taskCampaign\audit_worker_benchmark.py"
& $taskPython -B "$taskCampaign\summarize_worker_benchmark.py"
```

Do not reset the existing root, remove attempt slots, clear caches or alter protocol checksums. Repeating a completed level returns without launching rollouts. A new measurement requires a new explicitly named namespace and fresh locked protocol; it must not silently consume the unused budget after this completed task.

Preparation initially stopped before any rollout because the benchmark-local import dependency copy was missing. The same small dependency file was copied from the campaign and all five namespaces then prepared successfully; no fitness, protocol checksum or locked evaluator was modified to bypass verification. The first resource-gate attempt misidentified its own Windows venv redirector as another Python process; it was corrected to exclude only its own process/parent, then the gate passed. Both checks are retained in RESOURCE_GATES.json. A postprocessing attempt while level4 was still running encountered an incomplete session; summarization now marks such a session IN_PROGRESS and does not calculate speedup until wall time is complete. These were harness/preflight/postprocessing issues, not failed or repeated rollouts.

Final budget:48/80 actual attempts. All48 valid. No fault injection, trainer termination, source changes to the locked driver/evaluator, or full Training.
