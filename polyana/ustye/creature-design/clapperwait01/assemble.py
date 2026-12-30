"""One uninterrupted take and a separate review cut with a slower overhead replay."""
from pathlib import Path
import cv2 as cv
import sys,subprocess
import numpy as np
from PIL import Image,ImageFont,ImageDraw
cv.setNumThreads(3)
out=Path(sys.argv[-1])
replay='--review' in sys.argv
count=840 if replay else 360
path=out/('AmbushReview.mp4' if replay else 'Ambush.mp4')
def frame(i):
    raw=cv.imread(str(out/'Frames'/('%04d.jpg'%i)))
    assert raw is not None and raw.shape==(1080,1920,3),i
    if 360<=i<498:
        alpha=min(1.,(i-359)/10,(498-i)/18)
        opacity=(grad*alpha)
        region=raw[-182:,:680]
        region[:]=region*(1-opacity)+np.array([28,25,16],'f')*opacity
        opacity=words*alpha
        region[:]=region*(1-opacity)+np.array([223,240,246],'f')*opacity
    return raw
x,y=np.meshgrid(np.linspace(0,1,680),np.linspace(0,1,182))
grad=((1-x**1.72)**1.76*(y**.9)*.74).astype('f')[:,:,None]
glyph=Image.new('L',(680,182))
ImageDraw.Draw(glyph).text((51,119),'Повтор   ·   ½×',font=ImageFont.truetype('C:/Windows/Fonts/seguisb.ttf',35),fill=255,anchor='lm')
words=np.array(glyph).astype('f')[:,:,None]/255
cmd=['ffmpeg','-hide_banner','-loglevel','error','-n','-f','rawvideo','-s','1920x1080','-pix_fmt','bgr24','-r','60','-i','-',
     '-an','-vcodec','libx264','-preset','fast','-threads','5','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
refs=[]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
    for i in range(count):
        img=frame(i);p.stdin.write(img)
        refs.append(cv.resize(img,(320,180),interpolation=cv.INTER_AREA))
    p.stdin.close();assert p.wait()==0
cap=cv.VideoCapture(str(path))
assert (cap.get(3),cap.get(4),cap.get(5),cap.get(7))==(1920,1080,60,count)
delta=[]
for i,src in enumerate(refs):
    ok,img=cap.read();assert ok
    thumb=cv.resize(img,(320,180),interpolation=cv.INTER_AREA)
    e=cv.absdiff(thumb,src)
    delta.append((e.mean(),e[35:152,74:246].mean()))
assert not cap.read()[0]
cap.release()
e=np.array(delta)
print(path.name,len(delta),'mean',e.mean(0),'peak',e.max(0),'at',e.argmax(0))
assert e.max()<4
