# Install reviewed code outside the working tree. No elevation or saved password.
$ErrorActionPreference='Stop'
$root='C:/Polyana/Tools/Seneschal/DeepSeek/meter'
$task='Seneschal-DeepSeek-Stats'
$py=(Get-Command pythonw.exe).Source
$node=(Get-Command node.exe).Source
& $node -e "if(!require('node:zlib').zstdDecompressSync)process.exit(1)"
if($LASTEXITCODE){throw 'Node with Zstandard required'}
New-Item -ItemType Directory -Force -Path $root | Out-Null
foreach($file in 'meter.py','meter_core.py','read-session.cjs','report.html'){
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $root
}
Set-Content -LiteralPath "$root/node.txt" -Value $node -Encoding ascii
$action=New-ScheduledTaskAction -Execute $py -Argument "-B -X utf8 $root/meter.py sync" -WorkingDirectory $root
$trigger=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(5) -RepetitionInterval (New-TimeSpan -Minutes 5)
$user=New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
$settings=New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $task -Principal $user -Trigger $trigger -Action $action -Settings $settings -Force | Out-Null
Start-ScheduledTask -TaskName $task
