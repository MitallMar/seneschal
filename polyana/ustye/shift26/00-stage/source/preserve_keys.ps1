param([Parameter(Mandatory)][string]$Project,[Parameter(Mandatory)][string[]]$Files)
# Only animation-player optimization is disabled. Geometry and skin import settings stay as authored.
$ErrorActionPreference='Stop'
$root=Resolve-Path -LiteralPath (Join-Path $Project 'animals')
foreach($file in $Files) {
    if($file -notmatch '^F[0-9][0-9]_v[0-9]+[A-Za-z0-9_]*$'){throw "Unexpected file name $file"}
    $ini=Join-Path $root "$file.glb.import"
    $body=Get-Content -Encoding utf8 -Raw -LiteralPath $ini
    if($body -match '"optimizer/enabled": false'){continue}
    if(!$body.Contains('_subresources={}')){throw "Inspect existing import settings for $file"}
    $entry='_subresources={
"nodes": {
"PATH:AnimationPlayer": {
"optimizer/enabled": false
}
}
}'
    $body.Replace('_subresources={}',$entry).TrimEnd() | Set-Content -Encoding utf8 -LiteralPath $ini
    Write-Output "Preserving keys for $file"
}
