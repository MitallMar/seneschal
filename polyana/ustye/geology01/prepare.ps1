param([string]$Root='C:/Polyana/Dolya/art',[string]$Name='Geology01')
$ErrorActionPreference='Stop'
$prev="$Root/Strata01/Etude"
$lab="$Root/$Name"
$dst="$lab/Etude"
if(Test-Path $lab){throw 'Use a fresh destination'}
New-Item -ItemType Directory -Path $lab,$dst,"$dst/kits","$lab/frames","$lab/source"|Out-Null
foreach($p in 'art','materials','people','props','cloth.gdshader','wood.gdshader'){
    Copy-Item "$prev/$p" $dst -Recurse
}
$lib=Join-Path $PSScriptRoot '../library/catalog'
foreach($id in 88..91){
    $card=Get-Content -Raw -Encoding utf8 -LiteralPath ("$lib/DI-{0:d4}.json" -f $id)|ConvertFrom-Json
    $v=$card.versions|Where-Object rev -eq 'v01'
    if(!$v){throw $id}
    foreach($part in $v.files|Where-Object role -eq 'model'){
        $src=Join-Path $Root $part.path
        if((Get-FileHash $src).Hash -ne $part.sha256){throw $src}
        Copy-Item $src "$dst/kits"
    }
}
$txt=Get-Content "$prev/still.gd" -Raw -Encoding utf8
$lines=@($txt.Substring(0,$txt.IndexOf('func _ready()')),$txt.Substring($txt.IndexOf('func look('),$txt.IndexOf('func build(')-$txt.IndexOf('func look(')),$txt.Substring($txt.IndexOf('func place('),$txt.IndexOf('func way(')-$txt.IndexOf('func place(')))
($lines -join [Environment]::NewLine) | Set-Content "$dst/common.gd" -Encoding utf8NoBOM
(Get-Content "$prev/project.godot" -Raw -Encoding utf8).Replace('Порода и жила 01','Геологическая лаборатория · Старые озёра').Replace('1920','1600').Replace('1080','900').Replace('window/stretch/aspect="expand"','window/stretch/aspect="keep"')|Set-Content "$dst/project.godot" -Encoding utf8NoBOM
(Get-Content "$prev/export_presets.cfg" -Raw -Encoding utf8).Replace('Порода и жила 01','Геологическая лаборатория')| Set-Content "$dst/export_presets.cfg" -Encoding utf8NoBOM
Copy-Item "$PSScriptRoot/*.gd","$PSScriptRoot/*.tscn","$PSScriptRoot/*.gdshader" $dst
python -I -B -X utf8 "$PSScriptRoot/arch.py" $lab
if($LASTEXITCODE){throw 'Sculta failed'}
