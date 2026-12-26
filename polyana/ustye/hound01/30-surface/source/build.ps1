# Run in a child PowerShell 7 process. All scene paths below are local.
param(
    [string]$Cage = '../10-master/v05/Hound.blend',
    [string]$Master = '../10-master/v05/sculpt3b/Master.blend',
    [string]$Motion = '../20-motion/v08',
    [string]$Output = 'replay',
    [string]$Blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe',
    [switch]$SkipProof
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
if ($Output -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]*$') { throw 'Output must be a short ASCII folder name.' }
if (Test-Path -LiteralPath $Output) { throw 'Use an unused output folder.' }
$Cage = (Resolve-Path -LiteralPath $Cage).Path
$Master = (Resolve-Path -LiteralPath $Master).Path
if (-not $SkipProof) { $Motion = (Resolve-Path -LiteralPath $Motion).Path }
New-Item -ItemType Directory -Path $Output | Out-Null
if (-not (Test-Path -LiteralPath 'temp')) { New-Item -ItemType Directory -Path temp | Out-Null }
$env:TEMP = (Resolve-Path -LiteralPath 'temp').Path
$env:TMP = $env:TEMP
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '2'
$flags = @('--background','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','1')
& "$PSScriptRoot/compile.cmd"
& $Blender @flags $Cage -P "$PSScriptRoot/atlas.py" -- $Output
& $Blender @flags $Cage -P "$PSScriptRoot/rings.py" -- $Output
& $Blender @flags $Master -P "$PSScriptRoot/relief.py" -- $Output
& 'work/bake.exe' "$Output/bake" 4096 256 sculpt
python -I -B -X utf8 "$PSScriptRoot/maps.py" $Output
if (-not $SkipProof) {
    & $Blender @flags $Master -P "$PSScriptRoot/preview.py" -- $Output 4k 1408 turn save head plates
    & $Blender @flags "$Motion/H/Hound.blend" -P "$PSScriptRoot/preview.py" -- $Output 4k 1408 stage-turn save plates turn head
    & $Blender @flags "$Output/Proof-Master.blend" -P "$PSScriptRoot/audit.py"
    & $Blender @flags "$Output/Proof-Hound-v08.blend" -P "$PSScriptRoot/audit.py" -- $Motion
    python -I -B -X utf8 "$PSScriptRoot/pack.py" "$Motion/M/Hound.glb" $Output
    & $Blender @flags -P "$PSScriptRoot/pack.py" -- "$Output/Hound-M-2k-v08.glb"
}
Write-Output "SURFACE_OK $Output"
