param([string]$Name='Stand01')
$ErrorActionPreference='Stop'
$s=Split-Path $PSScriptRoot
$g=Join-Path $s 'Etude'
if($Name -notmatch '^Stand\d{2}$'){throw 'Choose a new stand name'}
$dst=Join-Path $s $Name
if(Test-Path $dst){throw "Existing $Name"}
New-Item $dst -ItemType Directory|Out-Null
$include=@('actors','art','materials','people','props','rocks','geology','camp')
foreach($part in $include){Copy-Item -LiteralPath "$g/$part" -Destination $dst -Recurse}
$files=@('project.godot','fork.tscn','live.gd','stand_check.gd','still.gd','actors.gd','company.gd','fork.gd','grip.gd','performer.gd','arena.gd','cast.json','motioncheck.gd','ambush.gd','case.gd','capture.gd','camp.gd','arena_take.gd')
foreach($file in $files){
 Copy-Item -LiteralPath "$g/$file" -Destination $dst
 if(Test-Path "$g/$file.uid"){Copy-Item -LiteralPath "$g/$file.uid" -Destination $dst}
}
Copy-Item "$g/*.gdshader*" -Destination $dst
New-Item "$dst/animals" -ItemType Directory|Out-Null
foreach($subject in 'F03_v01_ink','F03_v01.grip','F05_v01','K01_v01','K01_sweep','M3_v01','M4_v02','M5_v01','M6_v01'){
 Copy-Item "$g/animals/$subject*" -Destination "$dst/animals"
}
if(Test-Path "$dst/.godot"){throw 'Unexpected imported data'}
$manifest=foreach($item in Get-ChildItem $dst -Recurse -File){
 $local=[IO.Path]::GetRelativePath($dst,$item.FullName)
 $hash=(Get-FileHash $item.FullName).Hash
 if($hash -ne (Get-FileHash "$g/$local").Hash){throw 'Copy differs'}
 [pscustomobject]@{File=$local;Bytes=$item.Length;SHA256=$hash}
}
$manifest|Export-Csv "$s/checks/$Name-inventory.csv" -Encoding utf8
"Files without cache $($manifest.Count)"
& "$s/run.ps1" -Mode import -Label "$Name-Fresh" -Project $Name -Seconds 180
& "$s/run.ps1" -Mode smoke -Label "$Name-Fresh" -Project $Name -Seconds 20
& "$s/run.ps1" -Mode check -Scene res://motioncheck.gd -Label "$Name-Motion" -Project $Name -Orders K01_v01,M3_v01,M4_v02,M5_v01,M6_v01,F05_v01 -Seconds 45
& "$s/run.ps1" -Mode check -Scene res://stand_check.gd -Label "$Name-Controls" -Project $Name -Seconds 60
& "$s/run.ps1" -Mode shoot -Scene res://stand_check.gd -Label "$Name-Controls" -Project $Name -Seconds 120
