#requires -Version 7.0
param([Parameter(Mandatory)][ValidateSet("old","new","base","trial")][string]$Series,
      [Parameter(Mandatory)][ValidateRange(1,5)][int]$First,
      [Parameter(Mandatory)][ValidateRange(1,5)][int]$Last,
      [switch]$Send)
$ErrorActionPreference='Stop'
$packet="$PWD/outputs/gearblind02-packets/$Series"
$run=if ($Series -eq 'old') {"$PWD/outputs/gearblind01"} else {"$PWD/outputs/gearblind02"}
$batch='gearblind02'
$brief="$PSScriptRoot/brief.txt"
if($Series -in 'base','trial'){
    $batch='vskill03'
    $packet="$PWD/outputs/vision-skill03/$Series"
    $run="$PWD/outputs/ustye-five01"
    if($Series -eq 'trial'){$brief="$PSScriptRoot/skill03/candidate.txt"}
}
$root="$env:LOCALAPPDATA/SeneschalDirect121"
$bridge="$root/bridge.ps1"
$limits="$PWD/polyana/tools/dsh/vision02/live/investigation.json"
if($First -gt $Last -or !(Test-Path "$packet/locked.json")){throw 'Missing lock or reversed interval'}
python -I -B -X utf8 "$PSScriptRoot/pack.py" $run $packet $brief
if($LASTEXITCODE){throw 'Inputs changed'}
if(!( & $bridge doctor ).ready){throw 'Expected isolated Direct 1.2.1'}
foreach($i in $First..$Last){
    $dir="$packet/case$i"
    $key="direct-$batch-$Series-$i"
    $record="$dir/job.txt"
    if($Send){
        if((Test-Path $record) -or (Test-Path "$root/results/$env:CODEX_THREAD_ID-$key")){throw "Check status for $key, do not repeat"}
        $reply=& $bridge submit -Key $key -TaskName "Устье · зрение $batch $Series $i" -TaskFile "$dir/task.txt" -Vision -InputFile "$dir/views.png" -ConstraintsFile $limits
        if(!$reply.accepted -or $reply.repeated -or !$reply.job_id){throw "Check status for $key"}
        $job=$reply.job_id
        Set-Content $record $job -NoNewline
    }else{
        $job=(& $bridge status -Key $key|ConvertFrom-Json).job
        if((Test-Path $record) -and $job -ne (Get-Content $record -Raw)){throw 'Conflicting job'}
        if(!(Test-Path $record)){Set-Content $record $job -NoNewline}
    }
    if($job -notmatch '^job-[a-f0-9]{32}$'){throw 'Invalid job'}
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
       $r.executor.provider -ne 'deepseek-official' -or $r.executor.model -ne 'deepseek-flash'){throw 'Wrong job or service'}
    if($r.state -ne 'succeeded'){throw "$key failed $($r.errors.code), inspect status"}
    Write-Output "$key complete $($r.duration_ms) ms, $($r.usage.total_tokens) tokens"
}
