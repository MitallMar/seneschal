#requires -Version 7.0
param([Parameter(Mandatory)][ValidatePattern('^[a-z0-9_-]{1,28}$')][string]$Name,[switch]$Send)
$ErrorActionPreference='Stop'
$km=Split-Path $PSScriptRoot
$run="$PWD/outputs/$Name"
$packet="$run-review"
$root="$env:LOCALAPPDATA/SeneschalDirect121"
$bridge="$root/bridge.ps1"
$limits="$PWD/polyana/tools/dsh/vision02/live/investigation.json"
python -I -B -X utf8 "$PSScriptRoot/sheets.py" check
if($LASTEXITCODE){throw 'Invalid briefs'}
if(!$Send){return}
if((Test-Path $run) -or (Test-Path $packet) -or
   (Get-ChildItem "$env:LOCALAPPDATA/Comfy-Desktop/ComfyUI-Shared/output/Seneschal" -Filter "${Name}_*") -or
   (Get-ChildItem "$root/results" -Filter "$env:CODEX_THREAD_ID-direct-$Name-*")){throw 'Existing batch. Never repeat a paid job.'}
if(!(& $bridge doctor).ready){throw 'Official bridge unavailable'}
& "$km/launch.ps1" Server|Out-Null
$q=Invoke-RestMethod http://127.0.0.1:8193/queue
if($q.queue_running.count -or $q.queue_pending.count){throw 'Comfy queue busy'}
& "$km/five/run.ps1" prepare -Name $Name -Items "$PSScriptRoot/items.json" |Out-Null
python -I -B -X utf8 "$PSScriptRoot/sheets.py" $run
if($LASTEXITCODE){throw 'Invalid views'}
$terminal=@()
foreach($i in 1..7){
    $dir="$packet/case$i"
    $key="direct-$Name-$i"
    $reply=& $bridge submit -Key $key -TaskName "Устье · снаряжение 01 · v0.5 · $i" -TaskFile "$dir/task.txt" -Vision -InputFile "$dir/views.png" -ConstraintsFile $limits
    $job=$reply.job_id
    if(!$reply.accepted -or $reply.repeated -or $job -notmatch '^job-[a-f0-9]{32}$'){throw "Check status for $key"}
    Set-Content "$dir/job.txt" $job -NoNewline
    $folder="$root/state/jobs/$job"
    $watch=[IO.FileSystemWatcher]::new($folder,'result.json')
    try {
        $watch.EnableRaisingEvents=$true
        if(!(Test-Path "$folder/result.json")){
            $event=$watch.WaitForChanged([IO.WatcherChangeTypes]'Created,Renamed',7250000)
            if($event.TimedOut -and !(Test-Path "$folder/result.json")){throw "Check status for $key"}
        }
    } finally {$watch.Dispose()}
    $r=Get-Content "$folder/result.json" -Raw|ConvertFrom-Json
    if($r.job_id -ne $job -or $r.request_key -ne "$env:CODEX_THREAD_ID-$key" -or !$r.terminal -or
       $r.executor.provider -ne 'deepseek-official' -or $r.executor.model -ne 'deepseek-flash'){throw 'Job mismatch'}
    if($r.state -ne 'succeeded' -and $r.errors.code -notcontains 'MAX_OUTPUT_TOKENS'){throw "Check status for $key, $($r.errors.code)"}
    $terminal+=$r.state
}
$terminal|Group-Object|Select-Object Count,Name
