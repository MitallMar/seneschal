param([string]$Label='family08',[string]$Out='Борзые вместе.mp4')
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$log="$root/40-stage/logs/$Label-capture"
$dir="$root/50-trials/$Label"
$shot=Get-Content "$dir/shots.json" -Raw | ConvertFrom-Json
if($shot.proof -or $shot.errors.Count -or (Get-Item "$log.err").Length -or (Get-Content "$log.json" -Raw|ConvertFrom-Json).code -ne 0){throw 'Capture failed'}
$files=Get-ChildItem "$dir/frames" -File|Sort-Object Name
if($files.Count -ne $shot.frames){throw 'Missing frames'}
for($i=0;$i -lt $files.Count;$i++){
    if($files[$i].Name -ne ('{0:d5}.jpg' -f $i) -or $files[$i].Length -lt 10000){throw 'Incomplete frame'}
}
& ffmpeg -n -hide_banner -loglevel error -threads 2 -framerate 60 -i "$dir/frames/%05d.jpg" -vf 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p' -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:v libx264 -preset fast -crf 15 -threads 3 -an -movflags +faststart "$root/$Out"
if($LASTEXITCODE){throw 'encode'}
$meta=& ffprobe -loglevel error -count_frames -select_streams v -show_entries stream=codec_name,width,height,avg_frame_rate,duration,nb_read_frames -of json "$root/$Out" | ConvertFrom-Json
$v=$meta.streams[0]
if($LASTEXITCODE -ne 0 -or $v.nb_read_frames -ne $shot.frames -or $v.width -ne 1920 -or $v.height -ne 1080 -or $v.avg_frame_rate -ne "60/1"){throw "Video mismatch"}
$meta |ConvertTo-Json -Depth 4 | Set-Content "$root/review/$Label-video.json" -Encoding utf8
"PASS $($v.nb_read_frames) frames $($v.duration) seconds"
