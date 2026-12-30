"""A clean full-speed take followed by the same two timings as ClapperMotion01."""
import sys,subprocess
from pathlib import Path
import cv2 as cv
import numpy as np
from section import Section
from PIL import Image,ImageFont,ImageDraw
from functools import lru_cache
src,anim,out=map(Path,sys.argv[-3:])
section=Section(src,anim,out)
cv.setNumThreads(3)
@lru_cache(None)
def mask(s,size,font):
    ft=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',size)
    box=ft.getbbox(s,anchor='lm')
    m=Image.new('L',(box[2]+10,size*2))
    ImageDraw.Draw(m).text((3,size),s,font=ft,anchor='lm',fill=255)
    return np.array(m)[:,:,None].astype('f')/255
def txt(im,x,y,s,size=29,c=(246,238,216),font='segoeui',anchor='l'):
    alpha=mask(s,size,font)
    h,w=alpha.shape[:2];x=round(x-({'l':0,'r':1,'m':.5}[anchor])*w);y=round(y-h/2)
    a=im[y:y+h,x:x+w]
    a[:]=(a*(1-alpha)+np.array(c,'f')*alpha).astype('uint8')
def frame(f):
    v=cv.imread(str(out/'Frames'/('%04d.jpg'%f)),cv.IMREAD_COLOR)
    assert v.shape==(1080,1920,3)
    v=cv.cvtColor(v,cv.COLOR_BGR2RGB)
    if f<330:return v
    if f>=600:
        v[:132]=np.uint8(v[:132]*np.linspace(.57,1,132)[:,None,None])
        txt(v,49,54,'Тяга к зеву',37,font='georgia')
        txt(v,1865,54,'Вид сверху   /   ½×',30,font='segoeuib',anchor='r')
        return v
    t=86+(f-330)/3
    im=np.empty_like(v);im[:]=(16,34,41)
    im[180:900,:1280]=cv.resize(v,(1280,720),interpolation=cv.INTER_AREA)
    im[160:930,1280:]=section.draw(t,640,770)
    txt(im,49,65,'Подхват',49,font='georgia')
    txt(im,51,134,'Вид сбоку со скрытой ближней лопастью',28,(170,206,206))
    txt(im,1210,74,'⅓×',40,(254,175,124),'segoeuib','r')
    txt(im,1600,91,'Разрез за передними лапами',32,font='georgia',anchor='m')
    for j,(s,c) in enumerate([('Грудь',(246,216,169)),('Лопасти',(82,202,192)),('Край',(255,134,90))]):
        x=[1360,1532,1742][j]
        cv.circle(im,(x,978),8,c,-1,cv.LINE_AA)
        txt(im,x+18,978,s,27)
    labels=['Лопасти расправляются вдоль боков','Кромки заходят под грудь','Задние лапы ещё на камне','Скребок теряет опору']
    phase=sum(t>=u for u in (110,126,161))
    txt(im,52,976,labels[phase],36,font='segoeuib')
    cv.line(im,(57,1034),(1866,1034),(50,78,87),3)
    cv.line(im,(57,1034),(57+round(1809*(f-330)/269),1034),(249,167,119),3)
    return im
def encode(path,n):
    refs=[]
    cmd=['ffmpeg','-loglevel','error','-n','-f','rawvideo','-s','1920x1080','-pix_fmt','rgb24','-r','60','-i','-',
        '-an','-vcodec','libx264','-preset','fast','-threads','5','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for i in range(n):
            im=frame(i);p.stdin.write(im)
            refs.append(cv.resize(im,(320,180),interpolation=cv.INTER_AREA))
        p.stdin.close();assert p.wait()==0
    cap=cv.VideoCapture(str(path))
    assert (cap.get(3),cap.get(4),cap.get(5),cap.get(7))==(1920,1080,60,n)
    values=[]
    for ref in refs:
        ok,img=cap.read();assert ok
        q=cv.resize(img,(320,180),interpolation=cv.INTER_AREA)[:,:,::-1]
        delta=cv.absdiff(q,ref).mean(axis=-1)
        values.append([delta.mean(),delta[:,213:].mean()])
    cap.release()
    errors=np.array(values);print(path.name,n,'mean/peak px',errors.mean(0),errors.max(0),'at',errors.argmax(0))
    assert errors.max()<4
if __name__=='__main__':
    if '--take' in sys.argv:encode(out/'Take.mp4',330)
    else:encode(out/'ClapperVolume.mp4',930)
