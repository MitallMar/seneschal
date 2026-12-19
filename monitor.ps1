# Host runner. Invoke with -Start only after Windows has completed its restart.
param([switch]$Start)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $root 'run.log'
$errlog = Join-Path $root 'run.err'
$pidFile = Join-Path $root 'runner.pid'
$running = $false
if (Test-Path -LiteralPath $pidFile) {
    $runner = Get-Process -Id ([int](Get-Content -LiteralPath $pidFile -Raw)) -ErrorAction SilentlyContinue
    $running = $null -ne $runner -and $runner.ProcessName -match '^python'
}
if (Test-Path -LiteralPath $log) {
    Get-Item -LiteralPath $log | Select-Object Name,LastWriteTime,Length
    Get-Content -LiteralPath $log -Tail 6
    if (Test-Path -LiteralPath $errlog) { Get-Content -LiteralPath $errlog -Tail 4 }
    if ($running) { 'RUNNING' }
    elseif ((Get-Content -LiteralPath $log -Tail 1) -eq 'RATTLE_LAB_SUCCESS') { 'SUCCESS' }
    else { 'STOPPED. Inspect the logs before retrying.' }
    return
}
if ($running -or (Test-Path -LiteralPath $errlog)) { throw 'Check previous execution' }
if (!(Get-Service -Name vmcompute -ErrorAction SilentlyContinue)) {
    'WAITING for Windows restart and vmcompute'
    return
}
if (!$Start) { 'READY'; return }
if ((Get-PSDrive -Name C).Free -lt 120GB) { throw 'Check free space' }
$python = (Get-Command -Name python.exe -CommandType Application | Select-Object -First 1).Source
$proc = Start-Process -WindowStyle Hidden -FilePath $python -WorkingDirectory $PSScriptRoot -ArgumentList '-I -B -u -X utf8 run.py' -RedirectStandardOutput $log -RedirectStandardError $errlog -PassThru
Set-Content -LiteralPath $pidFile -Value $proc.Id
"Started PID $($proc.Id)"
