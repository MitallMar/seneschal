#requires -Version 5.1
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$final = Split-Path -Parent $here
$jobRoot = Split-Path -Parent $final
$resultsDir = Join-Path $here 'results'
[void][IO.Directory]::CreateDirectory($resultsDir)

$steps = @(
    @{ Label = 'generate fixtures'; Program = 'python'; Args = @((Join-Path $here 'generate-fixtures.py')) },
    @{ Label = 'Pillow fixture decode'; Program = 'python'; Args = @((Join-Path $here 'check-fixtures.py')) },
    @{ Label = 'executor tests'; Program = 'node'; Args = @((Join-Path $here 'test-executor.mjs')) },
    @{ Label = 'client/worker integration'; Program = 'node'; Args = @((Join-Path $here 'test-integration.mjs')) },
    @{ Label = 'PowerShell static/wrapper'; Program = 'powershell.exe'; Args = @('-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $here 'test-powershell-static.ps1')) },
    @{ Label = 'artifact/patch verification'; Program = 'python'; Args = @((Join-Path $here 'verify-artifacts.py')) },
    @{ Label = 'aggregate bridge report'; Program = 'python'; Args = @((Join-Path $here 'build-report.py'), '--job-root', $jobRoot) }
)

$overall = 0
foreach ($step in $steps) {
    Write-Output ("=== {0} ===" -f $step.Label)
    & $step.Program @($step.Args)
    $code = $LASTEXITCODE
    if ($code -ne 0) {
        Write-Output ("STEP FAILED ({0}): {1}" -f $code, $step.Label)
        $overall = 1
    }
}
if ($overall -eq 0) { Write-Output 'ALL OFFLINE CHECKS PASSED' }
exit $overall
