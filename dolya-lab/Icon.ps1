# Windows icon with the same engraved entrance as the atlas header.
function New-AtlasIcon {
    param([Parameter(Mandatory)][string]$FileName)
    Add-Type -AssemblyName System.Drawing
    $sizes = @(16, 24, 32, 48, 64, 128, 256)
    $stream = [IO.MemoryStream]::new()
    $writer = [IO.BinaryWriter]::new($stream)
    try {
        $writer.Write([UInt16]0)
        $writer.Write([UInt16]1)
        $writer.Write([UInt16]$sizes.Count)
        $offset = 6 + 16 * $sizes.Count
        $data = [Collections.Generic.List[byte[]]]::new()
        foreach ($size in $sizes) {
            $image = [Drawing.Bitmap]::new($size,$size)
            $bytes = [IO.MemoryStream]::new()
            $g = [Drawing.Graphics]::FromImage($image)
            $ink = [Drawing.Pen]::new([Drawing.Color]::FromArgb(238,199,126),2.6)
            $background = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(18,34,38))
            try {
                $g.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
                $g.ScaleTransform($size / 56, $size / 56)
                $g.FillEllipse($background,0,0,56,56)
                $g.TranslateTransform(28,28)
                foreach ($points in @(
                    @(-4,19,-19,10,-19,-11,0,-22,19,-11,19,10,4,19),
                    @(-13,6,-13,-7,0,-15,13,-7,13,6,5,11),
                    @(-13,6,-6,10,-6,-3,0,-7,6,-3,6,4),
                    @(0,4,0,20)
                )) {
                    $line = for ($i=0; $i -lt $points.Length; $i+=2) {
                        [Drawing.PointF]::new($points[$i],$points[$i+1])
                    }
                    $g.DrawLines($ink,[Drawing.PointF[]]$line)
                }
                $image.Save($bytes,[Drawing.Imaging.ImageFormat]::Png)
                $data.Add($bytes.ToArray())
                $writer.Write([byte]($size % 256))
                $writer.Write([byte]($size % 256))
                $writer.Write([UInt16]0)
                $writer.Write([UInt16]1)
                $writer.Write([UInt16]32)
                $writer.Write([Int32]$bytes.Length)
                $writer.Write([Int32]$offset)
                $offset += $bytes.Length
            } finally {
                $g.Dispose()
                $image.Dispose()
                $ink.Dispose()
                $background.Dispose()
                $bytes.Dispose()
            }
        }
        foreach ($png in $data) { $writer.Write($png) }
        $writer.Flush()
        [IO.File]::WriteAllBytes($FileName,$stream.ToArray())
    } finally {
        $writer.Dispose()
        $stream.Dispose()
    }
}
