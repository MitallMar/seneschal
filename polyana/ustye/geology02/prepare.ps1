# Reuse the frozen Geology01 data, without touching its project or exports.
param([string]$Art='C:/Polyana/Dolya/art',[string]$Name='Geology02')
$ErrorActionPreference='Stop'
$prev="$Art/Geology01/Etude"
$lab="$Art/$Name"
$dst="$lab/Etude"
if(Test-Path $lab){throw 'Use a fresh destination'}
New-Item -ItemType Directory -Path $lab,$dst,"$lab/frames" | Out-Null
foreach($f in 'art','materials','people','props','kits','common.gd','cloth.gdshader','wood.gdshader','basin.gd','blocks.gd','stone.gdshader','lake.gdshader','earth.gdshader','lab.tscn'){
    Copy-Item -LiteralPath "$prev/$f" -Destination $dst -Recurse
}
foreach($id in 88,89,90,91,93){
    $card=Get-Content -Raw -Encoding utf8 -LiteralPath "$PSScriptRoot/../library/catalog/DI-00$id.json" | ConvertFrom-Json
    $v=$card.versions|Where-Object rev -eq 'v01'
    if(!$v){throw $id}
    foreach($part in $v.files|Where-Object role -eq 'model'){
        $src=Join-Path "$dst/kits" (Split-Path $part.path -Leaf)
        if((Get-FileHash $src).Hash -ne $part.sha256){throw $src}
    }
}
foreach($f in 'project.godot','export_presets.cfg'){
    (Get-Content -LiteralPath "$prev/$f" -Raw -Encoding utf8).Replace('Геологическая лаборатория · Старые озёра','Геологическая лаборатория 02').Replace('product_name="Геологическая лаборатория"','product_name="Геологическая лаборатория 02"') | Set-Content "$dst/$f" -Encoding utf8NoBOM
}
Copy-Item "$PSScriptRoot/*.gd","$PSScriptRoot/*.gdshader" $dst
