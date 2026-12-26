# Rebuild from Yard40's imported resources and YardNTC01's trusted encoded files.
param([Parameter(Mandatory)][string]$Out,
 [string]$Yard='C:/Polyana/Dolya/qa/Yard40',
 [string]$Prior='C:/Polyana/Dolya/qa/YardNTC01',
 [string]$Godot='C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe',
 [string]$Python="$env:LOCALAPPDATA/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/.venv/Scripts/python.exe")
$ErrorActionPreference='Stop'
if(Test-Path -LiteralPath $Out){throw 'Use a new folder for the series'}
$Out=[IO.Path]::GetFullPath($Out)
if($Out -match '\s'){throw 'Use a path without spaces for launch parameters'}
function Invoke-YardScript([string]$Name,[string[]]$Params,[string]$Exe=$Python){
    & $Exe -I -B -X utf8 "$PSScriptRoot/$Name.py" @Params
    if($LASTEXITCODE -ne 0){throw $Name}
}
function Invoke-YardBuild([string]$Target){
    $log="$Out/logs/$Target.txt"
    & $Godot --headless --audio-driver Dummy --path "$Out/bench" --export-release "Windows Desktop" "$Out/$Target.exe" *> $log
    if($LASTEXITCODE -ne 0 -or (Select-String -Quiet -LiteralPath $log -Pattern 'ERROR:')){throw $log}
}
function Invoke-YardShots([string]$Target,[string]$Code,[string]$Action='capture'){
    $dir=if($Action -eq 'verify'){'check'}else{$Code}
    $pictures="$Out/views/$dir"
    New-Item -ItemType Directory -Path $pictures|Out-Null
    $log="$Out/logs/frame_$dir.log"
    $process=Start-Process -FilePath "$Out/$Target.exe" -WindowStyle Hidden -WorkingDirectory $Out -ArgumentList @('--audio-driver','Dummy','--log-file',$log,'--disable-vsync','--resolution','1920x1080','--position','296,168','--rendering-method','forward_plus','--rendering-driver','vulkan','--quit-after','700','--',$Action,$Code,$pictures) -Wait -PassThru
    if($process.ExitCode -ne 0 -or (Select-String -LiteralPath $log -Quiet -Pattern 'ERROR:') -or !(Select-String -LiteralPath $log -Quiet -Pattern 'YARD40_OK|SWITCH_OK')){throw $log}
}
Invoke-YardScript gen @($Yard,$Prior,$Out)
New-Item -ItemType Directory -Path "$Out/check/full" |Out-Null
& $Godot --audio-driver Dummy --path "$Out/bench" --rendering-method forward_plus --rendering-driver vulkan --resolution 576x192 --disable-vsync --quit-after 900 --script res://probe.gd -- "$Out/check/full" full *> "$Out/logs/probe.txt"
if($LASTEXITCODE -ne 0 -or !(Select-String -LiteralPath "$Out/logs/probe.txt" -Pattern 'PROBE_OK 112' -Quiet)){throw 'probe'}
Invoke-YardScript probecheck @($Out,$Prior)
Invoke-YardBuild Quarter
foreach($mode in 'raw','bc','hq','n4','n8','n8f'){Invoke-YardShots Quarter $mode}
Invoke-YardScript series @($Out)
Copy-Item -LiteralPath "$Out/bench/quarter.gd" -Destination "$Out/logs/first.gd"
Invoke-YardScript tune @($Out)
Invoke-YardBuild Live
foreach($mode in 'n4q','n8q','n8qf'){Invoke-YardShots Live $mode}
Invoke-YardShots Live bc verify
foreach($mode in 'bc','hq','n4','n8','n8f','n4q','n8q','n8qf'){
    if((Get-FileHash -LiteralPath "$Out/views/check/$mode.png").Hash -ne (Get-FileHash -LiteralPath "$Out/views/$mode/forge.png").Hash){throw "Different image $mode"}
}
Invoke-YardScript fast @($Out)
Invoke-YardScript measure @($Out,$Prior)
Copy-Item -LiteralPath "$PSScriptRoot/index.html" -Destination "$Out/index.html"
node "$PSScriptRoot/test.cjs" $Out
if($LASTEXITCODE -ne 0){throw 'Gallery failed'}
$w=New-Object -ComObject WScript.Shell
$lnk=$w.CreateShortcut("$Out/Старый двор — NTC Vulkan.lnk")
$lnk.TargetPath="$Out/Live.exe"
$lnk.WorkingDirectory=$Out
$lnk.Arguments='--audio-driver Dummy --resolution 1920x1080 --position 290,144 --rendering-method forward_plus --rendering-driver vulkan -- view n8q'
$lnk.Save()
