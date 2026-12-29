param([string]$Folder = $PSScriptRoot)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$old = @(
    @{ File='source/01.png'; Width=2.95; Center=1.32 }
    @{ File='source/person.png'; Width=1.198; Center=3.12 }
    @{ File='G.png'; Width=1.5; Center=4.37 }
)
function Write-Plate([string]$Name,[int]$Width,[int]$Height,[array]$Rows) {
    $canvas = [Drawing.Bitmap]::new($Width,$Height)
    $g = [Drawing.Graphics]::FromImage($canvas)
    try {
        $g.Clear([Drawing.ColorTranslator]::FromHtml('#e8e3d6'))
        $g.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $g.PixelOffsetMode = [Drawing.Drawing2D.PixelOffsetMode]::HighQuality
        foreach ($row in $Rows) {
            $scale = $row.Pixels
            foreach ($plate in $plates) {
                $img = [Drawing.Bitmap]::new((Join-Path $Folder $plate.File))
                $attrib = [Drawing.Imaging.ImageAttributes]::new()
                try {
                    $side = [math]::Round($plate.Width * $scale)
                    $x = [math]::Round($Width/2 + ($plate.Center-3.1)*$scale - $side/2)
                    $y = [math]::Round($row.Center - $side/2)
                    if ($row.Silhouette) {
                        $mat = [Drawing.Imaging.ColorMatrix]::new()
                        $mat.Matrix00=0; $mat.Matrix11=0; $mat.Matrix22=0
                        $mat.Matrix40=0.11; $mat.Matrix41=0.15; $mat.Matrix42=0.15
                        $attrib.SetColorMatrix($mat)
                    }
                    $g.DrawImage($img,[Drawing.Rectangle]::new($x,$y,$side,$side),0,0,$img.Width,$img.Height,[Drawing.GraphicsUnit]::Pixel,$attrib)
                } finally { $img.Dispose(); $attrib.Dispose() }
            }
        }
        $canvas.Save((Join-Path $Folder $Name),[Drawing.Imaging.ImageFormat]::Png)
    } finally { $g.Dispose(); $canvas.Dispose() }
}
$plates = @(
    @{ File='source/person.png'; Width=1.198; Center=-0.47 }
    @{ File='G.png'; Width=1.2; Center=0.56 }
    @{ File='source/person.png'; Width=1.198; Center=1.91 }
    @{ File='G.png'; Width=1.50; Center=3.09 }
    @{ File='source/person.png'; Width=1.198; Center=4.61 }
    @{ File='G.png'; Width=1.80; Center=5.94 }
)
Write-Plate 'sizes.png' 1680 382 @(@{Pixels=200; Center=195})
$plates=$old
foreach ($p in $plates){$p.Center+=0.41}
Write-Plate 'before-after.png' 1380 610 @(@{Pixels=245; Center=305})
$plates[0].File = 'E.png'
$plates[0].Width = 2.45
Write-Plate 'tail.png' 1380 610 @(@{Pixels=245; Center=305})
$plates = @(
    @{ File='source/person.png'; Width=1.198; Center=2.39 }
    @{ File='G.png'; Width=1.5; Center=3.60 }
)
Write-Plate 'far.png' 348 476 @(@{Pixels=128; Center=90},@{Pixels=128; Center=260; Silhouette=$true},@{Pixels=72; Center=385},@{Pixels=32; Center=451})
