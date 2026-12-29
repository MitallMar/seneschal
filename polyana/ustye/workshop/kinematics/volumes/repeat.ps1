# PowerShell 7. Run in an x64 Developer PowerShell (cl.exe).
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Art,
    [Parameter(Mandatory)][string]$Work,
    [string]$Python,
    [string]$Blender,
    [string]$Chrome,
    [switch]$Exact
)
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Work) { throw 'Choose a new research directory' }
$null = Get-Command cl.exe
if (!$Python) { $null = Get-Command uv }
$src = $PSScriptRoot
$Work = [IO.Path]::GetFullPath($Work,$PWD.Path)
$null = New-Item -ItemType Directory -Path "$Work/input"
$catalog = Get-Content -Raw -Encoding utf8 -LiteralPath "$src/../../../library/catalog/DI-0001.json" | ConvertFrom-Json
$v = $catalog.versions | Where-Object rev -EQ 'v11'
foreach ($f in $v.files | Where-Object slot -In glb,motion,proof) {
    $from = Join-Path $Art $f.path
    if ((Get-FileHash -LiteralPath $from).Hash -ne $f.sha256) { throw "Wrong file for $($f.slot)" }
    Copy-Item -LiteralPath $from -Destination "$Work/input"
}
function Invoke-VolumeStep {
    $program = $args[0]
    $parameters = $args[1..($args.Count-1)]
    & $program @parameters
    if ($LASTEXITCODE) { throw "Stage failed with exit code $LASTEXITCODE" }
}
$py = $Python
if (!$py) {
    $py="$Work/.venv/Scripts/python.exe"
    Invoke-VolumeStep uv venv --python 3.12 "$Work/.venv"
    Invoke-VolumeStep uv pip install --python $py --only-binary :all: numpy==2.6.0 scipy==1.18.1 libigl==2.6.3 opencv-python-headless==5.1.0.95
}
Invoke-VolumeStep cl.exe /nologo /std:c++17 /O2 /EHsc /LD "$src/cross.cpp" "/Fo$Work/cross.obj" "/Fe$Work/cross.dll" /link "/IMPLIB:$Work/cross.lib"
foreach ($s in 'extract','fit','freeze','clips') {
    Invoke-VolumeStep $py -B -X utf8 "$src/$s.py" $Work
}
Invoke-VolumeStep $py -B -X utf8 "$src/surface.py" $Work forecast play
if ($Exact) { Invoke-VolumeStep $py -B -X utf8 "$src/audit.py" $Work forecast play }
Invoke-VolumeStep $py -B -X utf8 "$src/examples.py" $Work
if ($Blender) {
    Invoke-VolumeStep $Blender --background --factory-startup --disable-autoexec --threads 4 --python-exit-code 1 --python "$src/blender_check.py" -- $Work --full
    Invoke-VolumeStep $Blender --background --factory-startup --disable-autoexec --threads 4 --python-exit-code 1 --python "$src/blender_check.py" -- $Work --render frames
    foreach ($n in 'runTrot','start','miss','leapLeft360') {
        $pair = Invoke-VolumeStep $py -B -X utf8 "$src/../../../../tools/capture01/camera.py" "$Work/frames/$n-skin.png" --compare "$Work/frames/$n-pieces.png"
        if (!($pair | ConvertFrom-Json).same_pixel_map) { throw "Camera $n" }
    }
    Invoke-VolumeStep npm.cmd install --prefix "$Work/web" --no-audit --no-fund --ignore-scripts --save-exact playwright-core@1.66.1 three@0.160.0
    Invoke-VolumeStep $py -B -X utf8 "$src/viewer.py" $Work
    if ($Chrome) { Invoke-VolumeStep node "$src/viewtest.cjs" $Work $Chrome }
}
Invoke-VolumeStep $py -B -X utf8 "$src/score.py" $Work
