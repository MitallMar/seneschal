# One independent sampler per device. Keep absent GPU counters blank.
param([int]$RootProcess, [string]$OutDir)
$ErrorActionPreference = 'Stop'
$known = @($RootProcess)
$writer = [IO.StreamWriter]::new((Join-Path $OutDir 'memory.csv'), $false)
try {
    $writer.WriteLine('tick,name,pid,rss,peak,dedicated')
    while (!(Test-Path -LiteralPath "$OutDir/end")) {
        $all = Get-CimInstance Win32_Process -Property Name,ProcessId,ParentProcessId,WorkingSetSize,PeakWorkingSetSize
        if (!($all.ProcessId -contains $RootProcess)) {break}
        do {
            $new = @($all | Where-Object { $_.ParentProcessId -in $known -and $_.ProcessId -notin $known })
            if ($new.Count) { $known += $new.ProcessId }
        } while ($new.Count)
        $gpu = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory
        $now = [datetime]::UtcNow.Ticks
        foreach ($p in $all) {
            if ($p.ProcessId -notin $known) {continue}
            $used = ($gpu | Where-Object Name -Like "pid_$($p.ProcessId)_*" | Measure-Object DedicatedUsage -Sum).Sum
            $writer.WriteLine("$now,$($p.Name),$($p.ProcessId),$($p.WorkingSetSize),$($p.PeakWorkingSetSize),$used")
        }
        $writer.Flush()
        Start-Sleep -Milliseconds 120
    }
} finally {
    $writer.Dispose()
}
