"""Two synchronized 60 Hz proofs. The game insert is always a native crop."""
import json,sys,hashlib,subprocess
from pathlib import Path
from functools import lru_cache
import numpy as np, cv2 as cv
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'spitterlook01'))
from boards import Image,ImageDraw,label,line,panel,BG,DIM,ACC,LIGHT
from film import samples
cv.setNumThreads(3)
WARM='#efbb78'
GREEN='#97cbbf'
def clips(t):
    if t<1080:return [('Idle',t%270),('Anemone',t)]
    return [('Watch',t-1080),('Attend',t-1080)]
def boxes(lens):
    return [(x+8,y+5,w-16,h-10) for key,x,y,w,h in layout(lens,0)+layout(lens,1)]
def layout(lens,side):
    if lens=='Face':
        return [('Face',38+692*side,149,672,512)]
    if lens=='Game':
        return [('Game',26+398*side,90,386,286)]
    x=32+940*side
    return [('Body',x,154,540,808),('Face',x+550,206,366,279),('Game',x+550,589,366,323)]
def phase(f):
    for k,s in [(0,'Дыхание'),(143,'Движение лопастей'),(282,'Подъём'),(404,'Замирание'),
                (453,'Возврат'),(575,'Перекат'),(694,'Короткая реакция'),(858,'Спад'),(948,'Дыхание'),
                (1080,'Первый поворот'),(1195,'Смена стороны'),(1299,'Возврат')]:
        if f<k:break
        text=s
    return text
@lru_cache(None)
def board(lens,scan):
    w,h={'Body':(1920,1080),'Face':(1440,768),'Game':(836,428)}[lens]
    page=Image.new('RGB',(w,h),BG)
    if lens=='Game':
        label(page,(27,31),'Плевун    /    49°',24,LIGHT,'georgia')
        label(page,(w-28,32),'200 пикселей   ·   100 %',17,DIM,'segoeui','rm')
    else:
        label(page,(38,50),'Плевун',39,LIGHT,'georgia')
        label(page,(225,53),'Б+    /    1К',21,DIM)
        label(page,(w//2,49),('Осмотр' if scan else 'Покой')+('    ·    Пасть крупно' if lens=='Face' else ''),30,LIGHT,'georgia','mm')
        label(page,(w-38,53),'Godot 4.8     ·     60 кадров/с',20,DIM,'segoeui','rm')
        line(page,(37,88),(w-37,88))
    for j in range(2):
        cards=layout(lens,j)
        x=cards[0][1]
        y=69 if lens=='Game' else 120
        label(page,(x+3,y),'Актиния' if j else 'Сейчас',19 if lens=='Game' else 26,WARM if j else GREEN)
        if lens!='Game':
            suffix=('Новый осмотр' if j else 'Исходный осмотр') if scan else ('Один цикл 18 с' if j else 'Четыре цикла по 4,5 с')
            label(page,(x+158,y+2),suffix,19,DIM,'segoeui')
        for what,a,b,c,d in cards:
            page.paste(panel(c,d),(a,b))
        if lens=='Body':
            label(page,(x+555,175),'Пасть',21,DIM)
            label(page,(x+555,535),'Камера 49°',21,DIM)
            label(page,(x+913,537),'200 пикс.',19,DIM,'segoeui','rm')
            label(page,(x+555,940),'В покое при масштабе 100 %',17,DIM,'segoeui')
    return page
def capture(folder,lens,f):
    im=board(lens,f>=1080).copy()
    for j,(clip,tick) in enumerate(clips(f)):
        for mode,x,y,w,h in layout(lens,j):
            src=Image.open(folder/mode/('%s-O-%03d.png'%(clip,tick)))
            if mode=='Body':
                left=126
                src=src.crop((left,0,left+w,808))
            elif mode=='Game':
                x0=256-w//2;y0=250-h//2
                src=src.crop((x0,y0,x0+w,y0+h))
            elif lens!='Face':src=src.resize((w,h),Image.Resampling.LANCZOS)
            assert src.size==(w,h) and src.mode=='RGBA'
            im.paste(src,(x,y),src)
    w,h=im.size
    if lens=='Game':
        label(im,(26,401),phase(f),17,DIM)
        label(im,(w-26,401),'%05.2f с'%(f/60.),17,LIGHT,'segoeui','rm')
    else:
        label(im,(41,h-64),phase(f),22,WARM)
        label(im,(w-39,h-64),('%05.2f   /   23 с'%(f/60.)).replace('.',','),20,LIGHT,'segoeui','rm')
        line(im,(39,h-28),(w-39,h-28),'#435653',3)
        line(im,(39,h-28),(39+int((w-78)*f/1379),h-28),ACC,3)
        for t in (270,540,810,1080):
            x=39+int((w-78)*t/1379)
            line(im,(x,h-35),(x,h-21),LIGHT if t==1080 else DIM,2)
    return im
def encode(d,lens):
    folder=d/'Full'
    out=d/({'Body':'Compare','Game':'Game','Face':'Mouth'}[lens]+'.mp4')
    w,h=board(lens,False).size
    checks=boxes(lens)
    proc=subprocess.Popen(['ffmpeg','-hide_banner','-v','error','-n','-f','rawvideo','-s',f'{w}x{h}',
        '-pix_fmt','rgb24','-r','60','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-an','-c:v','libx264',
        '-preset','veryfast','-crf','15','-threads','6','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    pending=[]
    for f in range(1380):
        page=capture(folder,lens,f)
        if f in (180,388,727,1248):page.save(d/('%s-%04d.png'%(lens,f)))
        pending.append(samples(np.asarray(page),checks))
        proc.stdin.write(page.tobytes())
        if f%270==0:print(lens,f,flush=True)
    proc.stdin.close()
    assert proc.wait()==0
    cap=cv.VideoCapture(str(out));err=[]
    assert cap.isOpened() and abs(cap.get(cv.CAP_PROP_FPS)-60)<.01
    for ref in pending:
        ok,p=cap.read()
        assert ok and p.shape==(h,w,3)
        areas=samples(p,checks)[:,:,:,::-1]
        assert areas.std(axis=(1,2,3)).min()>5
        err.append(abs(areas.astype(float)-ref).mean(axis=(1,2,3)))
    assert not cap.read()[0] and len(err)==1380 and np.max(err)<4
    cap.release()
    result=dict(frames=len(err),panels=len(checks)*len(err),max_mae=float(np.max(err)),worst=int(np.argmax(np.max(err,axis=1))),sha256=hashlib.sha256(out.read_bytes()).hexdigest())
    out.with_suffix('.json').write_text(json.dumps(result,indent=2))
    print(result,flush=True)
if __name__=='__main__':
    d=Path(sys.argv[1])
    for lens in sys.argv[2:]:
        if lens=='pilot':
            for key in ['Body','Game','Face']:capture(d/'Pilot',key,388).save(d/('pilot'+key+'.png'))
        else:encode(d,lens)
