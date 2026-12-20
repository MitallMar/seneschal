# PowerShell 7. A dedicated ComfyUI profile, no dependency changes in Desktop.
param([ValidateSet("Krita","Comfy","Server","Stop")][string]$Mode="Comfy")
$ErrorActionPreference="Stop"
$root=Join-Path $env:LOCALAPPDATA 'Seneschal\Views'
$comfy=Join-Path $env:LOCALAPPDATA 'Comfy-Desktop\ComfyUI-Installs\ComfyUI\ComfyUI'
$shared=Join-Path $env:LOCALAPPDATA 'Comfy-Desktop\ComfyUI-Shared'
$base="http://127.0.0.1:8193"
function Get-ViewsServer {
    $tcp=Get-NetTCPConnection -LocalPort 8193 -State Listen -ErrorAction SilentlyContinue
    if (!$tcp) {return}
    $process=Get-CimInstance Win32_Process -Filter "ProcessId=$($tcp[0].OwningProcess)"
    $cmd=$process.CommandLine.Replace('/','\')
    if (!$cmd.Contains("$root\server") -or !$cmd.Contains('SeneschalMV')) {
        throw 'Port 8193 is occupied by a different program.'
    }
    return $process
}
$service=Get-ViewsServer
if ($Mode -eq "Stop") {
    if (!$service) {return}
    $queue=Invoke-RestMethod "$base/queue" -TimeoutSec 5
    if ($queue.queue_running.Count -or $queue.queue_pending.Count) {throw 'Queue busy. Wait until it is empty.'}
    Stop-Process -Id $service.ProcessId
    return
}
if (!$service) {
    $env:HF_HUB_OFFLINE='1'
    $env:HF_HUB_DISABLE_TELEMETRY='1'
    $env:PYTHONDONTWRITEBYTECODE='1'
    $env:PYTHONUTF8='1'
    $params=@('-B','-u','-X','utf8','main.py','--listen','127.0.0.1','--port','8193',
        '--base-directory',('"{0}\server"' -f $root),
        '--extra-model-paths-config',('"{0}\server\shared.yaml"' -f $root),
        '--input-directory',('"{0}\input"' -f $shared),
        '--output-directory',('"{0}\output"' -f $shared),
        '--cache-none','--disable-partner-nodes','--disable-auto-launch','--disable-all-custom-nodes',
        '--whitelist-custom-nodes','SeneschalMV','comfyui-tooling-nodes','ComfyUI_IPAdapter_plus',
        'comfyui-inpaint-nodes','comfyui_controlnet_aux')
    $p=Start-Process -FilePath "$comfy\.venv\Scripts\python.exe" -WindowStyle Hidden -WorkingDirectory $comfy -ArgumentList $params -PassThru -RedirectStandardError "$root\server-stderr.log" -RedirectStandardOutput "$root\server-stdout.log"
}
$ready=$false
foreach ($i in 1..90) {
    if ($p -and $p.HasExited) {throw "Startup failed. See $root\server-stderr.log"}
    try {
        $ready=[bool](Invoke-RestMethod "$base/object_info/SeneschalTurn" -TimeoutSec 2).SeneschalTurn
        if ($ready) {break}
    } catch {}
    Start-Sleep -Seconds 1
}
if (!$ready) {throw 'Local ComfyUI is not ready.'}
if ($Mode -eq 'Krita') {
    $env:QT_QPA_PLATFORM='windows'
    Start-Process -FilePath "$root\Krita\krita-x64-6.0.5\bin\krita.exe" -ArgumentList '--nosplash'
} elseif ($Mode -eq 'Comfy') {
    Start-Process $base
} else {Write-Output $base}
