#requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory, Position=0)]
    [ValidateSet('sail','modelrun','direct')]
    [string]$Route,
    [Parameter(Mandatory, ParameterSetName='Check')]
    [switch]$Check,
    [Parameter(Mandatory, ParameterSetName='Run')]
    [string]$TaskFile,
    [Parameter(ParameterSetName='Run')]
    [string]$TaskName
)
$ErrorActionPreference = 'Stop'
$cli = Join-Path $env:LOCALAPPDATA 'Programs/DeepSeek Harness/resources/runtime/cli/bin/dsh.cmd'
$patch = Join-Path $PSScriptRoot "$Route.yml"
$targets = @{
    direct = @('deepseek-official','deepseek-flash')
    sail = @('hf-sail','deepseek-ai/DeepSeek-V4.1-Flash-1214:sail-research')
    modelrun = @('hf-modelrun','deepseek-ai/DeepSeek-V4.1-Flash-1214:modelrun')
}
$provider, $model = $targets[$Route]
$OutputEncoding = [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
# Avoid exposing the whole composed profile in logs.
$config = & $cli headless --patch $patch --dump-config
if ($LASTEXITCODE -ne 0) { throw 'Harness profile composition failed' }
$lines = $config | ForEach-Object { $_.Trim() }
foreach ($required in @("provider: $provider", "model: $model", 'reasoningEffort: high')) {
    if ($lines -cnotcontains $required) { throw "Unexpected Harness profile for $Route" }
}
if ($Route -ne 'direct' -and ($lines -cnotcontains 'baseURL: https://router.huggingface.co/v1' -or
    $lines -cnotcontains 'apiKeyEnv: HF_MODELRUN_API_KEY')) { throw 'Unexpected HF configuration' }
if ($Check) {
    [pscustomobject]@{provider=$provider; model=$model; effort='high'; paid_call=$false} | ConvertTo-Json
    exit 0
}
$task = Get-Content -LiteralPath $TaskFile -Raw -Encoding utf8
if ([string]::IsNullOrWhiteSpace($task)) { throw 'Empty task' }
$work = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("seneschal-dsh-" + [guid]::NewGuid()))
if (!$TaskName) { $TaskName = [IO.Path]::GetFileNameWithoutExtension($TaskFile) }
if (Test-Path -LiteralPath 'C:/Polyana/Tools/Seneschal/DeepSeek/profile/AGENTS.md') {
    & (Join-Path $PSScriptRoot 'prepare-worker.ps1') -Workspace $work.FullName -TaskName $TaskName
} else {
    & python -B -X utf8 "$PSScriptRoot/meter.py" register $work.FullName $TaskName
}
Push-Location -LiteralPath $work.FullName
try {
    $task | & $cli headless --patch $patch --json --permission-mode read-only --approval-policy never -
    $code = $LASTEXITCODE
} finally {
    Pop-Location
    try {
        & python -B -X utf8 "$PSScriptRoot/meter.py" sync | Out-Null
        if ($LASTEXITCODE) { Write-Warning 'DeepSeek meter sync pending' }
    } catch { Write-Warning 'DeepSeek meter sync pending' }
}
exit $code
