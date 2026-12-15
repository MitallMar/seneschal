# PowerShell 7, existing dedicated session, base already opened.
param([string]$Run, [string]$Ba, [ValidateSet('CPU','GPU')]$Device)
$ErrorActionPreference = 'Stop'
$session = Get-Content "$Run/id"
$daemon = (Get-Content "$Run/info.json" -Raw | ConvertFrom-Json).pid
$dir = (Resolve-Path "$Run/baku").Path.Replace('\','/')
if ($session -notmatch '^orc-[0-9a-f]{32}$' -or !$daemon) {throw 'Expected dedicated Baku session'}
$live = & $Ba --session $session session.info | ConvertFrom-Json
if ($LASTEXITCODE -or $live.pid -ne $daemon -or $live.filepath.Replace('\','/') -ne "$dir/base.blend") {
    throw 'Wrong process or project'
}
$log = Join-Path (Resolve-Path $Run).Path $Device
New-Item -ItemType Directory $log | Out-Null
$job = Start-ThreadJob -ArgumentList $daemon,$log -ScriptBlock {
    param($daemon,$log)
    $ErrorActionPreference = 'Stop'
    $known = @($daemon)
    while (!(Test-Path "$log/end")) {
        $all = Get-CimInstance Win32_Process -Property Name,ProcessId,ParentProcessId,WorkingSetSize,PeakWorkingSetSize
        do {
            $new = @($all | Where-Object { $_.ParentProcessId -in $known -and $_.ProcessId -notin $known })
            if ($new.Count) { $known += $new.ProcessId }
        } while ($new.Count)
        $gpu = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory
        $now = [datetime]::UtcNow.Ticks
        foreach ($p in $all) {
            if ($p.ProcessId -notin $known) {continue}
            $used = ($gpu | Where-Object Name -Like "pid_$($p.ProcessId)_*" | Measure-Object DedicatedUsage -Sum).Sum
            "$now,$($p.Name),$($p.ProcessId),$($p.WorkingSetSize),$($p.PeakWorkingSetSize),$used" | Add-Content "$log/memory.csv"
        }
        Start-Sleep -Milliseconds 120
    }
}
function Invoke-OrcStep($op,$stage) {
    $label = "${Device}_$stage"
    $cfg = @{op=$op;device=$Device;label=$label;dir=$dir;height=$script:height} | ConvertTo-Json -Compress
    $watch = [Diagnostics.Stopwatch]::StartNew()
    $output = & $Ba --session $session script --params $cfg "$PSScriptRoot/round.js"
    $ms = $watch.Elapsed.TotalMilliseconds
    $output | Set-Content "$log/$stage-$op.json"
    if ($LASTEXITCODE) {throw "Failed at $label $op $output"}
    $reply = $output | ConvertFrom-Json
    [pscustomobject]@{stage=$stage;op=$op;ms=$ms;internal=$reply.summary.elapsed_ms;end=[datetime]::UtcNow.Ticks} |
        Export-Csv "$log/times.csv" -Append
    Write-Host $label $op $ms
    return $reply.result
}
try {
    $initial = Invoke-OrcStep check A
    $height = $initial.height
    if ($height -ne 1 -or $initial.moved -or $initial.modifiers.Count) {throw 'Unexpected base'}
    Invoke-OrcStep render A | Out-Null
    Invoke-OrcStep render A2 | Out-Null
    Invoke-OrcStep snapshot A | Out-Null
    & $Ba --session $session session.info | Set-Content "$log/device.json"
    if ($LASTEXITCODE) {throw 'session.info'}
    foreach ($suffix in '','1','2','3') {
        $variant = "B$suffix"
        $restored = "R$suffix"
        Invoke-OrcStep edit $variant | Out-Null
        $delta = Invoke-OrcStep check $variant
        if ($delta.moved -ne $initial.vertices -or $delta.raw[1] -ne $initial.raw[1]) {throw "Bad displacement $($delta.moved)"}
        Invoke-OrcStep render $variant | Out-Null
        if (!$suffix) {Invoke-OrcStep save $variant | Out-Null}
        Invoke-OrcStep rollback $restored | Out-Null
        $back = Invoke-OrcStep check $restored
        if ($back.evaluated[1] -ne $initial.evaluated[1] -or $back.modifiers.Count) {throw 'Bad restore'}
        Invoke-OrcStep render $restored | Out-Null
        if (!$suffix) {Invoke-OrcStep save $restored | Out-Null}
    }
} finally {
    New-Item "$log/end" -ItemType File | Out-Null
    Receive-Job $job -Wait -AutoRemoveJob
}
