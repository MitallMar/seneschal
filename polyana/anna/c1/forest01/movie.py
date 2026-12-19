"""Make a time-correct Play clip using the sampled game clock, without interpolation."""
from pathlib import Path
import subprocess as sp,json,sys
import numpy as np
from PIL import Image
w=Path('C:/Polyana/_work/AnnaForest01/Live/clip')
out=Path('C:/Polyana/00/03_Codex/Anna_C1/Forest01/Run.mp4')
rows=json.loads((w/'run.json').read_text())
t=np.array([r['time'] for r in rows])
assert len(t)==154 and np.all(np.diff(t)>0)
frames=t[0]+np.arange(len(t))/30
assert np.max(abs(t-frames))<.001
ids=np.arange(len(t))
with sp.Popen(['ffmpeg','-n','-v','error','-f','image2pipe','-framerate','30','-vcodec','png','-i','-',
        '-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-pix_fmt','yuv420p','-c:v','libx264','-preset','fast','-crf','15','-movflags','+faststart',str(out)],stdin=sp.PIPE) as p:
    for i in ids:
        p.stdin.write((w/f'move{i:03d}.png').read_bytes())
    p.stdin.close()
    assert p.wait()==0
sp.run(['ffmpeg','-v','error','-xerror','-i',str(out),'-f','null','-'],check=True)
print(len(ids),len(set(ids)),sp.check_output(['ffprobe','-v','error','-show_entries','stream=nb_frames,width,height,duration',str(out)]).decode())
