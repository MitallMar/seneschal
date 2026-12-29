param([Parameter(Mandatory=$true)][string]$Folder,[Parameter(Mandatory=$true)][string]$Seeker)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
# Unmodified drawings placed on a common height chart. From the top to
# the approximate midpoint of ground contact, ignoring the rolled blanket.
$pair=@(
    @($Seeker, '3402CF7EA4893B7A912E5DFC06C0C697A50C653A4EAA3E1C7E6B193FB9A4991C',1.75,112,1336,768),
    @((Join-Path $Folder 'M6-2-B.png'),'B26390CE64F31CD3433BB291F2C574B01F34FCAC0976727C80A94067D75520F5',1.91,48,1050,620)
)
foreach($p in $pair){if((Get-FileHash -LiteralPath $p[0]).Hash -ne $p[1]){throw 'Wrong drawing version'}}
function Write-ScaleChart([string]$Name,[int]$W,[int]$H,[bool]$Small) {
    $canvas=[Drawing.Bitmap]::new($W,$H)
    $g=[Drawing.Graphics]::FromImage($canvas)
    $grid=[Drawing.Pen]::new([Drawing.ColorTranslator]::FromHtml('#d6cdbb'),1.4)
    $guide=[Drawing.Pen]::new([Drawing.ColorTranslator]::FromHtml('#a0563f'),2)
    $ink=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#352e28'))
    $red=[Drawing.SolidBrush]::new($guide.Color)
    $font=[Drawing.Font]::new('Georgia',43,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
    $num=[Drawing.Font]::new('Segoe UI Semibold',31,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
    $note=[Drawing.Font]::new('Segoe UI',24,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
    $fmt=[Drawing.StringFormat]::new()
    $fmt.Alignment='Center'
    $fmt.LineAlignment='Center'
    function Write-ChartLabel($s,$f,$b,$x,$y) {
        $g.DrawString($s,$f,$b,[Drawing.PointF]::new($x,$y),$fmt)
    }
    function Add-ScalePair($base,$ppm,$xs) {
        for($i=0;$i -lt 2;$i++){
            $path,$hash,$height,$top,$foot,$cx=$pair[$i]
            $pic=[Drawing.Bitmap]::new($path)
            try{
                $s=$ppm*$height/($foot-$top)
                $r=[Drawing.RectangleF]::new(($xs[$i]-$cx*$s),($base-$foot*$s),($pic.Width*$s),($pic.Height*$s))
                $g.DrawImage($pic,$r)
            }finally{$pic.Dispose()}
        }
    }
    try{
        $g.Clear([Drawing.ColorTranslator]::FromHtml('#f3eee3'))
        $g.InterpolationMode='HighQualityBicubic'
        $g.PixelOffsetMode='HighQuality'
        $g.SmoothingMode='AntiAlias'
        $g.TextRenderingHint='AntiAliasGridFit'
        if($Small){
            Add-ScalePair 120 (78/1.75) @(91,168)
            Add-ScalePair 103 (35/1.75) @(330,370)
        }else{
            $base=900
            $ppm=420
            foreach($level in 0,0.5,1,1.5,2){
                $y=$base-$ppm*$level
                $g.DrawLine($grid,105,$y,1530,$y)
                Write-ChartLabel ($level.ToString('0.0',[cultureinfo]'ru-RU')) $note $ink 61 $y
            }
            $guide.DashPattern=[single[]](5,4)
            $g.DrawLine($guide,144,165,802,165)
            $g.DrawLine($guide,700,97.8,1520,97.8)
            $guide.DashStyle='Solid'
            $g.DrawLine($guide,765,98,765,165)
            $g.DrawLine($guide,758,98,772,98)
            $g.DrawLine($guide,758,165,772,165)
            Write-ChartLabel '16 см' $note $red 710 131
            Add-ScalePair $base $ppm @(398,1152)
            $g.DrawLine($grid,105,1070,1530,1070)
            Write-ChartLabel 'Искательница' $font $ink 398 1120
            Write-ChartLabel 'Плевун' $font $ink 1152 1120
            Write-ChartLabel '1,75 м' $num $red 398 1175
            Write-ChartLabel '1,91 м' $num $red 1152 1175
        }
        $canvas.Save((Join-Path $Folder $Name),[Drawing.Imaging.ImageFormat]::Png)
    } finally {foreach($o in $fmt,$note,$num,$font,$red,$ink,$guide,$grid,$g,$canvas){$o.Dispose()}}
}
Write-ScaleChart 'scale-B.png' 1600 1230 $false
Write-ScaleChart 'scale-B-small.png' 456 162 $true
