"""Two equal 1280x900 panels. Use the old *delivered* clip without touching its render cache."""
import sys,json,hashlib,subprocess
from pathlib import Path
import cv2 as cv
import numpy as np
cv.setNumThreads(2)

def run(old,folder):
    current=folder/'Cinch.mp4'
    pair=folder/'Compare.mp4'
    def spec(file):
        doc=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(file)]))
        assert len(doc['streams'])==1
        rec=doc['streams'][0]
        assert float(rec['duration'])==5. and rec['avg_frame_rate']=='30/1' and int(rec['nb_frames'])==150
        return rec['width'],rec['height']
    assert spec(old)==spec(current)==(1280,900)
    if not pair.exists():
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i',str(old),'-i',str(current),
                      '-filter_complex','[0:v][1:v]hstack=inputs=2[v]','-map','[v]','-an','-vcodec','libx264',
                      '-pix_fmt','yuv420p','-preset','medium','-crf','14','-movflags','+faststart',str(pair)],check=True)
    assert spec(pair)==(2560,900)
    videos=[cv.VideoCapture(str(f)) for f in (old,current,pair)]
    e=[];margin=[]
    for i in range(150):
        fr=[c.read()[1] for c in videos]
        assert all(f is not None for f in fr)
        a,b=fr[2][:,:1280],fr[2][:,1280:]
        x,y=cv.absdiff(a,fr[0]).mean(),cv.absdiff(b,fr[1]).mean()
        e.append([x,y])
        margin.append(min(cv.absdiff(a,fr[1]).mean()-x,cv.absdiff(b,fr[0]).mean()-y))
    for c in videos:
        assert not c.read()[0];c.release()
    result=dict(samples=len(e),mae=np.max(e,axis=0).tolist(),worst=np.argmax(e,axis=0).tolist(),
        min_swap_margin=float(min(margin)),sha256=hashlib.sha256(pair.read_bytes()).hexdigest())
    print(result)
    (folder/'comparison.json').write_text(json.dumps(result,indent=2))
    assert min(margin)>0.5 and np.max(e)<3.0
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
