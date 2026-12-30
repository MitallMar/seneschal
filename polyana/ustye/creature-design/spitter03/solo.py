"""One version in the library. Frames come from the verified right side of the comparison."""
import sys,json,hashlib,subprocess
from pathlib import Path
import cv2 as cv,numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'spitterlook01'),str(HERE.parent/'anemone01')]
from boards import *
from film import samples
from movie import phase
cv.setNumThreads(3)
def board(base,f):
    clip='Anemone' if f<1080 else 'Attend'
    tick=f if f<1080 else f-1080
    file='%s-O-%03d.png'%(clip,tick)
    page=Image.new('RGB',(1536,978),BG)
    title(page,'Плевун    /    Б+    ·    1К','Актиния     /     Godot 4.8     ·     60 кадров/с')
    area(page,40,120,768,808,base/'Body'/file)
    area(page,824,120,672,512,base/'Face'/file)
    tile=panel(672,280).copy()
    place(tile,base/'Game'/file,(336,110))
    page.paste(tile,(824,648))
    label(page,(68,161),'Покой' if f<1080 else 'Осмотр',28,ACC,'georgia')
    label(page,(68,202),phase(f),19,DIM,'segoeui')
    label(page,(845,681),'Камера 49°',22,LIGHT)
    label(page,(845,716),'200 пикселей',19,DIM,'segoeui')
    line(page,(40,952),(1496,952))
    line(page,(40,952),(40+round(1456*f/1379),952),ACC,3)
    line(page,(1180,945),(1180,959),LIGHT,2)
    return page
def encode(root):
    base=root.parent/'Anemone01/Drift/Full'
    out=root/'IdleWatch.mp4'
    proc=subprocess.Popen(['ffmpeg','-hide_banner','-v','error','-n','-f','rawvideo','-s','1536x978',
        '-pix_fmt','rgb24','-r','60','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-an','-c:v','libx264',
        '-preset','veryfast','-crf','15','-threads','6','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    pending=[]
    checks=[(40,120,768,808),(824,120,672,512),(1040,663,248,260)]
    for f in range(1380):
        page=board(base,f)
        pending.append(samples(np.asarray(page),checks))
        proc.stdin.write(page.tobytes())
        if f in [387,1248]:page.save(root/('frame%d.png'%f))
    proc.stdin.close()
    assert proc.wait()==0
    cap=cv.VideoCapture(str(out));err=[]
    assert cap.isOpened() and abs(cap.get(cv.CAP_PROP_FPS)-60)<.01
    for ref in pending:
        ok,p=cap.read()
        assert ok
        areas=samples(p,checks)[:,:,:,::-1]
        err.append(abs(areas.astype(float)-ref).mean(axis=(1,2,3)))
    assert not cap.read()[0] and len(err)==1380 and np.max(err)<4
    cap.release()
    result=dict(frames=len(err),panels=3*len(err),max_mae=float(np.max(err)),worst=int(np.argmax(np.max(err,axis=1))),sha256=hashlib.sha256(out.read_bytes()).hexdigest())
    (root/'film.json').write_text(json.dumps(result,indent=2))
    print(result)
    plate=panel(768,808).copy()
    place(plate,root/'Ready/Body/Anemone-O-387.png',(384,404))
    plate.save(root/'Idle.png')
if __name__=='__main__':encode(Path(sys.argv[1]))