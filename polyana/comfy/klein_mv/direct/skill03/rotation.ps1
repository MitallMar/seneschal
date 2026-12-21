#requires -Version 7.0
param([switch]$Send)
$ErrorActionPreference='Stop'
$lab="$PWD/outputs/vision-skill03"
$bridge="$env:LOCALAPPDATA/SeneschalDirect121/bridge.ps1"
$limits="$PWD/polyana/tools/dsh/vision02/live/investigation.json"
$base=Get-Content "$PSScriptRoot/rotation.txt" -Raw
$cases=@(
    @('outputs/vision-skill03/base/case1','ustye-five01','tag'),
    @('outputs/vision-skill03/base/case2','ustye-five01','prong'),
    @('outputs/vision-skill03/base/case3','ustye-five01','pin'),
    @('outputs/gearblind02-packets/new/case3','gearblind02','greave')
)
foreach($c in $cases){
    $dir,$name,$id=$c
    $o=Get-Content "outputs/$name/items.json" -Raw|ConvertFrom-Json|Where-Object id -eq $id
    if(!$o -or $o.criteria.Count -ne 3){throw 'Bad case'}
    $task=$base.Trim()+"`n"+$o.name+"`n"+$o.criteria[1]
    $file="$lab/rotate-$id.txt"
    if(!(Test-Path $file)){Set-Content $file $task -NoNewline}
    if((Get-Content $file -Raw) -cne $task){throw 'Task mismatch'}
    $key="direct-vskill03-turn-$id"
    $record="$lab/rotate-$id.job"
    if($Send){
        if((Test-Path $record) -or (Test-Path "$env:LOCALAPPDATA/SeneschalDirect121/results/$env:CODEX_THREAD_ID-$key")){throw "Check $key, do not repeat"}
        $reply=& $bridge submit -Key $key -TaskName "Устье · поворот $id" -TaskFile $file -Vision -InputFile "$dir/views.png" -ConstraintsFile $limits
        if(!$reply.accepted -or $reply.repeated -or !$reply.job_id){throw "Check $key"}
        Set-Content $record $reply.job_id -NoNewline
    }
    $job=Get-Content $record -Raw
    if($job -notmatch '^job-[a-f0-9]{32}$'){throw 'Bad job'}
    $folder="$env:LOCALAPPDATA/SeneschalDirect121/state/jobs/$job"
    $watch=[IO.FileSystemWatcher]::new($folder,'result.json')
    try {
        $watch.EnableRaisingEvents=$true
        if(!(Test-Path "$folder/result.json")){
            $event=$watch.WaitForChanged([IO.WatcherChangeTypes]'Created,Renamed',7250000)
            if($event.TimedOut -and !(Test-Path "$folder/result.json")){throw "Check $key"}
        }
    } finally {$watch.Dispose()}
    $r=Get-Content "$folder/result.json" -Raw|ConvertFrom-Json
    if($r.job_id -ne $job -or $r.request_key -ne "$env:CODEX_THREAD_ID-$key" -or !$r.terminal -or
       $r.executor.provider -ne 'deepseek-official' -or $r.state -ne 'succeeded'){throw "Check $key"}
    Write-Output "$key complete $($r.duration_ms) ms, $($r.usage.total_tokens) tokens"
}
