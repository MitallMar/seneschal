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
if((Test-Path 'resume-chain.lock') -or (Test-Path 'resume.lock') -or (Get-Content origin.local) -ne $origin){throw 'Job already attempted. No resubmission.'}
& $python -I -B -X utf8 ./resume.py --check
if($LASTEXITCODE){throw 'Preflight failed'}
if($Check){return}
$lock=[IO.File]::Open((Join-Path $PSScriptRoot 'resume-chain.lock'),'CreateNew','Write','None')
$lock.Close()
$origin|Set-Content -Encoding utf8 -LiteralPath 'resume-origin.local'
try {
    & $python -I -B -X utf8 ./resume.py --resume 2> resume-dispatch.err
    $code=$LASTEXITCODE
} catch { $code=1; $_.Exception.Message|Set-Content -LiteralPath 'resume-launch-error.txt' }
try {
    $ok=($code -eq 0 -and (Test-Path 'result/complete.ok') -and (Test-Path 'result/REPORT.md'))
    $data=@("Controller exit $code")
    if($ok){
        $data+='PASS'
        $data+=@(Get-Content 'result/verified.txt' -TotalCount 12 |Where-Object {$_ -match '^[0-9a-zA-Z .%+-]{1,190}$'})
    } else { $data+='INCOMPLETE' }
    $data|Set-Content -LiteralPath 'resume-summary.txt' -Encoding utf8
    if($env:CODEX_THREAD_ID -ne $origin){throw 'Origin changed'}
    $job=& $bridge submit -Key economy05-resume-summary -TaskName 'Рост Устья 05 · итог серий' -TaskFile "$PSScriptRoot/finish.md" -InputFile "$PSScriptRoot/resume-summary.txt" -ConstraintsFile "$PSScriptRoot/limits.json"
    $job|ConvertTo-Json -Depth 4|Set-Content -LiteralPath 'resume-receipt.json'
} catch { $_.Exception.Message |Set-Content -LiteralPath 'resume-delivery-error.txt'; throw }
