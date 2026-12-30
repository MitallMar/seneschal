"""One full Idle twice, then one Watch, on the selected 1K Godot scene."""
import sys,json,hashlib,subprocess
from pathlib import Path
import cv2 as cv,numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'spitterlook01'))
from boards import *
from film import samples
def draw(folder,name,t,rep):
    page=Image.new('RGB',(1536,978),BG)
    title(page,'Плевун    /    Б+    ·    1К','Godot 4.8     /     Без изменения темпа')
    file='%s-O-%03d.png'%(name,t)
    area(page,40,120,768,808,folder/'Body'/file)
    area(page,824,120,672,512,folder/'Face'/file)
    tile=panel(672,280).copy()
    place(tile,folder/'Game'/file,(336,110))
    page.paste(tile,(824,648))
    label(page,(68,161),'Покой' if name=='Idle' else 'Осмотр',28,ACC,'georgia')
    mark=['4,5 с    /    Первый цикл','4,5 с    /    Повтор','5 с    /    Повороты'][rep]
    label(page,(68,202),mark,19,DIM,'segoeui')
    label(page,(845,681),'Камера 49°',22,LIGHT)
    label(page,(845,716),'200 пикселей',19,DIM,'segoeui')
    line(page,(40,952),(1496,952))
    line(page,(40,952),(40+round(1456*t/(270 if rep<2 else 300)),952),ACC,3)
    return page
def build(root):
    folder=root/'Rhythm'
    out=root/'IdleWatch.mp4'
    proc=subprocess.Popen(['ffmpeg','-hide_banner','-v','error','-n','-f','rawvideo','-s','1536x978',
        '-pix_fmt','rgb24','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-an','-c:v','libx264',
        '-preset','fast','-crf','15','-threads','6','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    pending=[]
    checks=[(40,120,768,808),(824,120,672,512),(1040,663,248,260)]
    for i,clip in enumerate(['Idle','Idle','Watch']):
        for t in range(0,270 if i<2 else 300,2):
            page=draw(folder,clip,t,i)
            pending.append(samples(np.asarray(page),checks))
            proc.stdin.write(page.tobytes())
    proc.stdin.close()
    assert proc.wait()==0
    cap=cv.VideoCapture(str(out))
    assert cap.isOpened() and abs(cap.get(cv.CAP_PROP_FPS)-30)<.01
    err=[]
    for ref in pending:
        ok,p=cap.read()
        assert ok
        areas=samples(p,checks)[:,:,:,::-1]
        err.append(abs(areas.astype(float)-ref).mean(axis=(1,2,3)))
    assert not cap.read()[0] and len(err)==420 and np.max(err)<4
    cap.release()
    result=dict(frames=len(err),panels=3*len(err),max_mae=float(np.max(err)),worst=int(np.argmax(np.max(err,axis=1))),sha256=hashlib.sha256(out.read_bytes()).hexdigest())
    (root/'rest.json').write_text(json.dumps(result,indent=2))
    print(result)
    for name,file in [('Ready','Spit-O-080'),('Idle','Idle-O-000')]:
        plate=panel(768,808).copy()
        place(plate,folder/'Body'/(file+'.png'),(384,404))
        plate.save(root/(name+'.png'))
if __name__=='__main__':build(Path(sys.argv[1]))