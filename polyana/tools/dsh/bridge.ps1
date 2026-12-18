#requires -Version 7.0
param(
    [ValidateSet('start','doctor','submit','status','ack','stop')][string]$Action='doctor',
    [string]$Key,[string]$TaskFile,[string]$TaskName,[string]$Notification,
    [string]$InputFile,[string]$ConstraintsFile,
    [switch]$ConfirmIdle
)
$ErrorActionPreference='Stop'
$root="$env:LOCALAPPDATA/SeneschalBridge12"
$state="$root/state"
$service='Seneschal-Bridge12'
$thread=$env:CODEX_THREAD_ID
function Invoke-LocalBridge {
    $out=& powershell.exe -NoProfile -File "$root/dsh-bridge.ps1" @args -StateDir $state
    $obj=$out|ConvertFrom-Json
    if($LASTEXITCODE -or !$obj.ok){throw "Bridge error $($obj.error.code) $($obj.error.message)"}
    return $obj
}
function Test-LocalBridge {
    try {
        $runtime=Get-Content "$root/runtime.json" -Raw|ConvertFrom-Json
        $health=Get-Content "$state/health.json" -Raw|ConvertFrom-Json
        return ((Get-ScheduledTask -TaskName $service).State -eq 'Running' -and
          (Test-Path $runtime.socket) -and (Get-Process -Id $runtime.server).ProcessName -eq 'codex' -and
          $health.version -eq '1.2.0' -and $health.default_model.provider -eq 'hf-sail' -and
          $health.required_services_ok -and ([datetime]::UtcNow-([datetime]$health.heartbeat_at).ToUniversalTime()).TotalSeconds -lt 12)
    } catch {return $false}
}
if($Action -eq 'doctor'){
    [pscustomobject]@{task=(Get-ScheduledTask -TaskName $service).State.ToString();ready=(Test-LocalBridge);root=$root}
    return
}
if($Action -eq 'stop'){
    if(!$ConfirmIdle){throw 'Check all callbacks and Codex turns first, then pass -ConfirmIdle'}
    $health=Get-Content "$state/health.json" -Raw|ConvertFrom-Json
    if($health.active_job_id -or $health.queue.queued -or $health.queue.running -or $health.queue.waiting_user){throw 'Bridge busy'}
    if(Get-ChildItem "$state/notify/outbox/*.json" -ErrorAction SilentlyContinue|Where-Object {(Get-Content $_ -Raw|ConvertFrom-Json).status -in 'pending','attempting'}){throw 'Pending notification'}
    Set-Content "$root/stop.request" 'stop'
    return
}
if($Action -ne 'start' -and $thread -notmatch '^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$'){throw 'Run from the originating Codex thread'}
if($Action -eq 'ack'){
    if($Notification -notmatch '^ntf-[a-f0-9]{32}$'){throw 'Invalid notification'}
    $n=Get-Content "$state/notify/outbox/$Notification.json" -Raw|ConvertFrom-Json
    if($n.thread_id -ne $thread -or $n.notification_id -ne $Notification -or $n.status -ne 'delivered'){throw 'Unconfirmed notification'}
    $record="$state/notify/$Notification.ack"
    if(!(Test-Path $record)){Set-Content $record ([datetime]::UtcNow.ToString('o'))}
    [pscustomobject]@{confirmed=$true;job=$n.job_id;stage=$n.stage;category=$n.category;result="$state/jobs/$($n.job_id)/result.json"}
    return
}
if($Action -in 'submit','status'){
    if($Key -notmatch '^[a-zA-Z0-9_-]{1,60}$'){throw 'Supply a stable -Key (letters, numbers, - or _)'}
    $qualified="$thread-$Key"
    if($Action -eq 'status'){
        $job=Invoke-LocalBridge status -Key $qualified
        $notes=@(Get-ChildItem "$state/notify/outbox/*.json" -ErrorAction SilentlyContinue|ForEach-Object {
            $r=Get-Content $_ -Raw|ConvertFrom-Json
            if($r.job_id -eq $job.job_id -and $r.thread_id -eq $thread){
                [pscustomobject]@{id=$r.notification_id;stage=$r.stage;delivery=$r.status;resume=$r.receipt.resume_status;ack=(Test-Path "$state/notify/$($r.notification_id).ack")}
            }
        })
        [pscustomobject]@{job=$job.job_id;state=$job.state;notifications=$notes}|ConvertTo-Json -Depth 4
        return
    }
    if(!$TaskName -or !(Test-Path -LiteralPath $TaskFile -PathType Leaf)){throw 'Supply -TaskName and -TaskFile'}
}
if((Get-ScheduledTask -TaskName $service).State -ne 'Running'){
    if(Test-Path "$root/stop.request"){Rename-Item -LiteralPath "$root/stop.request" -NewName ("stop-"+[guid]::NewGuid()+".log")}
    Start-ScheduledTask -TaskName $service
}
for($i=0;$i -lt 35;$i++){
    if(Test-LocalBridge){break}
    Start-Sleep -Seconds 1
}
if(!(Test-LocalBridge)){throw "Host unavailable. Check $root/service.log and host.err"}
if($Action -eq 'start'){return 'Ready'}
$mutex=[Threading.Mutex]::new($false,'Local\SeneschalBridge12Submit')
if(!$mutex.WaitOne(30000)){throw 'Submission lock busy'}
try {
    $extra=@()
    if($InputFile){$extra+=@('-InputFile',(Resolve-Path -LiteralPath $InputFile).Path)}
    if($ConstraintsFile){$extra+=@('-ConstraintsFile',(Resolve-Path -LiteralPath $ConstraintsFile).Path)}
    $result="C:/DSHJobs/$qualified"
    & python -B -X utf8 "$PSScriptRoot/meter.py" register $result $TaskName
    if($LASTEXITCODE){throw 'Unable to register metrics'}
    $null=Invoke-LocalBridge notify-target -Thread $thread -Adapter codex_queue -Resume -AllowRealMessage
    Invoke-LocalBridge submit -Key $qualified -TaskFile (Resolve-Path -LiteralPath $TaskFile).Path -ResultDir $result -Executor dsh -NotifyThread $thread @extra |
        Select-Object job_id,state,accepted,repeated,result_dir
} finally {
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
