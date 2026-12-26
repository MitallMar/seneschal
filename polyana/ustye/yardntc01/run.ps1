# Rebuild in a new directory. Uses an existing RTXNTC installation and the checked Yard40 import cache.
param([Parameter(Mandatory)][string]$Out,
      [string]$Yard='C:/Polyana/Dolya/qa/Yard40',
      [string]$Godot='C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe',
      [string]$Ntc='C:/Polyana/Tools/RTXNTC/0.10.1b/bin/windows-x64/ntc-cli.exe',
      [string]$Python="$env:LOCALAPPDATA/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/.venv/Scripts/python.exe")
$ErrorActionPreference='Stop'
if(Test-Path -LiteralPath $Out){throw 'Use a new empty destination.'}
$Out=[IO.Path]::GetFullPath($Out)
if ($Out -match '\s'){throw 'Use a path without spaces for the Godot shortcut.'}
function Run-YardPython([string]$Name,[string[]]$Params) {
    & $Python -I -B -X utf8 "$PSScriptRoot/$Name.py" @Params
    if($LASTEXITCODE -ne 0){throw $Name}
}
function Run-YardGodot([string]$Name,[string[]]$Params,[string]$Success){
    $log="$Out/logs/$Name.log"
    & $Godot --audio-driver Dummy --path "$Out/bench" --rendering-method forward_plus --rendering-driver vulkan --resolution 1920x1080 --disable-vsync --quit-after 600 @Params *> $log
    if($LASTEXITCODE -ne 0 -or !(Select-String -Quiet -LiteralPath $log -Pattern $Success) -or (Select-String -Quiet -LiteralPath $log -Pattern 'ERROR:')){throw $log}
}
Run-YardPython stage @($Yard,$Out)
foreach($code in 'raw','bc','hq'){
    Run-YardGodot "extract_$code" @('--script','res://extract.gd','--',"$Out/mips",$code) "EXTRACTED $code 41"
}
Run-YardPython manifest @($Out,'raw')
Run-YardPython encode @($Out,$Ntc,'n4,n8')
Run-YardPython stand @($Out)
foreach($code in 'raw','bc','hq','n4','n8'){
    New-Item -ItemType Directory -Path "$Out/views/$code" | Out-Null
    Run-YardGodot "capture_$code" @('--','capture',$code,"$Out/views/$code") "YARD40_OK $code"
}
New-Item -ItemType Directory -Path "$Out/views/check" | Out-Null
Run-YardGodot 'switch' @('--','check','raw',"$Out/views/check") 'SWITCH_OK'
foreach($code in 'raw','bc','hq','n4','n8'){
    if((Get-FileHash -LiteralPath "$Out/views/check/$code.png").Hash -ne (Get-FileHash -LiteralPath "$Out/views/$code/forge.png").Hash){throw "Different image $code"}
}
Run-YardPython stats @($Out,$Yard)
Copy-Item -LiteralPath "$PSScriptRoot/index.html" -Destination "$Out/index.html"
node "$PSScriptRoot/test.cjs" $Out
if($LASTEXITCODE -ne 0){throw 'Gallery failed'}
$w=New-Object -ComObject WScript.Shell
$lnk=$w.CreateShortcut("$Out/Старый двор — NVIDIA NTC.lnk")
$lnk.TargetPath=$Godot.Replace('_console.exe','.exe')
$lnk.WorkingDirectory=$Out
$lnk.Arguments="--audio-driver Dummy --path $Out/bench --resolution 1920x1080 --position 290,144 --rendering-method forward_plus --rendering-driver vulkan -- view n8"
$lnk.Save()
