"""Encode the Blender range 1,3,...,299 at 30 Hz; verify stream and decoded frames."""
from pathlib import Path
import subprocess as sp
import sys,json,hashlib
import cv2
import numpy as np

def main(folder):
    files=[folder/'frames'/('cinch-%04d.png'%i) for i in range(1,301,2)]
    assert len(files)==150 and all(p.is_file() for p in files)
    out=folder/'Cinch.mp4'
    assert not out.exists()
    # Send original PNGs directly to the video encoder, without resampling the motion.
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','png',
        '-i','pipe:0','-an','-vcodec','libx264','-preset','medium','-crf','15','-pix_fmt','yuv420p',
        '-movflags','+faststart',str(out)]
    with sp.Popen(cmd,stdin=sp.PIPE) as encode:
        for path in files:encode.stdin.write(path.read_bytes())
        encode.stdin.close()
        assert encode.wait(timeout=120)==0
    data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(out)]))
    stream=data['streams'][0]
    assert len(data['streams'])==1 and stream['codec_name']=='h264' and int(stream['nb_frames'])==150
    assert float(stream['duration'])==5.0 and stream['avg_frame_rate']=='30/1'
    cap=cv2.VideoCapture(str(out))
    mean_errors=[];motion=[];prev=None; checksums=[]
    for i,path in enumerate(files):
        b=path.read_bytes()
        checksums.append((path.name,len(b),hashlib.sha256(b).hexdigest()))
        frame=cv2.imdecode(np.frombuffer(b,dtype=np.uint8),cv2.IMREAD_COLOR)
        ok,pic=cap.read()
        assert ok and pic.shape==frame.shape==(900,1280,3)
        mean_errors.append(float(cv2.absdiff(pic,frame).mean()))
        if prev is not None:motion.append(float(cv2.absdiff(prev,pic).mean()))
        prev=pic
    assert not cap.read()[0]
    cap.release()
    assert max(mean_errors)<5 and max(motion)>1
    result=dict(width=1280,height=900,count=len(files),fps=30,seconds=5,mae=max(mean_errors),
        worst=1+int(np.argmax(mean_errors))*2,peak_delta=max(motion),peak_frame=3+int(np.argmax(motion))*2,
        sha256=hashlib.sha256(out.read_bytes()).hexdigest())
    print(result)
    (folder/'cinch-frame-list.json').write_text(json.dumps(checksums,indent=2))
    (folder/'movie.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
