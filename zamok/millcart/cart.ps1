param([Parameter(Mandatory)][string]$OutDir)
$ErrorActionPreference = 'Stop'
$env:BAKU_RUNTIME_DIR = 'C:/Polyana/Tools/Baku/runtime'
$ba = 'C:/Polyana/Tools/Baku/0.6.1/bin/ba.exe'
$dir = (Resolve-Path $OutDir).Path
if (Test-Path "$dir/cart-final.blend") { throw 'Choose an empty output folder' }
$s = 'millcart-' + [guid]::NewGuid().ToString('N')
$cfg = @{path=($dir.Replace('\','/') + '/cart-final.blend')} | ConvertTo-Json -Compress
& $ba --session $s session.reset
if ($LASTEXITCODE) {throw 'Cannot start Baku'}
try {
    & $ba --session $s script --params $cfg "$PSScriptRoot/cart.js"
    if ($LASTEXITCODE) {throw 'Cart build failed'}
} finally {
    & $ba --session $s session.shutdown
}
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b -t 4 --factory-startup --disable-autoexec "$dir/cart-final.blend" --python-exit-code 1 -P "$PSScriptRoot/cartQA.py"
if ($LASTEXITCODE) {throw 'Blender QA failed'}
