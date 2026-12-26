param([Parameter(Mandatory)][string]$Label,[ValidateSet('turns','combo')][string]$Cut='turns')
$Title=if($Cut -eq 'turns'){'Гончая — развороты'}else{'Гончая — повторная атака'}
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$root=Split-Path -Parent $PSScriptRoot
$log="$root/40-stage/logs/$Label-capture"
$dir="$root/50-trials/$Label"
$shot=Get-Content "$dir/shots.json" -Raw|ConvertFrom-Json
if($shot.proof -or $shot.errors.Count -or $shot.max_yaw_error -gt .0001 -or (Get-Item "$log.err").Length -or (Get-Content "$log.json" -Raw|ConvertFrom-Json).code -ne 0){throw 'Check capture before encoding'}
$frames=Get-ChildItem "$dir/frames" -File|Sort-Object Name
if($frames.Count -ne $shot.frames){throw 'Missing frames'}
for($i=0;$i -lt $frames.Count;$i++){
    if($frames[$i].Name -ne ('{0:d5}.jpg' -f $i) -or $frames[$i].Length -lt 10000){throw "Incomplete frame $i"}
}
$common=@('-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','h264_nvenc','-preset','p6','-tune','hq','-rc','vbr','-b:v','0','-profile:v','high','-an','-movflags','+faststart')
$full="$root/$Title 4К.mp4"
$small="$root/${Title}.mp4"
$graph='[0:v]scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,split=2[master][s];[s]scale=1920:1080:flags=lanczos[hd]'
& ffmpeg -n -hide_banner -loglevel error -threads 3 -filter_complex_threads 3 -framerate 60 -i "$dir/frames/%05d.jpg" -filter_complex $graph -map '[master]' @common -cq 16 $full -map '[hd]' @common -cq 17 $small
foreach($file in $full,$small){
    $meta=& ffprobe -loglevel error -select_streams v -show_entries stream=codec_name,width,height,avg_frame_rate,duration,nb_frames -of json "$file"|ConvertFrom-Json
    $v=$meta.streams[0]
    $w=if($file -eq $full){3840}else{1920}
    if($v.nb_frames -ne $shot.frames -or $v.width -ne $w -or $v.height -ne $w*9/16 -or $v.avg_frame_rate -ne "60/1" -or $v.codec_name -ne "h264"){throw "Video mismatch"}
    $meta|ConvertTo-Json -Depth 4|Set-Content "$root/review/$Label-$w.json" -Encoding utf8
    "PASS $w $($v.nb_frames) frames $($v.duration) seconds"
}
