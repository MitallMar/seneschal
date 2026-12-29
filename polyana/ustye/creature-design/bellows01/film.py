"""Compose time-synchronised A/B films from the two halves of one Cycles render.
Python 3.12, numpy, opencv, Pillow with Georgia and Segoe, ffmpeg on PATH."""
import argparse,sys,subprocess,hashlib,os,json,time
from pathlib import Path
import cv2 as cv,numpy as np
from PIL import Image,ImageFont,ImageDraw
from functools import lru_cache

W,H=1920,1080
txt='#f3e7d2'
sub='#a8b7b3'
A='#f2bd79'
B='#8fcec1'
rule='#495551'
dark='#111b1b'
phase=[(0,'Дыхание'),(76,'Набор давления'),(138,'Пауза'),(153,'Выброс'),(168,'Сжатие'),(186,'Возврат')]
parts=[(0,76,'Дыхание'),(76,153,'Наполнение'),(153,186,'Выброс'),(186,270,'Возврат')]
fontdir=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
cv.setNumThreads(3)
@lru_cache(maxsize=40)
def font(size,f='s'):
    return ImageFont.truetype(str(fontdir/({'s':'segoeui','b':'seguisb','g':'georgia','m':'consola'}[f]+'.ttf')),size)
def text(d,x,y,line,px,colour=txt,style='s',anchor='lm'):
    d.text((x,y),line,font=font(px,style),fill=colour,anchor=anchor)
def bg(w,h,f=1.):
    y,x=np.ogrid[:h,:w]
    strength=np.exp(-(((x/w-.55)*1.75)**2+((y/h-.42)*1.65)**2)*1.45)
    colour=np.array([16.,25.,26.])+strength[...,None]*np.array([32.,34.,28.])*f
    return Image.fromarray(colour.astype('uint8'))
def read_rgba(path):
    img=cv.imdecode(np.fromfile(path,dtype='uint8'),cv.IMREAD_UNCHANGED)
    assert img.shape==(1104,2880,4)
    return cv.cvtColor(img,cv.COLOR_BGRA2RGBA)
def reduced(img,w,h):
    return Image.fromarray(cv.resize(img,(w,h),interpolation=cv.INTER_AREA))
def chart_body(im,cx,cy,size):
    # The drawing stays static. Only the two actual Blender views are moving.
    extent=round(size*1254/1158)
    ref=reduced(figure,extent,extent)
    im.paste(ref,(cx-extent//2,cy-extent//2),ref)
@lru_cache(maxsize=6)
def static(mode):
    p=Image.new('RGB',(W,H),dark)
    d=ImageDraw.Draw(p)
    if mode=='scale':
        text(d,68,60,'Плевун в масштабе игры',48,txt,'g')
        text(d,1850,58,'Указана высота всей фигуры  ·  Смотреть при 100 %',26,sub,'s','rm')
        d.line((960,122,960,923),rule,2)
        d.line((60,525,1860,525),rule,2)
        for i,size in enumerate((150,200,250,300)):
            x=960*(i%2)
            y=123+411*(i//2)
            text(d,x+180,y+31,str(size)+' пикс.',32,txt,'b','mm')
            text(d,x+485,y+31,'А   Морфы',29,A,'b','mm')
            text(d,x+775,y+31,'Б   Физика',29,B,'b','mm')
            chart_body(p,x+180,y+229,size)
            for loc in [485,775]:
                p.paste(bg(266,302,.64),(x+loc-133,y+78))
        return p
    if mode=='normal':
        text(d,64,59,'Плевун',47,txt,'g')
        text(d,270,61,'Дыхание и выстрел',30,sub)
        text(d,1856,59,'Обычная скорость',30,txt,'b','rm')
    elif mode=='slow':
        text(d,64,59,'Плевун',47,txt,'g')
        text(d,270,61,'Как собираются складки',30,sub)
        text(d,1856,59,'Замедлено в 4 раза',30,txt,'b','rm')
    for i,(tag,label,col) in enumerate([('А','Морфы',A),('Б','Физика  ·  Blender Cloth',B)]):
        x=60+i*914
        w=886
        p.paste(bg(w,742),(x,119))
        text(d,x+5,908,tag,32,col,'b')
        text(d,x+55,908,label,34,txt,'b')
    return p

@lru_cache(maxsize=275)
def footer(t):
    p=Image.new('RGB',(W,133),dark);d=ImageDraw.Draw(p)
    for a,b,name in parts:
        l=64+round(a*1792/270)
        r=64+round(b*1792/270)
        d.line((l,31,r-7,31),rule,4)
        col=A if a<=t<b else sub
        if t>=a:d.line((l,31,min(r-7,64+round(t*1792/270)),31),A,4)
        text(d,(l+r)//2,78,name,27,col,'b','mm')
    dot=64+round(t*1792/270)
    d.ellipse((dot-8,23,dot+8,39),fill=txt)
    return p
def compose(pair,t,mode):
    p=static(mode).copy()
    if mode=='scale':
        for i,size in enumerate((150,200,250,300)):
            x=960*(i%2)
            y=123+411*(i//2)+229
            # 359px high visible foreground sac / 1158px total alpha silhouette on 02B.
            # Resting sac in both renders measures 441px high, using the same red mask.
            dw=round(1104*size*359/(1158*441))
            for j,dx in enumerate((485,775)):
                a=pair[:,j*1440+164:j*1440+1268]
                item=reduced(a,dw,dw)
                p.paste(item,(x+dx-dw//2,y-dw//2),item)
    else:
        for i in [0,1]:
            x=60+i*914
            start=1440*i
            if mode=='normal':
                a=pair[93:1007,start+177:start+1268]
            else:
                a=pair[189:897,start+283:start+1128]
            item=reduced(a,886,742) if a.shape[0]>=742 else Image.fromarray(cv.resize(a,(886,742),interpolation=cv.INTER_LANCZOS4))
            p.paste(item,(x,119),item)
    p.paste(footer(t),(0,H-133))
    return p
def steps(mode):
    if mode=='scale':return [('scale',t) for t in range(270)]*2
    return [('normal',t) for t in range(270)]+[('slow',t) for t in range(120,225) for _ in range(4)]+[('normal',t) for t in range(270)]
def render(data,dest,mode):
    order=steps(mode)
    path=dest/('Bellows-'+mode+'.mp4')
    p=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-n','-f','rawvideo','-s',f'{W}x{H}','-pix_fmt','rgb24','-r','60','-i','-',
        '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
        '-an','-c:v','libx264','-preset','fast','-crf','15','-threads','6','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
    last=None
    check=[]
    try:
        for i,(tag,t) in enumerate(order):
            half=(tag=='slow' and i%4>=2)
            if last!=(tag,t,half):
                source=(data.parent/'between') if half else data
                current=compose(read_rgba(source/('%04d.png'%t)),t,tag)
                octets=current.tobytes()
                thumb=cv.resize(np.asarray(current),(480,270),interpolation=cv.INTER_AREA)
                last=(tag,t,half)
            check.append(thumb)
            p.stdin.write(octets)
            if i%180==0:print(mode,i,flush=True)
    finally:
        p.stdin.close()
        if p.wait()!=0:raise RuntimeError('ffmpeg')
    # Decode every frame and compare to independently retained thumbnails pre-encoding.
    cap=cv.VideoCapture(str(path))
    assert cap.isOpened() and abs(cap.get(cv.CAP_PROP_FPS)-60)<.01
    errors=[]
    for i,arr in enumerate(check):
        ok,x=cap.read()
        assert ok and x.shape==(1080,1920,3)
        thumb=cv.resize(x,(480,270),interpolation=cv.INTER_AREA)[:,:,::-1]
        diff=cv.absdiff(thumb,arr)
        errors.append([float(diff.mean()),float(diff[70:210,85:155].mean()),float(diff[70:210,309:379].mean())])
    assert not cap.read()[0]
    cap.release()
    qa=dict(frames=len(order),fps=60,duration=len(order)/60,mean=np.mean(errors,axis=0).tolist(),
        peak=np.max(errors,axis=0).tolist(),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    print(qa,flush=True)
    (dest/(mode+'.json')).write_text(json.dumps(qa,indent=2))
if __name__=='__main__':
    data,dest,ref=map(Path,sys.argv[1:4])
    figure=cv.cvtColor(cv.imdecode(np.fromfile(ref,dtype='uint8'),-1),cv.COLOR_BGRA2RGBA)
    assert hashlib.sha256(ref.read_bytes()).hexdigest().startswith('b26390ce64f31cd3')
    mode=sys.argv[4]
    dest.mkdir(exist_ok=True)
    if mode=='proof':
        for kind,index in [('normal',1),('normal',145),('slow',174),('scale',0),('scale',174)]:
            p=compose(read_rgba(data/('%04d.png'%index)),index,kind)
            p.save(dest/('%s%d.png'%(kind,index)))
    else:render(data,dest,mode)
