"""Verify every encoded frame and timestamps; report the 4K writer and output independently."""
from pathlib import Path
import numpy as np,sys,json,subprocess,hashlib
R,W=map(Path,sys.argv[1:3])
name=sys.argv[3] if len(sys.argv)>3 else 'Outpost.mp4'
file=R/name
dest=W/'qa'
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',file]))
video,audio=probe['streams']
assert video['codec_type']=='video' and int(video['nb_frames'])==1440 and video['r_frame_rate']=='60/1'
assert (video['width'],video['height'])==((1920,1080) if name=='Outpost.mp4' else (3840,2160))
assert audio['codec_name']=='aac' and int(audio['sample_rate'])==48000
assert all(abs(float(z['duration'])-24)<.002 for z in [video,audio])
raw=subprocess.check_output(['ffmpeg','-hide_banner','-v','error','-xerror','-i',file,'-an','-vf','scale=192:108:flags=area,format=gray','-f','rawvideo','-'])
v=np.frombuffer(raw,'u1').reshape(-1,108,192)
assert len(v)==1440
avg=v.mean(axis=(1,2))
d=np.abs(np.diff(v.astype('int16'),axis=0)).mean(axis=(1,2))
assert avg.min()>12 and avg.max()<226 and d.max()<25
audio_data=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',file,'-vn','-ar','24000','-ac','1','-f','f32le','-'])
a=np.frombuffer(audio_data,dtype='f')
assert abs(len(a)-24*24000)<1600 and .005<np.max(abs(a))<=1.
evidence=dict(bytes=file.stat().st_size,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),frames=len(v),fps=60,seconds=24,codec=video['codec_name'],size=[video['width'],video['height']],minLight=round(avg.min(),2),maxLight=round(avg.max(),2),maxChange=round(d.max(),2),peak_frame=int(np.argmax(d)+1),repeats=int(np.sum(d<.003)),monoPeak=round(float(np.max(abs(a))),3))
(dest/(name+'.json')).write_text(json.dumps(evidence,indent=2))
print(evidence)
