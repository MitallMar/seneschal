param([Parameter(Mandatory)][string]$Label,[string]$Out='films')
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$base=Split-Path -Parent $root
$target=Join-Path $base "60-gallery/$Out"
if (Test-Path $target) {throw 'Use a fresh output directory'}
New-Item $target -ItemType Directory | Out-Null
$r=Join-Path $base "50-trials/$Label"
$log=Join-Path $root "logs/$Label-capture"
if ((Get-Content "$log.json" -Raw | ConvertFrom-Json).code -ne 0 -or (Get-Item "$log.err").Length -ne 0){throw 'Capture failed'}
$records=Get-Content -Raw -Encoding utf8 "$r/cinema.json"|ConvertFrom-Json
$stats=@()
foreach ($take in $records) {
    $id=$take.film
    if($take.sample -or $id -notmatch '^[a-z0-9]+$'){throw 'Not a frame sequence'}
    $dir="$r/$id"
    $shots=Get-ChildItem -LiteralPath $dir -Filter *.jpg -File | Sort-Object Name
    if ($shots.Count -ne $take.frames -or $take.fps -ne 60) {throw "Frame count $id"}
    for($i=0;$i -lt $shots.Count;$i++){
        if($shots[$i].Name -ne ('{0:d5}.jpg' -f $i) -or $shots[$i].Length -lt 10000){throw "Missing or empty frame $i"}
    }
    $full="$target/$id.mp4"
    & ffmpeg -n -hide_banner -loglevel error -threads 2 -framerate 60 -i "$dir/%05d.jpg" -vf 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p' -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:v libx264 -preset fast -crf 15 -threads 3 -an -movflags +faststart $full
    if($LASTEXITCODE -ne 0){throw "encode $id"}
    $report=& ffprobe -loglevel error -count_frames -select_streams v -show_entries stream=codec_name,width,height,avg_frame_rate,duration,nb_read_frames -of json $full | ConvertFrom-Json
    $s=$report.streams[0]
    if($LASTEXITCODE -ne 0 -or $s.nb_read_frames -ne $shots.Count -or $s.width -ne 1920 -or $s.height -ne 1080 -or $s.avg_frame_rate -ne "60/1"){throw "Video mismatch $id"}
    $stats+=@([ordered]@{film=$id;stream=$s;sha256=(Get-FileHash $full).Hash;chapters=$take.chapters})
    "PASS $id $($s.nb_read_frames) frames $($s.duration) s"
}
$stats | ConvertTo-Json -Depth 8 | Set-Content -Encoding utf8 "$target/info.json"
