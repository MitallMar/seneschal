param([Parameter(Mandatory)][string]$Project,[Parameter(Mandatory)][string[]]$Files)
# Preserve motion keys, native rates and the literal M5_Loop name.
$ErrorActionPreference='Stop'
$root=Resolve-Path -LiteralPath (Join-Path $Project 'animals')
foreach($file in $Files) {
    if($file -notmatch '^([FK][0-9][0-9]|M[3-6])_v[0-9]+[A-Za-z0-9_]*$'){throw "Unexpected file name $file"}
    $ini=Join-Path $root "$file.glb.import"
    $body=Get-Content -Encoding utf8 -Raw -LiteralPath $ini
    if($file -in "M3_v01","M5_v01"){$body=$body.Replace("animation/fps=30","animation/fps=60")}
    if($file -eq "M5_v01"){$body=$body.Replace('nodes/use_name_suffixes=true','nodes/use_name_suffixes=false')}
    if($body -match '"optimizer/enabled": false'){
        if($body -ne (Get-Content -Encoding utf8 -Raw -LiteralPath $ini)){$body.TrimEnd() | Set-Content -Encoding utf8 -LiteralPath $ini}
        continue
    }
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
