param([Parameter(Mandatory)][string]$OutDir)
$ErrorActionPreference='Stop'
$env:BAKU_RUNTIME_DIR='C:/Polyana/Tools/Baku/runtime'
$ba='C:/Polyana/Tools/Baku/0.6.1/bin/ba.exe'
$dir=(Resolve-Path $OutDir).Path
if(Test-Path "$dir/gallery.blend"){throw 'Choose a new directory'}
$core=Get-Content "$PSScriptRoot/forge.js" -Raw
$head=$core.Substring(0,$core.IndexOf('// Pointed skull')).Replace('prev=d','prev=mul(d,-1)')
$tail=$core.Substring($core.IndexOf('let count=0'))
@($head; Get-Content "$PSScriptRoot/hall.js"; $tail) | Set-Content "$dir/build.js" -Encoding utf8
$s='vesper-hall-'+[guid]::NewGuid().ToString('N')
$cfg=@{path=($dir.Replace('\','/')+'/gallery.blend')}|ConvertTo-Json -Compress
& $ba --session $s session.reset
if($LASTEXITCODE){throw 'Baku reset'}
try {
    & $ba --session $s script --params $cfg "$dir/build.js"
    if($LASTEXITCODE){throw 'Baku build'}
} finally { & $ba --session $s session.shutdown }
