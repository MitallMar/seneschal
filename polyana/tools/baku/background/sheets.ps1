# Compose only from the actual control frames, retaining 1:1 scale in the full sheets.
param([Parameter(Mandatory)][string]$Run)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$root = (Resolve-Path -LiteralPath $Run).Path
$font = [Drawing.Font]::new('Segoe UI', 26, [Drawing.FontStyle]::Bold, [Drawing.GraphicsUnit]::Pixel)
$small = [Drawing.Font]::new('Segoe UI', 22, [Drawing.FontStyle]::Regular, [Drawing.GraphicsUnit]::Pixel)
$ink = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(234,238,245))
$accent = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(123,218,191))
$tile = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(54,58,66))
$views = 'Front','Quarter','Profile'
$stages = 'A','B','R'
$captions = 'A    /    исходная форма','B    /    Probe +0,005','A′    /    после отката'
foreach ($device in 'CPU','GPU') {
    $label = if ($device -eq 'GPU') { 'OptiX    /    RTX 5070 Ti' } else { 'CPU    /    Ryzen 7 7700' }
    $sheet = [Drawing.Bitmap]::new(2384,2520)
    $g = [Drawing.Graphics]::FromImage($sheet)
    $g.Clear([Drawing.Color]::FromArgb(25,28,34))
    $g.TextRenderingHint = 'AntiAliasGridFit'
    $g.DrawString('ОРК    /    FUSION 02   ·   V08', $font, $ink, 28, 22)
    $g.DrawString('Blender 5.2.1    /    Python    ·    Cycles    /    16', $small, $ink, 807, 25)
    $g.DrawString($label, $font, $accent, 1585, 22)
    for ($i=0; $i -lt 3; $i++) {
        $x = 30 + 778*$i
        $g.DrawString($captions[$i], $font, $accent, $x, 84)
        for ($j=0; $j -lt 3; $j++) {
            $y = 138 + 778*$j
            $path = Join-Path $root "${device}_$($stages[$i])_$($views[$j]).png"
            $frame = [Drawing.Image]::FromFile($path)
            $g.FillRectangle($tile, $x, $y, 768, 768)
            $dest = [Drawing.Rectangle]::new($x,$y,768,768)
            $g.DrawImage($frame,$dest,0,0,768,768,[Drawing.GraphicsUnit]::Pixel)
            $frame.Dispose()
            $g.DrawString($views[$j], $small, $ink, $x+12, $y+10)
        }
    }
    $g.DrawString('Front  0°     /     Quarter  45°     /     Profile  90°                                     768 × 768     ·     AgX     ·     seed 42', $small, $ink, 30, 2476)
    $g.Dispose()
    $sheet.Save((Join-Path $root "$device.png"), [Drawing.Imaging.ImageFormat]::Png)
    $preview = [Drawing.Bitmap]::new(1192,1260)
    $g = [Drawing.Graphics]::FromImage($preview)
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.DrawImage($sheet,0,0,1192,1260)
    $g.Dispose()
    $preview.Save((Join-Path $root "$device-preview.png"), [Drawing.Imaging.ImageFormat]::Png)
    $preview.Dispose()
    $sheet.Dispose()
}
foreach ($item in $font,$small,$ink,$accent,$tile) { $item.Dispose() }
