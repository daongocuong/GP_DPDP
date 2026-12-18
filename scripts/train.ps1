[CmdletBinding()]
param(
    [ValidateSet('preflight-only','train','resume','status')][string]$Mode = 'preflight-only',
    [int]$Workers = 16,
    [string]$RunId,
    [string]$RunDirectory,
    [string]$ConfigPath,
    [string]$WorkspaceRoot
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$workspace = if ($WorkspaceRoot) { [IO.Path]::GetFullPath($WorkspaceRoot) } elseif ($env:GP_DPDP_WORKSPACE_ROOT) { [IO.Path]::GetFullPath($env:GP_DPDP_WORKSPACE_ROOT) } else { Split-Path -Parent $repo }
if (-not $ConfigPath) { $ConfigPath = Join-Path $repo 'configs\f4_i17_train75_seed42.json' }
$source = Join-Path $repo 'dvrpsim'
$python = Join-Path $workspace 'environments\gp_dpdp\Scripts\python.exe'
$env:GP_DPDP_WORKSPACE_ROOT = $workspace
& (Join-Path $PSScriptRoot 'check_environment.ps1') -Python $python
if (-not (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) { throw "Run configuration not found: $ConfigPath" }
$config = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json
if ($config.instance -notin @(9, 17, 33)) { throw 'Unsupported instance.' }
$expectedWorkers = if ($config.instance -eq 9) { 12 } else { 16 }
if ($Workers -ne $expectedWorkers) { throw "Instance $($config.instance) requires $expectedWorkers workers." }
if ($config.instance -eq 9 -and $config.mutation -notin @(0.25, 0.20, 0.15, 0.10)) { throw 'Unsupported instance 9 mutation rate.' }
if ($Mode -ne 'status' -and ($config.mutation_operator -ne 'depth_matched_subtree' -or
    ($config.initial_target_depths -join ',') -ne '2,3,4')) {
    throw 'Training requires depth_matched_subtree and initial_target_depths [2,3,4]. Use a new run ID for an old configuration.'
}
$instanceSnapshot = Join-Path $repo "configs\i$($config.instance)_snapshot"
if (-not $RunId) { $RunId = [string]$config.run_id }
if ($RunId -notmatch '^[A-Za-z0-9][A-Za-z0-9_.-]{2,120}$' -or $RunId -notmatch "seed$([int]$config.gp_seed)") { throw 'RunId must be a safe identifier and include the configured GP seed.' }
if ($config.feature_set -ne 'F4' -or $config.train_fraction -ne 0.75 -or $config.simulator_seed -ne 0) { throw 'This launcher accepts only the pinned F4/Train75/simulator-seed-0 configuration.' }
if (-not $RunDirectory) { $RunDirectory = Join-Path $workspace (Join-Path 'experiments\training' $RunId) }
$RunDirectory = [IO.Path]::GetFullPath($RunDirectory)
if ([IO.Path]::GetFileName($RunDirectory) -ne $RunId) { throw 'Run directory name must equal run_id to preserve provenance.' }
$modules = @('run.py','round_a_runner.py','f4_depthmatched_operator.py','finalize_guard.py','e04_support.py','gp2t_core.py','test_gp2t_features.py','base_adapter.py','next_adapter.py','streaming_audit.py','hold.py','speed.py','audit_linear.py','extra_guard.py','input_git_metadata.json','input_manifest.json','native_build_manifest.json','f4batch.cp313-win_amd64.pyd','fast_forecast.cp313-win_amd64.pyd')
$env:GP_DPDP_SOURCE_ROOT = $source
$env:GP_DPDP_DATA_ROOT = Join-Path $workspace 'datasets\huawei-xingtian\benchmark'
$env:GP_DPDP_WORKSPACE_ROOT = $workspace
if (-not (Test-Path -LiteralPath $env:GP_DPDP_DATA_ROOT -PathType Container)) { throw "Canonical Huawei data path missing: $env:GP_DPDP_DATA_ROOT" }

function Copy-RunSnapshot {
    foreach ($name in $modules) {
        $from = Join-Path $source $name
        if (-not (Test-Path -LiteralPath $from -PathType Leaf)) { throw "Required source/runtime artifact missing: $from" }
    }
    $overlay = Join-Path $source 'source_overlay\dpdp_gp.py'
    if (-not (Test-Path -LiteralPath $overlay -PathType Leaf)) { throw "Required GP overlay missing: $overlay" }
    New-Item -ItemType Directory -Path $RunDirectory -Force | Out-Null
    foreach ($name in $modules) { Copy-Item -LiteralPath (Join-Path $source $name) -Destination (Join-Path $RunDirectory $name) }
    if ($config.instance -in @(9, 33)) {
        foreach ($name in @('run.py', 'round_a_runner.py')) {
            Copy-Item -LiteralPath (Join-Path $instanceSnapshot $name) -Destination (Join-Path $RunDirectory $name)
        }
    }
    New-Item -ItemType Directory -Path (Join-Path $RunDirectory 'source_overlay') -Force | Out-Null
    Copy-Item -LiteralPath $overlay -Destination (Join-Path $RunDirectory 'source_overlay\dpdp_gp.py')
    $runConfig = $config | ConvertTo-Json -Depth 20 | ConvertFrom-Json
    $runConfig.run_id = $RunId
    $runConfig | Add-Member -NotePropertyName workers_max -NotePropertyValue $Workers -Force
    $runConfig | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath (Join-Path $RunDirectory 'run_config.json') -Encoding utf8
    $snapshot = Get-ChildItem -LiteralPath $RunDirectory -File -Recurse | Get-FileHash -Algorithm SHA256 | ForEach-Object { "$($_.Hash.ToLower())  $($_.Path.Substring($RunDirectory.Length + 1).Replace('\','/'))" }
    $snapshot | Set-Content -LiteralPath (Join-Path $RunDirectory 'SOURCE_SHA256SUMS.txt') -Encoding utf8
}

function Assert-RunSnapshot {
    $runConfigPath = Join-Path $RunDirectory 'run_config.json'
    $manifestPath = Join-Path $RunDirectory 'SOURCE_SHA256SUMS.txt'
    if (-not (Test-Path -LiteralPath $runConfigPath -PathType Leaf) -or -not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) { throw 'Run snapshot is incomplete or predates the canonical launcher.' }
    $runConfig = Get-Content -LiteralPath $runConfigPath -Raw | ConvertFrom-Json
    if ($runConfig.run_id -ne $RunId -or [int]$runConfig.gp_seed -ne [int]$config.gp_seed) { throw 'Run snapshot configuration does not match the requested run identifier/seed.' }
    $checksums = Get-Content -LiteralPath $manifestPath
    if ($Mode -ne 'status' -and ($runConfig.mutation_operator -ne 'depth_matched_subtree' -or
        ($runConfig.initial_target_depths -join ',') -ne '2,3,4' -or
        -not ($checksums -match '^[0-9a-f]{64}  f4_depthmatched_operator\.py$'))) {
        throw 'This run snapshot predates the active depth-matched configuration. Start a new run ID.'
    }
    foreach ($line in $checksums) {
        if ($line.Length -lt 67) { throw 'Malformed source checksum manifest.' }
        $expected = $line.Substring(0,64).ToLower()
        $relative = $line.Substring(66).Trim().Replace('/','\')
        $path = Join-Path $RunDirectory $relative
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Run snapshot file missing: $relative" }
        $actual = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLower()
        if ($actual -ne $expected) { throw "Run snapshot hash mismatch: $relative" }
    }
}

function Invoke-GpRunner([string]$runnerMode) {
    Push-Location $RunDirectory
    try {
        $oldPreference = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            $runnerOutput = & $python (Join-Path $RunDirectory 'run.py') --mode $runnerMode --workers $Workers --source-root $source --data-root $env:GP_DPDP_DATA_ROOT 2>&1
            $runnerExitCode = $LASTEXITCODE
        } finally { $ErrorActionPreference = $oldPreference }
        $logPath = Join-Path $RunDirectory 'launcher.log'
        $runnerOutput | Add-Content -LiteralPath $logPath -Encoding utf8
        $runnerOutput | ForEach-Object { Write-Output $_ }
        if ($runnerExitCode -ne 0) { throw "GP runner exited with code $runnerExitCode; see $logPath." }
    } finally { Pop-Location }
}

if ($Mode -in @('preflight-only','train')) {
    if (Test-Path -LiteralPath $RunDirectory) {
        if ($Mode -ne 'train') { throw "Refusing to overwrite an existing run/checkpoint: $RunDirectory" }
        Assert-RunSnapshot
        $preflightPath = Join-Path $RunDirectory 'preflight_checks.json'
        $controlPath = Join-Path $RunDirectory 'run_control_manifest.json'
        if (-not (Test-Path -LiteralPath $preflightPath) -or -not (Test-Path -LiteralPath $controlPath)) { throw 'Existing run is not a verified preflight-only snapshot.' }
        $preflight = Get-Content -LiteralPath $preflightPath -Raw | ConvertFrom-Json
        $control = Get-Content -LiteralPath $controlPath -Raw | ConvertFrom-Json
        if ($preflight.status -ne 'PASS' -or $preflight.simulator_called -ne $false -or $control.training_started -ne $false) { throw 'Existing run is not an untouched successful preflight; use resume or a new run ID.' }
    } else {
        Copy-RunSnapshot
        Assert-RunSnapshot
        if ($Mode -eq 'train') {
            Invoke-GpRunner 'preflight-only'
            $preflight = Get-Content -LiteralPath (Join-Path $RunDirectory 'preflight_checks.json') -Raw | ConvertFrom-Json
            if ($preflight.status -ne 'PASS') { throw 'Automatic simulator-free preflight did not pass; training was not started.' }
        }
    }
} else {
    if (-not (Test-Path -LiteralPath $RunDirectory -PathType Container)) { throw "Run directory does not exist: $RunDirectory" }
    if (-not (Test-Path -LiteralPath (Join-Path $RunDirectory 'ledger.sqlite'))) { throw 'Cannot resume/status: run-local ledger.sqlite is missing.' }
    Assert-RunSnapshot
}
Invoke-GpRunner $Mode
