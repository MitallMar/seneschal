$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
function New-HairPair([string]$view,[string]$a,[string]$b,[string]$titleA,[string]$titleB,[int]$width,[string]$file) {
    $filters=foreach($i in 0,1) {
        $title=@($titleA,$titleB)[$i]
        "[$i`:v]scale=$width`:-2:flags=lanczos,pad=iw:ih+64:0:64:color=0x1b1b1e,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='$title':x=28:y=17:fontsize=27:fontcolor=0xf5dfbe[v$i]"
    }
    $graph=($filters -join ';')+';[v0][v1]hstack=inputs=2[pair]'
    & ffmpeg -nostdin -hide_banner -loglevel error -n -i "raw/${a}_$view.png" -i "raw/${b}_$view.png" -filter_complex $graph -map '[pair]' -frames:v 1 -update 1 "$file.png"
    if($LASTEXITCODE){throw "ffmpeg $file"}
}
New-HairPair front 11 D '11   /   Исходная форма' '12Г   /   Чёлка и широкие основания' 820 Portrait
New-HairPair bangs A B '12А   /   Тоньше волоски' '12Б   /   Переход чёлки' 920 Fringe
New-HairPair side C D '12В   /   Наполненные спирали' '12Г   /   Шире у основания' 820 Profile
New-HairPair angle 11 D '11   /   Исходная форма' '12Г   /   Чёлка и широкие основания' 820 Angle
