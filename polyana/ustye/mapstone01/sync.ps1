param([string]$Dst='C:/Polyana/Dolya/art/MapStone01/Etude')
$ErrorActionPreference='Stop'
if(!(Test-Path "$Dst/data.json") -or !(Select-String -Quiet -SimpleMatch 'Каменный затон' "$Dst/project.godot")){throw 'Wrong destination'}
Copy-Item "$PSScriptRoot/*.gd","$PSScriptRoot/*.tscn","$PSScriptRoot/*.gdshader" $Dst
# Keep the expression and parameter space of the verified Stone 02 shader.
$base=Split-Path (Split-Path $Dst)
$src=Get-Content -Raw -Encoding utf8 "$base/Geology02/Etude/marl.gdshader"
if(!$src.Contains('void fragment(){')){throw 'Unknown stone material'}
$adapt=Get-Content -Raw -Encoding utf8 "$PSScriptRoot/cut.inc"
$src.Replace('void fragment(){',$adapt).Replace('ALBEDO=base*(1.-damp*.34);','ALBEDO=base*(1.-damp*.34)*stone_bias;') | Set-Content "$Dst/stone.gdshader" -Encoding utf8NoBOM
(Get-Content -Raw -Encoding utf8 "$base/Geology02/Etude/pool.gdshader").Replace('uv.x+2.7','uv.x+4.0').Replace('ink*=.52','ink*=.72') | Set-Content "$Dst/pool.gdshader" -Encoding utf8NoBOM
