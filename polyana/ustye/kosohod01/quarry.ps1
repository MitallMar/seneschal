param([Parameter(Mandatory)][string]$Work,[Parameter(Mandatory)][string]$Comfy,
      [Parameter(Mandatory)][string]$Models,[ValidateSet("swatches","layers")][string]$Batch="layers",[int]$Port=18273)
$ErrorActionPreference='Stop'
$tool="$PSScriptRoot/../houndlook01/source"
if(Test-Path $Work){throw 'Use a new private folder'}
if(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue){throw 'Port in use'}
foreach($folder in 'tmp','server/input','server/output','server/user','source','samples','review'){
    New-Item -ItemType Directory -Path "$Work/$folder" | Out-Null
}
Copy-Item "$tool/klein.py" "$Work/source/"
Copy-Item "$PSScriptRoot/$Batch.json" "$Work/source/jobs.json"
$jobs=(Get-Content -Raw "$Work/source/jobs.json" | ConvertFrom-Json -AsHashtable).Keys
$launch=(Resolve-Path "$tool/local.ps1").Path
$params=@('-NoProfile','-File',('"'+$launch+'"'),'-Work',$Work,'-Comfy',$Comfy,'-Models',$Models,'-Port',"$Port")
$proc=Start-Process pwsh -WindowStyle Hidden -ArgumentList $params -RedirectStandardOutput "$Work/launch.log" -RedirectStandardError "$Work/launch.err" -PassThru
try {
    for($i=0;$i -lt 100;$i++){
        if($proc.HasExited){Get-Content "$Work/launch.err";throw 'closed'}
        try{$qstat=Invoke-RestMethod "http://127.0.0.1:$Port/queue" -TimeoutSec 2; break}
        catch{Start-Sleep -Seconds 1}
    }
    if(!$qstat){throw 'No local server'}
    python -I -B -X utf8 "$Work/source/klein.py" $Work $Port @jobs
    if($LASTEXITCODE){throw 'Klein failed'}
}finally{
    if(!$proc.HasExited){
        Set-Content "$Work/server/finish" 'done'
        $proc.WaitForExit(30000)
        Get-Content "$Work/launch.log"
    }
}
