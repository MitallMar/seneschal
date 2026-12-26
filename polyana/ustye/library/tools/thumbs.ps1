# Use a private Godot 4.8 console executable, an unused folder and a selected inventory.
param([Parameter(Mandatory)][string]$Godot,[Parameter(Mandatory)][string]$Out,
      [Parameter(Mandatory)][string]$Art,[string]$Catalog=(Join-Path (Split-Path $PSScriptRoot) 'catalog'),[string[]]$Only=@())
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if(!(Test-Path -LiteralPath (Join-Path (Split-Path $Godot) '_sc_')) -or (Test-Path $Out) -or $Out -match '\s'){throw 'Private Godot and new ASCII folder without spaces required'}
New-Item -ItemType Directory -Path "$Out/project","$Out/tmp","$Out/images" | Out-Null
$Out=(Resolve-Path $Out).Path
$env:TMP=$env:TEMP="$Out/tmp"
Copy-Item "$PSScriptRoot/thumbs.gd" "$Out/project/"
("config_version=5"+[char]10+"[application]"+[char]10+'config/name="Dolya Library Previews"') | Set-Content -Encoding utf8 "$Out/project/project.godot"
python -I -B -X utf8 "$PSScriptRoot/thumbs.py" $Art $Catalog "$Out/plan.json" @Only
$opt=@('--audio-driver','Dummy','--path',"$Out/project",'--windowed','--single-window','--position','-3800,-2400','--resolution','640x480','--disable-vsync','--log-file',"$Out/capture.log",'--script','res://thumbs.gd','--',"$Out/plan.json","$Out/images")
$proc=Start-Process -FilePath $Godot -ArgumentList $opt -WindowStyle Hidden -RedirectStandardOutput "$Out/capture.out" -RedirectStandardError "$Out/capture.err" -PassThru
if(!$proc.WaitForExit(360000)){$proc.Kill($true);throw 'Capture timeout'}
$proc.WaitForExit()
$proc.ExitCode|Set-Content "$Out/capture.exit"
Get-Content "$Out/capture.out" -Tail 4
if($proc.ExitCode -or (Get-Item "$Out/capture.err").Length -or !(Select-String -Quiet -LiteralPath "$Out/capture.out" -Pattern '^RESULT PASS')){
    Get-Content "$Out/capture.err" -First 12
    throw "Preview failed in $Out"
}
