$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$editorId = [int](Get-Content "$root/pid")
$start = Get-Date
while (((Get-Date) - $start).TotalMinutes -lt 28 -and (Get-Process -Id $editorId -ErrorAction SilentlyContinue) -and !(Test-Path "$root/stop")) {
    $ids = @(Get-Process UnrealEditor* -ErrorAction SilentlyContinue | ForEach-Object Id)
    $perf = nvidia-smi --query-gpu=memory.used,utilization.gpu,clocks.gr,power.draw --format=csv,noheader,nounits
    "$([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()),$($ids -join '+'),$perf" | Add-Content "$root/gpu.csv" -Encoding utf8
    Start-Sleep -Milliseconds 900
}
