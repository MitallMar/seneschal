# Operator starts one bridge request. No step polling or arbitrary worker commands.
param([Parameter(Mandatory)][ValidateSet("plan","grade","recheck")][string]$Stage,
      [Parameter(Mandatory)][string]$Packet,[Parameter(Mandatory)][ValidatePattern('^[a-z0-9_-]+$')][string]$Name,
      [switch]$Send,[string]$ExistingJob)
$ErrorActionPreference="Stop"
$cp="$env:LOCALAPPDATA\Comfy-Desktop\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe"
$run=Join-Path $PWD "outputs\$Name"
$bridge='./polyana/tools/dsh/bridge.ps1'
if($Send -and $ExistingJob){throw "Specify send or resume, never both"}
if(!$ExistingJob) {
    if($Stage -ne "plan"){
        & $cp -I -B -X utf8 "$PSScriptRoot/evaluate.py" $Packet $run $Stage packet
        if($LASTEXITCODE){throw 'Evidence preparation failed'}
    }
    & $cp -I -B -X utf8 "$PSScriptRoot/packet.py" $Stage $Packet $run
    if($LASTEXITCODE){throw 'Task validation failed'}
    if(!$Send){Write-Output "Prepared only: $Packet\$Stage.txt";return}
    $reply=& $bridge submit -Key "$Name-$Stage" -TaskName "Устье · слепой экзамен $Stage" -TaskFile "$Packet\$Stage.txt" -ConstraintsFile "$Packet\limits.json"
    $ExistingJob=$reply.job_id
    if(!$ExistingJob){throw 'Check status by key before retrying'}
    Write-Output $ExistingJob
}
& "$PSScriptRoot/receive.ps1" -Packet $Packet -Name $Name -Stage $Stage -Job $ExistingJob
if($Stage -eq 'plan'){
    & $cp -I -B -X utf8 "$PSScriptRoot/gate.py" $Packet $run
    if($LASTEXITCODE){throw 'Plan rejected'}
    & "$PSScriptRoot/dispatch.ps1" -Packet $Packet -Name $Name
} else {
    & $cp -I -B -X utf8 "$PSScriptRoot/evaluate.py" $Packet $run $Stage score
    if($LASTEXITCODE){throw 'Decision rejected'}
}
