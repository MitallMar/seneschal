# Подготовка отдельной рабочей копии. В каталогах игры и художника Godot не запускается.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Work,
    [string]$Art,
    [string]$Gear,
    [string]$Pictures
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$dest = [IO.Path]::GetFullPath($Work)
$src = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../prototype')).Path
if ($dest.StartsWith($src, [StringComparison]::OrdinalIgnoreCase)) { throw 'Выберите отдельную рабочую папку' }
$mark = Join-Path $dest '.light-for-hall'
if (-not (Test-Path -LiteralPath $mark)) {
    if ((Test-Path -LiteralPath $dest) -and (Get-ChildItem -LiteralPath $dest -Force)) { throw 'Нужна новая пустая папка' }
    if (-not $Art) { throw 'При первом запуске нужен путь к художественному этюду Concept01' }
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    '1' | Set-Content -LiteralPath $mark -Encoding ascii
}
function Copy-PreviewPart([string]$From,[string]$Part) {
    $target = Join-Path $dest $Part
    $source = Join-Path $From $Part
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw "Нет исходника $Part" }
    $parent = Split-Path -Parent $target
    if (-not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Path $parent | Out-Null }
    if ((Test-Path -LiteralPath $target) -and ((Get-FileHash -LiteralPath $target).Hash -eq (Get-FileHash -LiteralPath $source).Hash)) { return }
    Copy-Item -LiteralPath $source -Destination $target -Force
}
if ($Art) {
    $Art = (Resolve-Path -LiteralPath $Art).Path
    $parts = @('still.gd','cloth.gdshader','plinth.gdshader','silt.gdshader','water.gdshader')
    foreach ($sub in 'rocks','props','people','materials','ui','art') {
        $parts += @(Get-ChildItem -LiteralPath (Join-Path $Art $sub) -Recurse -File |
            Where-Object Extension -In '.glb','.png','.jpg','.tres' |
            ForEach-Object { [IO.Path]::GetRelativePath($Art, $_.FullName) })
    }
    foreach ($f in $parts) { Copy-PreviewPart $Art $f }
    $parts | Sort-Object | ForEach-Object {
        (Get-FileHash -LiteralPath (Join-Path $Art $_)).Hash + '  ' + $_.Replace('\','/')
    } | Set-Content -LiteralPath (Join-Path (Split-Path $dest) 'art.sha256') -Encoding utf8
}
if ($Gear) {
    foreach ($n in 'gear.webp','cast.webp') {
        $p = Join-Path $Gear $n
        Copy-Item -LiteralPath $p -Destination (Join-Path $dest 'ui') -Force
    }
}
foreach ($s in Get-ChildItem -LiteralPath $src -Recurse -File) {
    if ($s.Extension -in '.gd','.gdshader','.tscn','.godot','.cfg') {
        Copy-PreviewPart $src ([IO.Path]::GetRelativePath($src, $s.FullName))
    }
}
if ($Pictures) {
    foreach ($f in 'atlas.png','ustye.png') { Copy-PreviewPart $Pictures $f }
}
"Проект подготовлен в $dest"
