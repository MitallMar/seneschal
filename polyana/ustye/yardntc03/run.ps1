param(
 [Parameter(Mandatory)][string]$Out,
 [string]$Prior='C:/Polyana/Dolya/qa/YardNTC01/runs/n8',
 [string]$Cli='C:/Polyana/Tools/RTXNTC/0.10.1b/bin/windows-x64/ntc-cli.exe',
 [string]$Godot='C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe'
)
$ErrorActionPreference='Stop'
if(Test-Path -LiteralPath $Out){throw 'Use a new folder'}
$Out=[IO.Path]::GetFullPath($Out)
foreach($folder in 'check','tables','logs'){New-Item -ItemType Directory -Path "$Out/$folder"|Out-Null}
python -I -B -X utf8 "$PSScriptRoot/caps.py" "$Out/tables/caps.json"
if($LASTEXITCODE -ne 0){throw 'Vulkan query'}
python -I -B -X utf8 "$PSScriptRoot/measure.py" "$Out" $Prior $Cli
if($LASTEXITCODE -ne 0){throw 'NTC'}
foreach($f in 'probe.cpp','probe.gd','probe.gdextension','project.godot'){Copy-Item -LiteralPath "$PSScriptRoot/$f" -Destination "$Out/check/$f"}
Push-Location "$Out/check"
try {
    & $Godot --audio-driver Dummy --headless --dump-gdextension-interface *> "$Out/logs/header.log"
    if($LASTEXITCODE -ne 0){throw 'header'}
    & $Godot --audio-driver Dummy --headless --dump-extension-api *> "$Out/logs/api.log"
    if($LASTEXITCODE -ne 0){throw 'API'}
    $api=Get-Content 'extension_api.json' -Raw |ConvertFrom-Json -AsHashtable
    foreach($check in @(@('RenderingServer','get_rendering_device',1405107940),@('RenderingDevice','get_driver_resource',501815484))){
        $method=($api.classes|Where-Object name -eq $check[0]).methods|Where-Object name -eq $check[1]
        if($method.hash -ne $check[2]){throw 'Wrong Godot ABI'}
    }
    $vs= & 'C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe' -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
    Import-Module (Join-Path $vs 'Common7/Tools/Microsoft.VisualStudio.DevShell.dll')
    Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
    & cl.exe /nologo /EHsc /LD /O2 /std:c++17 probe.cpp /Fe:probe.dll
    if($LASTEXITCODE -ne 0){throw 'compile'}
    & $Godot --audio-driver Dummy --path "$Out/check" --resolution 440x260 --rendering-method forward_plus --rendering-driver vulkan --quit-after 20 --script res://probe.gd *> "$Out/logs/device.log"
    if($LASTEXITCODE -ne 0 -or !(Select-String -Quiet -LiteralPath "$Out/logs/device.log" -Pattern 'YARD_GPU core=1 swapchain=1')){throw 'device'}
    Get-Content "$Out/logs/device.log" -Tail 6
} finally {
    Pop-Location
}
