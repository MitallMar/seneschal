# PowerShell 7.3+. Run with a fresh output directory containing inputs/ and SHA256SUMS.txt.
param(
    [Parameter(Mandatory)][string]$Blender,
    [Parameter(Mandatory)][string]$Root
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$b = (Resolve-Path -LiteralPath $Blender).Path
$d = $PSScriptRoot
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = (Resolve-Path (Join-Path $d '../m03')).Path
$f = @('--background','--factory-startup','--disable-autoexec','--python-exit-code','1')
$out = 'Orc_M04_B_Studio.blend'
$base = 'Orc_Smart_1_PBR.blend'

function Test-M04Copies {
    $items = @(Get-Content -LiteralPath 'SHA256SUMS.txt')
    if ($items.Count -ne 9) {throw 'Expected nine inputs'}
    foreach ($row in $items) {
        $hash,$file = $row -split '  ',2
        if ($file -ne [System.IO.Path]::GetFileName($file)) {throw $file}
        foreach ($dir in 'inputs','working') {
            if ((Get-FileHash -LiteralPath (Join-Path $dir $file)).Hash -ne $hash) {throw $file}
        }
    }
}

Push-Location -LiteralPath $Root
try {
    foreach ($path in @('working','frames','compare.html',$out)) {
        if (Test-Path -LiteralPath $path) {throw "Use a fresh output directory. Found $path"}
    }
    Copy-Item -LiteralPath inputs -Destination working -Recurse
    Test-M04Copies
    Push-Location working
    try {
        & $b @f -P "$d/read.py"
        python "$d/align.py"
        python "$d/landmarks.py"
        & $b @f -P "$d/rays.py" -- S L
        python "$d/depth.py" S L
        python "$d/palette.py"
        & $b @f $base -P "$d/studio.py" -- save $out
        & $b @f "../$out" -P "$d/check.py" -- final
        & $b @f -P "$d/measure.py" | Tee-Object -FilePath measures.log
        & $b @f "../$out" -P "$d/studio.py" -- color
        & $b @f "../$out" -P "$d/studio.py" -- clay S R M03 L G
        python "$d/sheet.py" M04_G 590 color_G
        python "$d/sheet.py" M04_clay 440 S R M03 L G
        python "$d/sheet.py" M04_depth 410 M03 L G
        python "$d/sheet.py" M04_size 500 size_Basis size_S
        python "$d/maps.py"
    } finally {Pop-Location}
    Copy-Item -LiteralPath "$d/compare.html" -Destination .
    Test-M04Copies
} finally {Pop-Location}
