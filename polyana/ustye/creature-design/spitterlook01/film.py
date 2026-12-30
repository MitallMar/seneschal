"""Paired 60 Hz loops. Validate every large and small panel after encoding."""
import sys,json,hashlib,subprocess
from pathlib import Path
import cv2 as cv,numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from boards import *
cv.setNumThreads(3)
def board(base,mode,t,slow):
    page=Image.new('RGB',(1920,1080),BG)
    stage='Покой' if t<14 else 'Вдох' if t<75 else 'Готов' if t<90 else 'Выброс' if t<106 else 'Сжатие' if t<123 else 'Возврат'
    label(page,(43,47),'Плевун',39,LIGHT,'georgia')
    label(page,(232,50),'Венечники     /     M6-2',21,DIM)
    label(page,(960,48),'Натяжение кожи' if mode else 'Поверхность',28,LIGHT,'seguisb','mm')
    label(page,(1873,49),('½×' if slow else '1×')+'     ·     '+stage+'     /     '+('%03d'%(t+1)),23,ACC,'seguisb','rm')
    keys='BC' if mode else 'OAB'
    names=[('Б','Постоянные карты'),('Б+','Складки по наполнению мешка')] if mode else NAMES
    checks=[]
    for i,k in enumerate(keys):
        x=44+i*(921 if mode else 614)
        w=912 if mode else 604
        tag,name=names[i]
        label(page,(x+4,112),tag,25,ACC)
        label(page,(x+64,112),name,24)
        if mode:
            # Close shot, centred on the socket. Maintain source scale.
            x0=x+72
            area(page,x0,150,768,656,base/'Fold'/('live-%s-%03d.png'%(k,t)))
            checks.append([x0,150,768,656])
        else:
            area(page,x,150,w,656,base/'Film'/('action-%s-%03d.png'%(k,t)))
            checks.append([x,150,w,656])
        game=Image.open(base/'Motion'/('200-%s-%03d.png'%(k,t)))
        x0,y0,x1,y1=game.getbbox()
        assert 128<x0 and x1<384 and 128<y0 and y1<364
        tile=panel(w,236).copy()
        place(tile,game.crop((128,128,384,364)),(w//2,118))
        page.paste(tile,(x,817))
        checks.append([x+w//2-128,817,256,236])
    label(page,(66,848),'49°',22,DIM)
    label(page,(66,880),'200 пикс.',18,DIM,'segoeui')
    label(page,(1848,1020),'Godot 4.8',19,DIM,'segoeui','rm')
    line(page,(44,80),(1876,80))
    line(page,(44,80),(44+round(1832*t/215),80),ACC,3)
    return page,checks
def samples(im,checks):
    return np.stack([cv.resize(im[y:y+h,x:x+w],(104,88),interpolation=cv.INTER_AREA)for x,y,w,h in checks])
def sweep_page(base,t):
    page=Image.new('RGB',(1920,1080),BG)
    title(page,'Плевун    /    Скользящий свет','Godot 4.8     ·     Поза 81     /     Меняется только направление света')
    heads(page,NAMES,135)
    boxes=[]
    for i,k in enumerate('OAB'):
        x=16+i*632
        p=base/'Sweep'/('light-%s-%03d.png'%(k,t))
        area(page,x,174,624,840,p)
        boxes.append([x,174,624,840])
    line(page,(303,1045),(1617,1045),'#52706c',2)
    a=2*np.pi*t/240
    x=960-int(657*np.cos(a))
    ImageDraw.Draw(page).ellipse((x-8,1037,x+8,1053),fill=ACC)
    label(page,(42,1043),'Слева',20,DIM)
    label(page,(1878,1043),'Справа',20,DIM,'seguisb','rm')
    return page,boxes
def run(base,sweep=False):
    path=base/('Light.mp4' if sweep else 'Spitter.mp4')
    fps=30 if sweep else 60
    proc=subprocess.Popen(['ffmpeg','-hide_banner','-v','error','-n','-f','rawvideo','-s','1920x1080',
        '-pix_fmt','rgb24','-r',str(fps),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-an','-c:v','libx264',
        '-preset','fast','-crf','15','-threads','6','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
    pending=[]
    for mode in ([0] if sweep else [0,1]):
        for slow in ([False] if sweep else [False,True]):
            for t in range(240 if sweep else 216):
                p,boxes=sweep_page(base,t) if sweep else board(base,mode,t,slow)
                if not slow and t==80:p.save(base/('Grazing.png' if sweep else 'Still%d.png'%mode))
                checks=samples(np.asarray(p),boxes)
                raw=p.tobytes()
                for _ in range(2 if slow else 1):
                    proc.stdin.write(raw)
                    pending.append((boxes,checks))
            print(mode,slow,len(pending),flush=True)
    proc.stdin.close()
    assert proc.wait()==0
    cap=cv.VideoCapture(str(path))
    assert cap.isOpened() and abs(cap.get(cv.CAP_PROP_FPS)-fps)<.01
    errors=[];n=0;worst=(0,0,0);low=255.
    for i,(boxes,checks) in enumerate(pending):
        ok,p=cap.read()
        assert ok and p.shape==(1080,1920,3)
        thumb=samples(p,boxes)[:,:,:,::-1]
        diff=np.abs(thumb.astype(float)-checks).mean(axis=(1,2,3))
        low=min(low,float(thumb.std(axis=(1,2,3)).min()))
        n+=len(diff)
        if diff.max()>worst[0]:
            worst=(float(diff.max()),i,int(diff.argmax()))
            cv.imwrite(str(base/'review'/('worst_light.png' if sweep else 'worst.png')),p)
        errors.append(float(diff.mean()))
    assert not cap.read()[0]
    cap.release()
    result=dict(frames=len(pending),panels=n,seconds=len(pending)/fps,mean=np.mean(errors),worst=worst,
                min_std=low,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    print(result)
    (base/'review'/('light.json' if sweep else 'film.json')).write_text(json.dumps(result,indent=2))
    assert worst[0]<4 and low>6 and n==(720 if sweep else 6480)
if __name__=='__main__':
    root=Path(sys.argv[1])
    (root/'review').mkdir(exist_ok=True)
    if 'pilot' in sys.argv:
        for i in [0,1]:board(root,i,80,False)[0].save(root/'review'/('preview%d.png'%i))
    else:run(root,'sweep' in sys.argv)
