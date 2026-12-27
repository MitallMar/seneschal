# PowerShell 7. Uses only unpacked ComfyUI and the experiment's private weights.
param(
    [ValidateSet('vace','fun')][string]$Model='vace',
    [ValidateSet('edge','thick','gray','static','sparse','keys','edgekeys','pin','five','free')][string]$Control='edge',
    [ValidateSet(0,10)][int]$Front=0,
    [ValidateSet(0,30)][int]$Angle=0,
    [int]$Seed=301277,
    [ValidateRange(1,80)][int]$Steps=22,
    [string]$Root='C:/Polyana/Dolya/qa/MoCap03',
    [string]$Prior='C:/Polyana/Dolya/qa/MoCap02',
    [string]$Comfy="$env:LOCALAPPDATA/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI",
    [switch]$UseStart,
    [switch]$OmitReference,
    [switch]$NoReadout
)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if ($Control -in 'keys','edgekeys','pin','five' -and $Model -eq 'fun'){throw 'Key masks are only for VACE.'}
if ($UseStart -and $Model -ne 'fun'){throw 'UseStart requires Fun Control.'}
$tag="$Model-$Control-$Seed-"+(Get-Date -Format 'yyyyMMdd-HHmmssfff')
$python=Join-Path $Comfy '.venv/Scripts/python.exe'
$reader=Join-Path $Prior '.venv/Scripts/python.exe'
$opts=@('--front',$Front,'--angle',$Angle,'--steps',$Steps,'--control',$Control,'--seed',$Seed)
if ($Model -eq 'fun') {$opts+='--fun'}
if ($UseStart) {$opts+='--start'}
if ($OmitReference) {$opts+='--no-reference'}
foreach($f in $python,"$Root/guide/reference.png","$Root/guide/forward.npz","$Root/guide/back.npz"){
    if (!(Test-Path -LiteralPath $f -PathType Leaf)){throw "Missing $f"}
}
if (!$NoReadout -and !(Test-Path -LiteralPath $reader)){throw "Missing $reader"}
Write-Output "Run $tag"
& $python -I -B -X utf8 "$PSScriptRoot/render.py" $Root $Comfy $tag @opts
if (!$NoReadout){
    & $reader -I -B -X utf8 "$PSScriptRoot/assess.py" $Root $Prior $tag
}
Write-Output "Results $Root/runs/$tag"
