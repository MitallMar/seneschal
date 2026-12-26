param([Parameter(Mandatory)][string]$Code,[Parameter(Mandatory)][string]$Version,[string]$Folder='движение',[string]$Author='20-motion',[string]$Alternate='')
$ErrorActionPreference='Stop'
$s=Split-Path $PSScriptRoot
$r=Split-Path $s
$p="$r/$Author/ready/$Code/$Folder/$Version"
if(!(Test-Path "$p/READY.md")){throw "Not ready $p"}
$g="$s/Etude/animals"
$ver=$Code+'_'+$Version+$Alternate
if(Test-Path "$g/$ver.glb"){throw 'Version already staged'}
New-Item $g -ItemType Directory -Force | Out-Null
$review="$r/90-review/$Code/$Folder-$Version"
python -I -B -X utf8 "$s/source/glbcheck.py" $review "$p/$Code.glb"
if($LASTEXITCODE -ne 0){throw 'GLB validation failed'}
foreach($pair in @(@("$Code.glb","$ver.glb"),@("anchors.json","$ver.json"))){
 if(Test-Path "$p/$($pair[0])"){
  Copy-Item -LiteralPath "$p/$($pair[0])" -Destination "$g/$($pair[1])"
  if((Get-FileHash "$p/$($pair[0])").Hash -ne (Get-FileHash "$g/$($pair[1])").Hash){throw 'Copy differs'}
 }
}
