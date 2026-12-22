#requires -Version 7.0
# Native Direct queue with a local terminal watcher, no per-step Codex wake.
param([Parameter(Mandatory)][ValidateRange(1,7)][int]$Item,
      [Parameter(Mandatory)][ValidateRange(0,3)][int]$Iteration,
      [switch]$BetaFour)
$ErrorActionPreference='Stop'
$runtime="$env:LOCALAPPDATA/SeneschalDirect121"
$state="$runtime/state"
$thread=$env:CODEX_THREAD_ID
if(!$thread -or $thread -ne (Get-Content "$runtime/owner.txt" -Raw).Trim()){throw 'Wrong owner'}
$key="$thread-direct-gear07b-$Item-$Iteration"
$dir="$PWD/outputs/gear07b/case$Item/v$Iteration"
$label="Устье · автономно $Item / $Iteration"
if($BetaFour){
    if($Iteration -ne 0){throw 'Only one review per beta sheet'}
    $key="$thread-direct-gear07beta-$Item"
    $dir="$PWD/outputs/gear07beta/beta4/case$Item"
    $label="Устье · MV Beta 4 · $Item"
}
$limits="$PWD/polyana/tools/dsh/vision02/live/investigation.json"
$result="$runtime/results/$key"
if(!(& "$runtime/bridge.ps1" doctor).ready){throw 'Official worker not ready'}
$lock=[Threading.Mutex]::new($false,'Local\SeneschalDirect121Submit')
if(!$lock.WaitOne(30000)){throw 'Busy'}
try {
    if((Test-Path $result) -or (Test-Path "$dir/job.txt")){throw 'Existing submission. Check status.'}
    & python -B -X utf8 "$runtime/meter.py" register $result $label
    if($LASTEXITCODE){throw 'Missing cost tracking'}
    $raw=& powershell.exe -NoProfile -File "$runtime/dsh-bridge.ps1" submit -StateDir $state -Key $key -TaskFile "$dir/task.txt" -InputFile "$dir/views.png" -Vision -Executor dsh -ResultDir $result -ConstraintsFile $limits
    $reply=$raw|ConvertFrom-Json
    if($LASTEXITCODE -or !$reply.ok -or !$reply.accepted -or $reply.repeated -or $reply.job_id -notmatch '^job-[a-f0-9]{32}$'){throw "Check submission status $($reply.error.code)"}
    $job=$reply.job_id
    Set-Content "$dir/job.txt" $job -NoNewline
} finally {$lock.ReleaseMutex();$lock.Dispose()}
$folder="$state/jobs/$job"
$watch=[IO.FileSystemWatcher]::new($folder,'result.json')
try {
    $watch.EnableRaisingEvents=$true
    if(!(Test-Path "$folder/result.json")){
        $event=$watch.WaitForChanged([IO.WatcherChangeTypes]'Created,Renamed',7250000)
        if($event.TimedOut -and !(Test-Path "$folder/result.json")){throw 'Check status. No repeat.'}
    }
} finally {$watch.Dispose()}
$r=Get-Content "$folder/result.json" -Raw|ConvertFrom-Json
if($r.job_id -ne $job -or $r.request_key -ne $key -or !$r.terminal -or
   $r.executor.provider -ne 'deepseek-official' -or $r.executor.model -ne 'deepseek-flash' -or
   $r.state -ne 'succeeded' -or $r.steps -ne 1){throw "Unexpected result. Check status $($r.errors.code)"}
