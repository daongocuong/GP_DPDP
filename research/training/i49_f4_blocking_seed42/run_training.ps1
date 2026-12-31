param(
    [ValidateSet('auto', 'train', 'resume')]
    [string]$Mode = 'auto',
    [switch]$Background,
    [string]$RunRoot = 'D:\LA\gp_runs\I49_F4_BLOCKING_seed42_M20'
)
$ErrorActionPreference = 'Stop'
$RepoRoot = 'D:\LA\opt49_f4_blocking'
$Python = 'D:\LA\environments\gp_dpdp\Scripts\python.exe'
$Launcher = Join-Path $RepoRoot 'research\training\i49_f4_blocking_seed42\launch_training.py'
$SourceRoot = 'D:\LA\GP-DPDP\GP-DPDP_F4_FixedM20\dvrpsim'
$DataRoot = 'D:\LA\datasets\huawei-xingtian\benchmark'
$BenchmarkRoot = Join-Path $RepoRoot 'research\optimization\i49_f4_blocking\benchmark'
$Arguments = @('-B', $Launcher, '--run-root', $RunRoot, '--source-root', $SourceRoot,
    '--data-root', $DataRoot, '--workspace-root', 'D:\LA', '--benchmark-root', $BenchmarkRoot,
    '--mode', $Mode)
if ($Background) {
    $Process = Start-Process -FilePath $Python -ArgumentList $Arguments -WorkingDirectory $RepoRoot -WindowStyle Hidden -PassThru
    [pscustomobject]@{ LauncherPid = $Process.Id; RunRoot = $RunRoot; Mode = $Mode }
} else {
    & $Python @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Training launcher exited with code $LASTEXITCODE" }
}
