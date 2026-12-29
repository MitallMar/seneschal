param([Parameter(Mandatory=$true)][string]$Folder)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$frames = @{
    seeker = @('source/person.png',1.198)
    loop = @('source/G.png',1.5)
    spring = @('spring-rise.png',1.075)
    folded = @('bar-rest.png',1.375)
    fan = @('bar-fan.png',1.86)
    lash = @('bar-lash.png',1.30)
    loop01 = @('source/01.png',2.95)
    spring01 = @('source/02.png',2.75)
    bar01 = @('source/03.png',3.38)
}
function Write-Comparison([string]$File, [int]$W,[int]$H, [array]$Layouts) {
    $bmp=[Drawing.Bitmap]::new($W,$H)
    $g=[Drawing.Graphics]::FromImage($bmp)
    $effects=[Drawing.Imaging.ImageAttributes]::new()
    $silhouette=[Drawing.Imaging.ImageAttributes]::new()
    $mat=[Drawing.Imaging.ColorMatrix]::new()
    $mat.Matrix00=0; $mat.Matrix11=0; $mat.Matrix22=0
    $mat.Matrix40=0.1; $mat.Matrix41=0.16; $mat.Matrix42=0.16
    $silhouette.SetColorMatrix($mat)
    try {
        $g.Clear([Drawing.ColorTranslator]::FromHtml('#e8e3d6'))
        $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $g.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::HighQuality
        foreach($row in $Layouts) {
            $ppm=$row[0]
            $attrs=if ($row[1]) { $silhouette } else { $effects }
            foreach($item in $row[2]) {
                $id,$x,$y=$item
                $src,$meters=$frames[$id]
                $img=[Drawing.Bitmap]::new((Join-Path $Folder $src))
                try {
                    $iw=[math]::Round($meters*$ppm)
                    $ih=[math]::Round($iw*$img.Height/$img.Width)
                    $left=[math]::Round($W/2 + $x*$ppm - $iw/2)
                    $top=[math]::Round($row[3] + $y*$ppm - $ih/2)
                    $rect=[Drawing.Rectangle]::new($left,$top,$iw,$ih)
                    if ($left -ge $W -or ($left+$iw) -le 0 -or $top -ge $H -or ($top+$ih) -le 0) { throw "Off canvas $id in $File" }
                    $g.DrawImage($img,$rect,0,0,$img.Width,$img.Height,[Drawing.GraphicsUnit]::Pixel,$attrs)
                } finally { $img.Dispose() }
            }
        }
        $bmp.Save((Join-Path $Folder $File),[Drawing.Imaging.ImageFormat]::Png)
    } finally { $effects.Dispose();$silhouette.Dispose();$g.Dispose();$bmp.Dispose() }
}
$line=@(@('loop',-2.02,0),@('seeker',-.78,.00),@('spring',.28,.03),@('fan',1.79,.11))
$pair=@(@('folded',-1.42,.155),@('seeker',-.19,-.015),@('fan',1.31,.10))
Write-Comparison 'family.png' 1740 470 @(,(300,$false,$line,235))
Write-Comparison 'hedge.png' 1584 475 @(,(335,$false,$pair,219))
Write-Comparison 'game.png' 740 488 @(
    (124,$false,$line,90),
    (124,$true,$line,268),
    (72,$false,$line,389),
    (32,$false,$line,461)
)
$before=@(@('loop01',-2.46,0),@('seeker',-.54,0),@('spring01',.88,0),@('bar01',3.37,0))
$after=@(@('loop',-2.46,0),@('seeker',-.54,0),@('spring',.88,0),@('fan',3.37,.1))
Write-Comparison 'archive.png' 1792 906 @((185,$false,$before,270),(185,$false,$after,735))
$current=@(@('loop',-1.80,0),@('seeker',-.54,.00),@('spring',.53,.03),@('lash',1.85,.13))
Write-Comparison 'chosen-scale.png' 1696 476 @(,(312,$false,$current,238))
Write-Comparison 'chosen-distance.png' 704 484 @(
    (124,$false,$current,90),
    (124,$true,$current,265),
    (72,$false,$current,383),
    (32,$false,$current,457)
)
$last=@(@('loop',-2.46,0),@('seeker',-.54,0),@('spring',.88,0),@('lash',3.37,.13))
Write-Comparison 'revisions.png' 1792 906 @((185,$false,$before,270),(185,$false,$last,735))
