param([string]$Root='C:/Polyana/Dolya/art/Outpost01',[string]$Work='C:/Polyana/_work/Ustye/Outpost01',[string]$Batch='flight4k')
$ErrorActionPreference='Stop'
$movie="$Work/film"
$s="$movie/$Batch"
$files=@(Get-ChildItem "$s/f*.png" -File|Sort-Object Name)
if($files.Count -ne 1440 -or (Get-Content "$s/exit.txt") -ne 'exit 0'){throw 'Incomplete take'}
for($i=0;$i -lt 1440;$i++){
  if($files[$i].Name -ne ('f{0:00000000}.png' -f $i) -or $files[$i].Length -lt 80000){throw "Missing frame $i"}
}
$audio=(Get-ChildItem "$Root/Source/Audio/*.wav").FullName
if(!$audio){throw 'Original ambience missing'}
& ffmpeg -y -v error -i $audio -af 'highpass=f=48,volume=33.5dB,acompressor=threshold=0.075:ratio=4:attack=4:release=280:makeup=2.3,alimiter=limit=0.73:level=false:latency=true,afade=t=in:st=0:d=0.4,afade=t=out:st=22.3:d=1.7' -ar 48000 "$movie/Mix.wav"
if($LASTEXITCODE){throw 'Audio mix'}
$common=@('-hide_banner','-xerror','-n','-threads','6','-framerate','60','-i',"$s/f%08d.png",'-i',"$movie/Mix.wav",'-map','0:v:0','-map','1:a:0','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-pix_fmt','yuv420p','-g','120','-movflags','+faststart','-c:a','aac','-b:a','192k','-ar','48000','-t','24')
& ffmpeg @common -vf 'scale=1920:1080:flags=lanczos+accurate_rnd:out_color_matrix=bt709' -c:v libx264 -threads 9 -preset medium -profile:v high -level:v 4.2 -crf 16.8 -maxrate 24M -bufsize 30M "$Root/Outpost.mp4" 2> "$s/hd.log"
if($LASTEXITCODE){throw 'Phone encode failed'}
& ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration,r_frame_rate,sample_rate -of json "$Root/Outpost.mp4"
& ffmpeg @common -vf 'scale=3840:2160:flags=lanczos+accurate_rnd:out_color_matrix=bt709' -c:v hevc_nvenc -preset p6 -rc vbr -cq 16 -b:v 0 -tag:v hvc1 "$Root/Outpost-4K.mp4" 2> "$s/master.log"
if($LASTEXITCODE){throw 'Master encode failed'}
& ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration,r_frame_rate,sample_rate -of json "$Root/Outpost-4K.mp4"
