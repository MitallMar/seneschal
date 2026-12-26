param(
    [string]$Blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe',
    [string]$Output = 'repeat',
    [switch]$Fetch
)
$ErrorActionPreference = 'Stop'
if ($Output -notmatch '^[A-Za-z][A-Za-z0-9_-]*$') { throw 'Choose a new local subdirectory name.' }
Push-Location (Split-Path -Parent $PSScriptRoot)
$previousTmp = $env:TMP
$previousTemp = $env:TEMP
$previousBytecode = $env:PYTHONDONTWRITEBYTECODE
try {
    if (Test-Path -LiteralPath $Output) { throw 'Output exists. Choose another revision.' }
    $env:TMP = $env:TEMP = (New-Item -ItemType Directory -Path "$Output/tmp" -Force).FullName
    $env:PYTHONDONTWRITEBYTECODE = '1'
    $flags = @('--background','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','1')
    function Invoke-HoundBlender {
        & $Blender @flags @args
        if ($LASTEXITCODE -ne 0) { throw "Blender exited $LASTEXITCODE" }
    }
    if ($Fetch) {
        python -I -B -X utf8 source/fetch.py
        if ($LASTEXITCODE -ne 0) { throw 'Could not retrieve the donor.' }
    }
    Invoke-HoundBlender --python source/sample.py
    $art='../30-surface/v05'
    $base="$Output/v07"
    $fixed="$Output/v08"
    foreach ($root in @($base,$fixed)) {
        foreach ($tier in @('H','M','L')) {
            $extra=@()
            if ($root -eq $fixed) { $extra+=@('--plates') }
            if ($tier -ne 'H' -or $root -eq $fixed) { $extra+=@('--reference',"$base/H/motion.json") }
            Invoke-HoundBlender "$art/$tier.blend" --python source/export.py '--' "$root/$tier" --full @extra
            Invoke-HoundBlender --python source/reimport.py '--' "$root/$tier" --strict --sub 4
            if ($root -eq $fixed -or $tier -eq 'H') {
                Invoke-HoundBlender "$root/$tier/Hound.blend" --python source/plate_check.py
            }
        }
        python -I -B -X utf8 source/compare.py $root
        if ($LASTEXITCODE -ne 0) { throw "Animation mismatch at $root" }
    }
    Invoke-HoundBlender "$base/H/Hound.blend" --python source/contact.py
    Invoke-HoundBlender ../10-master/v04/matron/Hound.blend --python source/export.py '--' "$base/Matron" --only run bite --rest source/matron.json --scale 1.4266666666666667 --full
    Invoke-HoundBlender --python source/reimport.py '--' "$base/Matron" --strict --sub 4
    Invoke-HoundBlender "$art/Proof-Hound-v08.blend" --python source/control.py '--' "$fixed/Hound-Controls.blend"
    Invoke-HoundBlender "$fixed/Hound-Controls.blend" --python source/control_test.py
}
finally {
    $env:TMP = $previousTmp
    $env:TEMP = $previousTemp
    $env:PYTHONDONTWRITEBYTECODE = $previousBytecode
    Pop-Location
}
