param([string]$Art='C:/Polyana/Dolya/art',[string]$Lab='MapStone01',
    [string]$Map='C:/Polyana/_work/Ustye/MapStone01/generated/3262-1.lyr')
$ErrorActionPreference='Stop'
$root="$Art/$Lab"
$prev="$Art/Geology02/Etude"
$dst="$root/Etude"
if(Test-Path $root){throw 'Use an unused destination'}
function Confirm-CardFile($id,$file){
    $card=Get-Content -Raw -Encoding utf8 -LiteralPath "$PSScriptRoot/../library/catalog/DI-$id.json" | ConvertFrom-Json
    $version=if($id -in '0080','0081','0082'){'1k'}elseif($id -in '0040','0041','0042'){'stand01'}else{'v01'}
    $v=$card.versions|Where-Object rev -eq $version
    if(!$v){throw "Missing $id $version"}
    $asset=@($v.files | Where-Object { $_.role -ne 'copy' -and (Split-Path $_.path -Leaf) -eq (Split-Path $file -Leaf) })
    if($asset.Count -ne 1 -or (Get-FileHash $file).Hash -ne $asset[0].sha256){throw $file}
}
New-Item -ItemType Directory -Path "$root/frames","$dst/people","$dst/kits","$dst/materials","$dst/art/rock_face_03" | Out-Null
python -I -B -X utf8 "$PSScriptRoot/slice.py" $Map "$dst/data.json"
if($LASTEXITCODE){throw 'LYR2'}
if((Get-FileHash "$dst/data.json").Hash -ne 'E7376B420D197E951BEA0A02F03395F458633A6C47EDD585C43CDC179A194392'){throw 'Slice mismatch'}
foreach($i in 0..8){
    $src="$prev/kits/r0$i.glb"
    Confirm-CardFile '0089' $src
    Copy-Item $src "$dst/kits"
}
foreach($src in Get-ChildItem "$prev/art/rock_face_03/*.jpg"){
    Confirm-CardFile '0080' $src.FullName
    Copy-Item $src.FullName "$dst/art/rock_face_03"
}
Copy-Item "$prev/art/rock_face_03/RockFace03.tres" "$dst/art/rock_face_03"
foreach($pair in @(@('0040','guard'),@('0041','scout'),@('0042','mage'))){
    $file="$prev/people/$($pair[1]).glb"
    Confirm-CardFile $pair[0] $file
    Copy-Item $file "$dst/people"
}
foreach($src in Get-ChildItem "$prev/materials/*.jpg"){
    $id=if($src.Name.StartsWith('gravelly')){'0081'}else{'0082'}
    Confirm-CardFile $id $src.FullName
    Copy-Item $src.FullName "$dst/materials"
}
Copy-Item "$prev/common.gd","$prev/cloth.gdshader","$prev/smoothed.gd" $dst
foreach($f in 'marl.gdshader','pool.gdshader'){
    Confirm-CardFile '0100' "$prev/$f"
}
foreach($f in 'project.godot','export_presets.cfg'){
    (Get-Content -Raw -Encoding utf8 "$prev/$f").Replace('Геологическая лаборатория 02','Доля искателя · Каменный затон').Replace('include_filter=""','include_filter="data.json"') | Set-Content "$dst/$f" -Encoding utf8NoBOM
}
& "$PSScriptRoot/sync.ps1" -Dst $dst
python -I -B -X utf8 "$PSScriptRoot/atlas.py" $Map "$root/atlas.png"
if($LASTEXITCODE){throw 'Locator map'}
Copy-Item "$PSScriptRoot/index.html" $root
