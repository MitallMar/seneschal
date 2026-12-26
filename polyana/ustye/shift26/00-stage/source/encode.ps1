param([Parameter(Mandatory)][string]$Label,[Parameter(Mandatory)][string[]]$Subjects,[string]$Group='Motion')
$ErrorActionPreference='Stop'
$s=Split-Path $PSScriptRoot
$target=Join-Path $s $Group
New-Item $target -ItemType Directory -Force|Out-Null
if(!(Test-Path "$s/logs/$Label-shoot.out") -or (Select-String -LiteralPath "$s/logs/$Label-shoot.err" -Pattern 'ERROR')){throw 'Capture failed'}
foreach($id in $Subjects){
  $dir=Join-Path $s "frames/$Label/$id"
  $clips=Get-ChildItem -LiteralPath $dir -Filter *.jpg -File | Sort-Object Name
  $full="$target/$id.mp4"
  if(Test-Path $full){throw "Existing clip $full"}
  if($clips.Count -lt 3){throw "No sequence $dir"}
  $want="PASS movie $id "+$clips.Count
  if(!(Select-String -LiteralPath "$s/logs/$Label-shoot.out" -SimpleMatch -Pattern $want)){throw "Mismatched count $id"}
  for($j=0;$j -lt $clips.Count;$j++){if($clips[$j].Name -ne ('{0:d4}.jpg' -f $j)){throw "Missing frame $j"}}
  & ffmpeg -n -hide_banner -loglevel error -threads 2 -framerate 30 -i "$dir/%04d.jpg" -vf 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p' -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:v libx264 -preset fast -crf 15 -threads 2 -an -movflags +faststart $full
  if($LASTEXITCODE -ne 0){throw 'encode failed'}
  $info=& ffprobe -loglevel error -count_frames -select_streams v -show_entries stream=codec_name,width,height,avg_frame_rate,duration,nb_read_frames -of json $full | ConvertFrom-Json
  $stats=$info.streams[0]
  if($stats.nb_read_frames -ne $clips.Count -or $stats.width -ne 1920 -or $stats.height -ne 1080 -or $stats.avg_frame_rate -ne "30/1"){throw "Video mismatch $id"}
  $info | ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 -LiteralPath "$s/checks/$Label-$id-video.json"
  "$id $($stats.width)x$($stats.height) $($clips.Count) frames $($stats.duration)s"
}
