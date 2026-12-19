#requires -Version 7.0
param([Parameter(Mandatory)][string]$Build)
$ErrorActionPreference='Stop'
$root="$env:LOCALAPPDATA/SeneschalBridge12"
$profileName='seneschal-bridge12'
$folder="$HOME/.dsh/profiles/$profileName"
$name='Seneschal-Bridge12'
$cli="$env:LOCALAPPDATA/Programs/DeepSeek Harness/resources/runtime/cli/bin/dsh.cmd"
if ((Test-Path $root) -or (Test-Path $folder) -or (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue)) {
    throw 'Existing installation found. Refusing to overwrite.'
}
if ((Get-Content "$Build/plugin/package.json" -Raw|ConvertFrom-Json).version -ne '1.2.0' -or
    !(Select-String -Quiet -SimpleMatch 'codexQueueRemote' -Path "$Build/plugin/lib/notifications.js")) {throw 'Expected reviewed bridge with local resume support'}
$pwsh="$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
& $pwsh -NoProfile -NonInteractive -File "$PSScriptRoot/resolve-codex.ps1" | Out-Null
if($LASTEXITCODE){throw 'Codex desktop package unavailable'}
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
New-Item -ItemType Directory -Path $root|Out-Null
& "$env:SystemRoot/System32/icacls.exe" $root /inheritance:r /grant:r ("*{0}:(OI)(CI)F" -f $identity.User.Value) |Out-Null
if($LASTEXITCODE){throw 'Private runtime folder required'}
Copy-Item "$PSScriptRoot/bridge-host.ps1" $root
Copy-Item "$PSScriptRoot/resolve-codex.ps1" $root
Copy-Item "$Build/bin/dsh-bridge.ps1" $root
@{node=(Get-Command node.exe).Source;cli=$cli}|ConvertTo-Json|Set-Content "$root/settings.json" -Encoding utf8BOM
& $cli --profile $profileName --from-default-profile web --dump-config |Out-Null
if($LASTEXITCODE){throw 'Profile setup failed'}
New-Item -ItemType Directory -Path "$folder/node_modules/@local" -Force |Out-Null
Copy-Item "$Build/plugin" "$folder/node_modules/@local/codex-dsh-bridge" -Recurse
& "$PSScriptRoot/install-queue-appx.ps1" -Plugin "$folder/node_modules/@local/codex-dsh-bridge"
@{name='dsh-profile-seneschal-bridge12';private=$true;dependencies=@{'@local/codex-dsh-bridge'="link:$($Build.Replace('\','/'))/plugin"};dsh=@{profile=@{bundles=@('@deepseek-ai/dsh-base','@deepseek-ai/dsh-web-app','@local/codex-dsh-bridge')}}}|ConvertTo-Json -Depth 6|Set-Content "$folder/package.json"
Copy-Item "$PSScriptRoot/sail.yml" "$folder/cordis.patch.yml"
$cfg=& $cli --profile $profileName --dump-config
if($LASTEXITCODE -or !($cfg -match 'id: codex-dsh-bridge') -or !($cfg -match 'provider: hf-sail')){throw 'Wrong profile'}
$action=New-ScheduledTaskAction -Execute $pwsh -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -File `"$root/bridge-host.ps1`"" -WorkingDirectory $root
$user=New-ScheduledTaskPrincipal -UserId $identity.Name -LogonType Interactive -RunLevel Limited
$settings=New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([timespan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $name -Action $action -Principal $user -Settings $settings|Out-Null
