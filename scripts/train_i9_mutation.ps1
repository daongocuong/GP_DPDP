[CmdletBinding()]
param(
    [ValidateSet(25, 20, 15, 10)]
    [int[]]$MutationPercents = @(20, 15, 10),
    [ValidatePattern('^\d{8}_\d{9}$')]
    [string]$BatchStamp
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$workspace = Split-Path -Parent $repo
$inputDir = Join-Path $workspace 'experiments\training\_inputs'
$stamp = if ($BatchStamp) { $BatchStamp } else { Get-Date -Format 'yyyyMMdd_HHmmssfff' }
New-Item -ItemType Directory -Path $inputDir -Force | Out-Null

for ($i = 0; $i -lt $MutationPercents.Count; $i++) {
    $percent = $MutationPercents[$i]
    foreach ($seed in 42..51) {
        $runId = "GP2T_F4_DMD24_I9_T75_G10_M${percent}_seed${seed}_${stamp}_r01"
        $configPath = Join-Path $inputDir "$runId.json"
        $runDir = Join-Path $workspace "experiments\training\$runId"
        $mode = 'train'
        if (Test-Path -LiteralPath $runDir) {
            if (-not $BatchStamp) { throw "Run directory already exists: $runDir" }
            $manifestPath = Join-Path $runDir 'manifest.json'
            if ((Test-Path -LiteralPath (Join-Path $runDir 'complete.json')) -and
                (Test-Path -LiteralPath $manifestPath) -and
                (Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json).status -eq 'PASS') {
                Write-Host "Đã xong: $runId"
                continue
            }
            $configPath = Join-Path $runDir 'run_config.json'
            if (Test-Path -LiteralPath (Join-Path $runDir 'ledger.sqlite')) { $mode = 'resume' }
        } elseif (-not (Test-Path -LiteralPath $configPath)) {
            [ordered]@{
            instance = 9
            run_id = $runId
            gp_seed = $seed
            simulator_seed = 0
            feature_set = 'F4'
            scaling = 'fixed_units_v1'
            train_fraction = 0.75
            mutation = $percent / 100.0
            mutation_operator = 'depth_matched_subtree'
            initial_target_depths = @(2, 3, 4)
            workers = 12
            } | ConvertTo-Json | Out-File -LiteralPath $configPath -Encoding UTF8 -NoClobber
        }

        Write-Host "Mutation ${percent}%, seed $seed"
        & (Join-Path $PSScriptRoot 'train.ps1') -Mode $mode -Workers 12 -RunId $runId `
            -RunDirectory $runDir -ConfigPath $configPath -WorkspaceRoot $workspace
    }
    if ($i -lt ($MutationPercents.Count - 1)) { Start-Sleep -Seconds 100 }
}
