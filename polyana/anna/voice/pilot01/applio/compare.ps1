$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$env:PYTHONUTF8='1'
$v=(Resolve-Path '..\Anna_Voice').Path
$py="$v\env\Scripts\python.exe"
$d="$PSScriptRoot\Anna01\seed44"
if(!(Test-Path "$d\result.wav")){
 & $py "$v\tools\worker.py" $d > "$d\retry.log" 2>&1
 if($LASTEXITCODE){throw 'Seed-VC failed'}
}
& $py assess.py > Anna01/metrics.log 2>&1
if($LASTEXITCODE){throw 'audio tests failed'}
& $py player.py
