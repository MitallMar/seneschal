[CmdletBinding()]
param([string]$Project='C:/Polyana/_work/Ustye/WickTactics01/project',
      [string]$Assets='C:/Polyana/_work/Ustye/Action01/release-project')
$ErrorActionPreference='Stop'
$Project=[IO.Path]::GetFullPath($Project)
$Assets=(Resolve-Path -LiteralPath $Assets).Path
$base=(Resolve-Path -LiteralPath "$PSScriptRoot/../game").Path
$marker=Join-Path $Project '.wick-tactics'
if ((Test-Path -LiteralPath $Project) -and (Get-ChildItem -Force -LiteralPath $Project) -and
    (!(Test-Path -LiteralPath $marker) -or (Get-Content -LiteralPath $marker -Raw).Trim() -ne 'WickTactics01')) {throw 'Use a new empty directory'}
if ((Get-FileHash -LiteralPath "$Assets/level.bin").Hash -ne '694408A87CD4ED829CB52BE743AD1AA971B09BDAFE83B395EAB3D26DA3B44962') {throw 'Expected Action01 release, layer 3262/I'}
function Copy-WickSource([string]$From,[string]$Name) {
    $inFile=Join-Path $From $Name
    $dest=Join-Path $Project $Name
    if ((Test-Path -LiteralPath $dest) -and ((Get-FileHash -LiteralPath $dest).Hash -eq (Get-FileHash -LiteralPath $inFile).Hash)) {return}
    [void][IO.Directory]::CreateDirectory((Split-Path -Parent $dest))
    Copy-Item -LiteralPath $inFile -Destination $dest
}
[void][IO.Directory]::CreateDirectory($Project)
'WickTactics01' | Set-Content -LiteralPath $marker -Encoding ascii
foreach($name in 'actors.gd','battle.gd','landmarks.gd','ground.gd','foley.gd','paint.gd','terrain.gd','main.tscn','export_presets.cfg') {Copy-WickSource $base $name}
foreach($dir in 'terrain','actors','sounds','ui') {
    foreach ($f in Get-ChildItem -LiteralPath "$Assets/$dir" -File) {
        if ($f.Extension -in '.glb','.jpg','.wav','.webp','.png') {Copy-WickSource $Assets "$dir/$($f.Name)"}
    }
}
foreach($dir in 'terrain','actors') {
    foreach ($f in Get-ChildItem -LiteralPath "$base/$dir" -File) {
        if ($f.Extension -in '.gd','.gdshader','.gdshaderinc') {Copy-WickSource $base "$dir/$($f.Name)"}
    }
}
Copy-WickSource $Assets level.bin
$scene=Join-Path $PSScriptRoot 'scene'
foreach ($f in Get-ChildItem -LiteralPath $scene -File -Recurse) {
    if ($f.Extension -in '.gd','.godot','.gdshader') {Copy-WickSource $scene ([IO.Path]::GetRelativePath($scene,$f.FullName))}
}
Write-Output "WICK_STAGE $Project"
