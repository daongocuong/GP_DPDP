[CmdletBinding()]
param(
    [int[]]$Seeds = @(42),
    [ValidateRange(0, 3600)][int]$CooldownSeconds = 30,
    [ValidateSet('train', 'preflight-only')][string]$Mode = 'train'
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$workspace = Split-Path -Parent $repo
$template = Join-Path $repo 'configs\f4_i33_train75_seed42.json'
$inputDir = Join-Path $workspace 'experiments\training\_inputs'
$stamp = Get-Date -Format 'yyyyMMdd_HHmmssfff'
if ($Seeds.Count -eq 0 -or @($Seeds | Sort-Object -Unique).Count -ne $Seeds.Count -or ($Seeds | Where-Object { $_ -lt 0 })) {
    throw 'Supply distinct, nonnegative seeds.'
}
New-Item -ItemType Directory -Path $inputDir -Force | Out-Null
for ($i = 0; $i -lt $Seeds.Count; $i++) {
    $seed = $Seeds[$i]
    $runId = "GP2T_F4_DMD24_I33_T750_G10_seed${seed}_${stamp}_r01"
    $runDir = Join-Path $workspace "experiments\training\$runId"
    $configPath = Join-Path $inputDir "$runId.json"
    $config = Get-Content -LiteralPath $template -Raw | ConvertFrom-Json
    $config.gp_seed = $seed
    $config.run_id = $runId
    $config | ConvertTo-Json -Depth 20 | Out-File -LiteralPath $configPath -Encoding UTF8 -NoClobber
    & (Join-Path $PSScriptRoot 'train.ps1') -Mode $Mode -Workers 16 -RunId $runId `
        -RunDirectory $runDir -ConfigPath $configPath -WorkspaceRoot $workspace
    if ($Mode -eq 'train' -and $i -lt ($Seeds.Count - 1) -and $CooldownSeconds -gt 0) {
        Start-Sleep -Seconds $CooldownSeconds
    }
}
