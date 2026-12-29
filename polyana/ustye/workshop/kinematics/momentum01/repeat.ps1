# Developer PowerShell 7 x64 (MSVC); run from polyana/ustye. Both output paths must be new.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Work,
    [Parameter(Mandatory)][string]$Result,
    [Parameter(Mandatory)][string]$Art,
    [Parameter(Mandatory)][string]$EarlyK02,
    [Parameter(Mandatory)][string]$Runtime,
    [Parameter(Mandatory)][string]$Blender,
    [Parameter(Mandatory)][string]$Chrome,
    [Parameter(Mandatory)][string]$NodeModules,
    [Parameter(Mandatory)][string]$Python
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
function Invoke-MomentumStep {
    param([string]$Tool, [Parameter(ValueFromRemainingArguments)][string[]]$Arguments)
    & $Tool @Arguments
    if ($LASTEXITCODE -ne 0) {throw "Failed: $Tool ($LASTEXITCODE)"}
}
function Invoke-MomentumScript {
    param([string]$Name, [Parameter(ValueFromRemainingArguments)][string[]]$Arguments)
    Invoke-MomentumStep $Python '-I' '-B' '-X' 'utf8' "$PSScriptRoot/$Name.py" $Work @Arguments
}
if ((Test-Path -LiteralPath $Work) -or (Test-Path -LiteralPath $Result)) {throw 'Use two new directories'}
$Work = [io.path]::GetFullPath($Work)
$Result = [io.path]::GetFullPath($Result)
if ($Work.TrimEnd('\','/') -eq $Result.TrimEnd('\','/')) {throw 'Work and result paths coincide'}
foreach ($file in @($Blender,$Python,$Chrome,"$EarlyK02/K02.glb","$EarlyK02/route.json",
      "$NodeModules/three/build/three.min.js","$NodeModules/playwright-core/package.json")) {
    if (!(Test-Path -LiteralPath $file -PathType Leaf)){throw "Missing $file"}
}
foreach ($cmd in @("node","cl.exe","ffmpeg")) {$null = Get-Command $cmd}
$null=New-Item -ItemType Directory -Path $Work, "$Work/tmp", "$Work/logs"
$previous=@{}
foreach ($key in @('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','PYTHONDONTWRITEBYTECODE','TEMP','TMP')){
    $previous[$key]=[Environment]::GetEnvironmentVariable($key,'Process')
}
try {
    $env:OPENBLAS_NUM_THREADS='1'
    $env:MKL_NUM_THREADS='1'
    $env:OMP_NUM_THREADS='1'
    $env:PYTHONDONTWRITEBYTECODE='1'
    $env:TEMP="$Work/tmp"
    $env:TMP="$Work/tmp"
    Push-Location $Work
    try {
        foreach ($key in 'cross','sections') {
            $source = if ($key -eq 'cross') {"$PSScriptRoot/../volumes/cross.cpp"} else {"$PSScriptRoot/sections.cpp"}
            Invoke-MomentumStep cl.exe /nologo /std:c++17 /O2 /EHsc /LD $source "/Fo$Work/$key.obj" "/Fe$Work/$key.dll" /link "/IMPLIB:$Work/$key.lib"
        }
    } finally {Pop-Location}
    Invoke-MomentumScript assets $Art $EarlyK02
    Invoke-MomentumScript series paired '--mode' axial
    Invoke-MomentumScript deliver $Result
    Invoke-MomentumScript import_check $Result $Runtime
    Invoke-MomentumScript audit_out $Result '--report' audit02
    Invoke-MomentumScript extra $Result
    Invoke-MomentumScript blender_check $Result $Blender '--batch' blender04
    foreach ($sp in 'hound','crab'){
        foreach ($key in 'original','scipy','momentum') {
            $target = "$Result/figures/$sp/$key"
            $null=New-Item -ItemType Directory -Path $target
            foreach ($name in 'contact.png','contact.png.frame.json'){
                Copy-Item -LiteralPath "$Work/blender04/$sp/$key/$name" -Destination $target
            }
        }
    }
    Invoke-MomentumScript benchmark '--reps' 12
    Invoke-MomentumScript end_to_end $Result '--reps' 3
    Invoke-MomentumScript viewer_data $Result "$NodeModules/three"
    Invoke-MomentumStep node "$PSScriptRoot/film.cjs" $Result $NodeModules $Chrome "$Work/webcheck" check
    Invoke-MomentumStep node "$PSScriptRoot/film.cjs" $Result $NodeModules $Chrome "$Work/frames01" movie
    Invoke-MomentumStep ffmpeg '-v' error '-framerate' 30 '-start_number' 0 '-i' "$Work/frames01/%05d.jpg" '-c:v' libx264 '-preset' fast '-crf' 15 '-pix_fmt' yuv420p '-threads' 6 '-movflags' '+faststart' '-an' '-n' "$Result/Comparison.mp4"
    Invoke-MomentumScript film_check $Result
    Invoke-MomentumStep node "$PSScriptRoot/proof.cjs" $Result $NodeModules $Chrome
    Invoke-MomentumScript verify $Result
    foreach ($name in 'verified.json','whole.json','timings.json','extra16.json'){
        Copy-Item -LiteralPath "$Work/$name" -Destination $Result
    }
    Copy-Item -LiteralPath "$PSScriptRoot/LOCAL.md" -Destination "$Result/README.md"
} finally {
    foreach ($key in $previous.Keys) {
        [Environment]::SetEnvironmentVariable($key,$previous[$key],'Process')
    }
}
