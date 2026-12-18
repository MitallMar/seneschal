# Windows task. Run only the installed, reviewed copy under the interactive user.
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$settings=Get-Content ./settings.json -Raw | ConvertFrom-Json
$env:Path="$(Split-Path $settings.node);$env:Path"
$env:CODEX_DSH_BRIDGE_STATE=Join-Path $PSScriptRoot 'state'
$server=$null
$worker=$null
function Write-EventLine($Message) {
    Add-Content ./service.log ("{0:o} {1}" -f [datetime]::UtcNow,$Message)
}
try {
    $bin=$settings.codex
    if (!(Test-Path -LiteralPath $bin)) {
        $bin=(Get-Command codex.exe -CommandType Application).Source
    }
    $socket="$PSScriptRoot/control-$([guid]::NewGuid().ToString('N').Substring(0,10)).sock".Replace('\','/')
    if ($socket.Length -gt 99 -or $socket -notmatch '^[A-Za-z]:/[A-Za-z0-9._/-]+$') { throw 'Unsupported local socket path' }
    $remote="unix://$socket"
    $server=Start-Process -FilePath $bin -ArgumentList "app-server --listen $remote" -WindowStyle Hidden -PassThru -RedirectStandardError "$PSScriptRoot/server.err" -RedirectStandardOutput "$PSScriptRoot/server.out"
    for($i=0;$i -lt 100 -and !(Test-Path $socket);$i++){
        if ($server.HasExited) {throw 'app-server exited'}
        Start-Sleep -Milliseconds 100
    }
    if (!(Test-Path $socket)) {throw 'local socket unavailable'}
    $patch=@(
        '- id: codex-dsh-bridge'
        "  name: '@local/codex-dsh-bridge'"
        '  config:'
        "    stateDir: $(ConvertTo-Json $env:CODEX_DSH_BRIDGE_STATE -Compress)"
        "    codexQueueCommand: $(ConvertTo-Json $bin -Compress)"
        "    codexQueueRemote: '$remote'"
        '    notificationCommandTimeoutMs: 30000'
        '    pollMs: 500'
    )
    $patch|Set-Content ./service.yml -Encoding utf8
    $argsLine='/d /s /c ""'+$settings.cli+'" --profile seneschal-bridge12 --patch service.yml --no-open --host 127.0.0.1 --port 0"'
    $worker=Start-Process -FilePath $env:ComSpec -ArgumentList $argsLine -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru -RedirectStandardError "$PSScriptRoot/host.err" -RedirectStandardOutput "$PSScriptRoot/host.out"
    @{server=$server.Id; worker=$worker.Id; started=[datetime]::UtcNow;socket=$socket}|ConvertTo-Json|Set-Content ./runtime.json
    Write-EventLine 'Started local queue and server'
    while(!$worker.HasExited -and !$server.HasExited){
        if(Test-Path ./stop.request){break}
        Start-Sleep -Seconds 2
    }
} catch {
    Write-EventLine $_.Exception.Message
    throw
} finally {
    if($worker -and !$worker.HasExited){ & taskkill.exe /PID $worker.Id /T /F |Out-Null }
    if($server -and !$server.HasExited){$server.Kill()}
    Write-EventLine 'Stopped'
}
