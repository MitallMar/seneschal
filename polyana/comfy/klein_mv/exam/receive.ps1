# Accept the terminal result of a specific job, once. Never run worker-provided code.
param([Parameter(Mandatory)][string]$Packet,[Parameter(Mandatory)][ValidateSet("plan","grade","recheck")][string]$Stage,
      [Parameter(Mandatory)][ValidatePattern('^job-[a-f0-9]{32}$')][string]$Job,
      [Parameter(Mandatory)][ValidatePattern('^[a-z0-9_-]+$')][string]$Name)
$ErrorActionPreference='Stop'
$folder="$env:LOCALAPPDATA\SeneschalBridge12\state\jobs\$Job"
$w=[IO.FileSystemWatcher]::new($folder,'result.json')
try {
    $w.EnableRaisingEvents=$true
    if (!(Test-Path -LiteralPath "$folder\result.json")){
        $ev=$w.WaitForChanged([IO.WatcherChangeTypes]'Created,Renamed',1240000)
        if ($ev.TimedOut){throw 'No final event. Check bridge status by key, do not resubmit.'}
        Start-Sleep -Seconds 2
    }
    $r=Get-Content -LiteralPath "$folder\result.json" -Raw -Encoding utf8|ConvertFrom-Json
    if($r.job_id -ne $Job -or $r.request_key -ne "$env:CODEX_THREAD_ID-$Name-$Stage" -or !$r.terminal){throw 'Unexpected job'}
    if($r.state -ne 'succeeded'){throw "Job failed: $($r.errors.code)"}
    $path=Join-Path $Packet "$Stage-answer.txt"
    if(Test-Path -LiteralPath $path){
        if((Get-Content -LiteralPath $path -Raw -Encoding utf8).Trim() -cne $r.answer.text.Trim()){throw 'Conflicting result'}
    } else {Set-Content -LiteralPath $path -Value $r.answer.text -Encoding utf8}
    [pscustomobject]@{seconds=($r.duration_ms/1000);usage=$r.usage}|ConvertTo-Json -Depth 4 | Set-Content -LiteralPath "$Packet\$Stage-usage.json" -Encoding utf8
    $r.usage|Select-Object uncached_input_tokens,cache_read_tokens,output_tokens,total_tokens|ConvertTo-Json -Compress
}finally{$w.Dispose()}
