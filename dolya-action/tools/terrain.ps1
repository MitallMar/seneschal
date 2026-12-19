# Stage local Concept01 assets into an isolated copy of the game.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Project,
    [string]$Study = 'C:/Polyana/Dolya/art/Concept01/Этюд'
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath "$Project/project.godot")) {throw "Missing game copy at $Project"}
$out = Join-Path $Project 'terrain'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$assets = @(
    foreach ($shape in 'buttress','talus','comb','crown','gate','terraces') {"rocks/$shape.glb"}
    foreach ($map in 'diff','nor_gl','rough') {
        "materials/gravelly_sand_${map}_1k.jpg"
        "materials/rocky_trail_${map}_1k.jpg"
        "art/rock_face_03/rock_face_03_${map}_1k.jpg"
    }
)
foreach ($asset in $assets) {
    Copy-Item -LiteralPath (Join-Path $Study $asset) -Destination $out
}
# Godot headless import without the editor's 3D viewport misses mip generation.
foreach ($asset in ($assets | Where-Object { $_ -like '*.jpg' })) {
    $meta = Join-Path $out ((Split-Path $asset -Leaf) + '.import')
    if (-not (Test-Path -LiteralPath $meta)) {
        Set-Content -Encoding utf8 -LiteralPath $meta -Value @(
            '[remap]','importer="texture"','type="CompressedTexture2D"','[params]',
            'mipmaps/generate=true','detect_3d/compress_to=0'
        )
    } else {
        $current = Get-Content -Encoding utf8 -Raw -LiteralPath $meta
        $fixed = $current.Replace('mipmaps/generate=false','mipmaps/generate=true').Replace('detect_3d/compress_to=1','detect_3d/compress_to=0')
        if ($fixed -ne $current) { Set-Content -Encoding utf8 -LiteralPath $meta -Value $fixed -NoNewline }
    }
}
