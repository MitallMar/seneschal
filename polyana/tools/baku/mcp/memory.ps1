param([int]$Editor,[int]$Server,[string]$Out)
$ErrorActionPreference = 'Stop'
$roots = @{$Editor='editor'; $Server='server'}
$writer = [IO.StreamWriter]::new("$Out/memory.csv")
try {
    $writer.WriteLine('ms,tree,pid,name,ram,vram')
    while (!(Test-Path "$Out/stop")) {
        $all = Get-CimInstance Win32_Process -Property Name,ProcessId,ParentProcessId,WorkingSetSize
        do {
            $new = @($all | Where-Object { $roots.ContainsKey([int]$_.ParentProcessId) -and !$roots.ContainsKey([int]$_.ProcessId) })
            foreach ($child in $new) { $roots[[int]$child.ProcessId] = $roots[[int]$child.ParentProcessId] }
        } while ($new.Count)
        $gpu = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory
        $now = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
        foreach ($p in $all) {
            $tree = $roots[[int]$p.ProcessId]
            if (!$tree) {continue}
            $used = ($gpu | Where-Object Name -Like "pid_$($p.ProcessId)_*" | Measure-Object DedicatedUsage -Sum).Sum
            $writer.WriteLine("$now,$tree,$($p.ProcessId),$($p.Name),$($p.WorkingSetSize),$used")
        }
        $writer.Flush()
        Start-Sleep -Milliseconds 120
    }
} finally { $writer.Dispose() }
