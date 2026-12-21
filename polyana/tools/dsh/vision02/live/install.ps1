#requires -Version 7.0
# Disposable test profile only. No submit, no write to the production installation.
param([Parameter(Mandatory)][string]$Final,[ValidateSet('sail','direct')][string]$Route='sail')
$ErrorActionPreference='Stop'
$dsh=(Resolve-Path "$PSScriptRoot/../..").Path
$manifest=Get-Content "$PSScriptRoot/../manifest.json" -Raw|ConvertFrom-Json -AsHashtable
foreach($item in $manifest.overlay_sha256.GetEnumerator()){
    if((Get-FileHash "$Final/$($item.Key)").Hash -ne $item.Value){throw "Wrong build: $($item.Key)"}
}
if((Get-FileHash "$PSScriptRoot/../$($manifest.patch)").Hash -ne $manifest.patch_sha256){throw 'Patch mismatch'}
$suffix=if($Route -eq 'direct'){'Direct121'}else{'Vision121'}
$provider=if($Route -eq 'direct'){'deepseek-official'}else{'hf-sail'}
$runtimeName="Seneschal$suffix"
$root="$env:LOCALAPPDATA/$runtimeName"
$name="Seneschal-$suffix"
$profileName=$name.ToLowerInvariant()
$folder="$HOME/.dsh/profiles/$profileName"
$plugin="$folder/node_modules/@local/codex-dsh-bridge"
$base="$HOME/.dsh/profiles/seneschal-bridge12/node_modules/@local/codex-dsh-bridge"
$cli="$env:LOCALAPPDATA/Programs/DeepSeek Harness/resources/runtime/cli/bin/dsh.cmd"
$shell="$env:SystemRoot/System32/WindowsPowerShell/v1.0/powershell.exe"
if((Test-Path $root) -or (Test-Path $folder) -or (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue)){throw 'Already installed'}
if($env:CODEX_THREAD_ID -notmatch '^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$'){throw 'Thread required'}
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
New-Item -ItemType Directory -Path $root|Out-Null
& icacls.exe $root /inheritance:r /grant:r ("*{0}:(OI)(CI)F" -f $identity.User.Value)|Out-Null
if($LASTEXITCODE){throw 'Private runtime folder required'}
Set-Content "$root/owner.txt" $env:CODEX_THREAD_ID
Copy-Item "$dsh/resolve-codex.ps1","$Final/bin/dsh-bridge.ps1","$dsh/meter.py","$dsh/meter_core.py" $root
@{node=(Get-Command node.exe).Source;cli=$cli}|ConvertTo-Json|Set-Content "$root/settings.json" -Encoding utf8BOM
(Get-Content "$dsh/bridge-host.ps1" -Raw).Replace('seneschal-bridge12',$profileName) |
    Set-Content "$root/bridge-host.ps1" -Encoding utf8BOM
$client=(Get-Content "$Final/project/bridge.ps1" -Raw).Replace('SeneschalBridge12',$runtimeName).Replace('Seneschal-Bridge12',$name).Replace('C:/DSHJobs/$qualified','$root/results/$qualified').Replace("'hf-sail'","'$provider'")
if($Route -eq 'direct'){
    $client=$client.Replace("'deepseek-official' -and", "'deepseek-official' -and `$health.default_model.model -eq 'deepseek-flash' -and")
    if(!$client.Contains("model -eq 'deepseek-flash'")){throw 'Missing direct model guard'}
}
$client.Replace('$thread=$env:CODEX_THREAD_ID',@'
$thread=$env:CODEX_THREAD_ID
if($thread -ne (Get-Content "$root/owner.txt" -Raw).Trim()){throw 'Wrong test thread'}
'@) | Set-Content "$root/bridge.ps1"
New-Item -ItemType Directory "$root/results"|Out-Null
& $cli --profile $profileName --from-default-profile web --dump-config |Out-Null
if($LASTEXITCODE){throw 'Profile setup failed'}
New-Item -ItemType Directory "$plugin/lib","$plugin/locale" -Force|Out-Null
foreach($file in 'cordis.patch.yml','icon.svg','README.md','locale/en.json','locale/ru.json'){
    Copy-Item "$base/$file" "$plugin/$file"
}
foreach($file in $manifest.overlay_sha256.Keys){
    if($file.StartsWith('plugin/')){Copy-Item "$Final/$file" "$plugin/$($file.Substring(7))"}
}
$appx="$plugin/lib/queue-appx.mjs"
(Get-Content $appx -Raw).Replace('SeneschalBridge12/',"$runtimeName/")|Set-Content $appx -NoNewline
& "$PSScriptRoot/sdk.ps1" -Plugin $plugin
# The trial is answer-only. Keep the candidate's actual attachment, sandbox and followup code.
$executor="$plugin/lib/dsh-executor.js"
$js=Get-Content $executor -Raw
$start=$js.IndexOf("    'Result reporting:'")
$end=$js.IndexOf("    '=== TASK ==='")
if($start -lt 0 -or $end -lt $start){throw 'Unexpected prompt'}
$js=$js.Substring(0,$start)+"    'Answer directly. No tools, files or reports.',`n"+$js.Substring($end)
$js=$js.Replace('    agent.followup({',@'
    if (agent.ctx.tools.getAll(agent).length !== 0) throw new Error('Test requires an empty tool registry')
    agent.followup({
'@)
if(!$js.Contains('agent.ctx.tools.getAll(agent)')){throw 'Missing tool guard'}
Set-Content $executor $js -NoNewline
@{name="dsh-profile-$profileName";private=$true;dependencies=@{'@local/codex-dsh-bridge'="link:$($plugin.Replace('\','/'))"};dsh=@{profile=@{bundles=@('@deepseek-ai/dsh-base','@deepseek-ai/dsh-web-app','@local/codex-dsh-bridge')}}}|ConvertTo-Json -Depth 6|Set-Content "$folder/package.json"
$routeConfig=Get-Content "$dsh/$Route.yml" -Raw
if($Route -eq 'sail'){
    $routeConfig=$routeConfig.Replace('            contextWindow:',"            input: [text, image]`n            contextWindow:")
}
$routeConfig.TrimEnd()+"`n"+(Get-Content "$PSScriptRoot/answer-only.yml" -Raw)|Set-Content "$folder/cordis.patch.yml"
$cfg=& $cli --profile $profileName --dump-config
if($LASTEXITCODE -or !($cfg -match 'id: codex-dsh-bridge') -or !($cfg -match "provider: $provider") -or !($cfg -match 'allow: \[\]')){throw 'Check composed profile'}
$action=New-ScheduledTaskAction -Execute $shell -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -File `"$root/bridge-host.ps1`"" -WorkingDirectory $root
$user=New-ScheduledTaskPrincipal -UserId $identity.Name -LogonType Interactive -RunLevel Limited
$settings=New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([timespan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $name -Action $action -Principal $user -Settings $settings|Out-Null
