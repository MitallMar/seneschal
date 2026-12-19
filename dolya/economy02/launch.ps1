#requires -Version 7.0
param([switch]$Check)
$ErrorActionPreference='Stop'
$root=$env:SENESCHAL_ROOT
$bridge=Join-Path $root 'polyana/tools/dsh/bridge.ps1'
Set-Location -LiteralPath $PSScriptRoot
$python=(Get-Command python.exe).Source
$origin=$env:CODEX_THREAD_ID
if($origin -notmatch '^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$'){throw "No origin"}
if(!(Test-Path -LiteralPath $bridge)){throw 'Missing bridge'}
if((Test-Path 'started.lock') -or (Test-Path 'chain.lock')){throw 'Job already attempted. No resubmission.'}
& $python -I -B -X utf8 ./dispatch.py --check
if($LASTEXITCODE){throw 'Preflight failed'}
if($Check){return}
$lock=[IO.File]::Open((Join-Path $PSScriptRoot 'chain.lock'),'CreateNew','Write','None')
$lock.Close()
$origin|Set-Content -Encoding utf8 -LiteralPath 'origin.local'
try {
    & $python -I -B -X utf8 ./dispatch.py --launch 2> dispatch.err
    $code=$LASTEXITCODE
} catch { $code=1; $_.Exception.Message|Set-Content -LiteralPath 'launch-error.txt' }
try {
    $ok=($code -eq 0 -and (Test-Path 'result/complete.ok') -and (Test-Path 'result/REPORT.md'))
    $data=@("Controller exit $code")
    if($ok){
        $data+='PASS'
        $data+=@(Get-Content 'result/verified.txt' -TotalCount 27 |Where-Object {$_ -match '^[0-9a-zA-Z .%+-]{1,190}$'})
    } else { $data+='INCOMPLETE' }
    $data|Set-Content -LiteralPath 'summary.txt' -Encoding utf8
    if($env:CODEX_THREAD_ID -ne $origin){throw 'Origin changed'}
    $job=& $bridge submit -Key economy02-summary -TaskName 'Экономика лабиринта 02 · итог серий' -TaskFile "$PSScriptRoot/finish.md" -InputFile "$PSScriptRoot/summary.txt" -ConstraintsFile "$PSScriptRoot/limits.json"
    $job|ConvertTo-Json -Depth 4|Set-Content -LiteralPath 'receipt.json'
} catch { $_.Exception.Message |Set-Content -LiteralPath 'delivery-error.txt'; throw }
