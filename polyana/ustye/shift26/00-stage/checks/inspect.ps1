param([string[]]$Files,[string]$Out,[int]$Columns=2,[int]$W=560,[int]$H=410,[float]$Zoom=1.0,[float]$AnchorX=0.5,[float]$AnchorY=0.5,[string]$Paper='#d0ceca')
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$rows=[Math]::Ceiling($Files.Count/$Columns)
$b=[Drawing.Bitmap]::new($W*$Columns,$H*$rows)
$canvas=[Drawing.Graphics]::FromImage($b)
$canvas.Clear([Drawing.ColorTranslator]::FromHtml($Paper))
$canvas.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$canvas.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::HighQuality
for($i=0;$i -lt $Files.Count;$i++){
 $p=[Drawing.Image]::FromFile($Files[$i])
 $x=($i % $Columns)*$W
 $y=[int][Math]::Floor($i/$Columns)*$H
 $canvas.SetClip([Drawing.Rectangle]::new($x,$y,$W,$H))
 $k=[Math]::Min($W/$p.Width,$H/$p.Height)*$Zoom
 $canvas.DrawImage($p,[Drawing.RectangleF]::new($x+$W*.5-$k*$p.Width*$AnchorX,$y+$H*.5-$k*$p.Height*$AnchorY,$p.Width*$k,$p.Height*$k))
 $p.Dispose()
}
$canvas.Dispose()
$b.Save($Out,[Drawing.Imaging.ImageFormat]::Png)
$b.Dispose()
