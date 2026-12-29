param([Parameter(Mandatory=$true)][string]$Folder)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$poses=@(
    @('M6-2-B.png','Покой','B26390CE64F31CD3433BB291F2C574B01F34FCAC0976727C80A94067D75520F5'),
    @('B-aim.png','Прицеливание','45A97541E744F51C3769CCF4F501F3812F32EF9E4BB4EF1B967ECFA6D38B2888'),
    @('B-squeeze.png','Конец выстрела','3352E716BC2CED82340A1F7CE23C9568B31FE524F420100DA5AC0866002A6777')
)
foreach($p in $poses){
    if((Get-FileHash -LiteralPath (Join-Path $Folder $p[0])).Hash -ne $p[2]){throw 'Wrong drawing version'}
}
function Write-PoseSheet([string]$Name,[int]$Cell,[int]$H,[bool]$Small) {
    $bmp=[Drawing.Bitmap]::new((3*$Cell),$H)
    $g=[Drawing.Graphics]::FromImage($bmp)
    $font=[Drawing.Font]::new('Georgia',36,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
    $ink=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#423129'))
    $line=[Drawing.Pen]::new([Drawing.ColorTranslator]::FromHtml('#d1c5af'),1.5)
    $fmt=[Drawing.StringFormat]::new()
    $fmt.Alignment='Center'
    $fmt.LineAlignment='Center'
    try {
        $g.Clear([Drawing.ColorTranslator]::FromHtml('#f3eee3'))
        $g.InterpolationMode='HighQualityBicubic'
        $g.PixelOffsetMode='HighQuality'
        $g.TextRenderingHint='AntiAliasGridFit'
        for($i=0;$i -lt 3;$i++) {
            $p=$poses[$i]
            $img=[Drawing.Bitmap]::new((Join-Path $Folder $p[0]))
            try{
                $cx=($i+0.5)*$Cell
                if($Small){
                    foreach($row in @(@(78,14),@(35,112))){
                        $side=$row[0]*1.4/1.75*1254/1002
                        $g.DrawImage($img,[Drawing.RectangleF]::new(($cx-$side/2),$row[1],$side,$side))
                    }
                }else{
                    $g.DrawImage($img,[Drawing.Rectangle]::new(($i*$Cell),28,$Cell,$Cell))
                    $g.DrawLine($line,($cx-242),635,($cx+242),635)
                    $g.DrawString($p[1],$font,$ink,[Drawing.PointF]::new($cx,683),$fmt)
                    foreach($y in 650,955,1010,1130,1170){
                        $xs=0..1253 | Where-Object {$img.GetPixel($_,$y).A -ge 128}
                        Write-Output "$($p[0]) y=$y edges $($xs[0]) $($xs[-1])"
                    }
                    foreach($x in 770,800,830){
                        $ds=0..420 | Where-Object {$img.GetPixel(($x+$_),(510+$_)).A -ge 128}
                        Write-Output "$($p[0]) from ($x,510) dx=dy=$($ds[-1])"
                    }
                }
            }finally{$img.Dispose()}
        }
        $bmp.Save((Join-Path $Folder $Name),[Drawing.Imaging.ImageFormat]::Png)
    }finally{foreach($o in $fmt,$line,$ink,$font,$g,$bmp){$o.Dispose()}}
}
Write-PoseSheet 'B-poses.png' 600 730 $false
Write-PoseSheet 'B-poses-small.png' 112 162 $true
