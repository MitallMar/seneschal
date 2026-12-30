"""Compose native Godot takes without enlarging or reprojecting the character."""
import sys,json,time,subprocess,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
import cv2 as cv,numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'tools'/'capture01'))
import camera
cv.setNumThreads(3)
gold='#f4bf77';ivory='#f4ead5';grey='#aabebc';dark='#101b1b'
def lettering(p,x,y,text,size,colour=ivory,font='seguisb',anchor='lm',shade=0):
    d=ImageDraw.Draw(p)
    d.text((x,y),text,fill=colour,font=ImageFont.truetype(font+'.ttf',size),anchor=anchor,stroke_width=shade,stroke_fill='#172221')
def shot(ref,job,i):
    file=ref/('%s-%04d.png'%(job['name'],i))
    return Image.open(file).convert('RGB')
def verify(footage,period):
    jobs=json.loads((footage/'jobs.json').read_text())
    rows=json.loads((footage/'samples.json').read_text())
    first=0
    count=0
    for j in jobs:
        path=footage/j['name'] if period=='story' else footage
        ref=None
        for i,k in enumerate(j['frames']):
            rec=rows[first+i]
            assert rec[:4]==[j['name'],i,j['clip'],k],rec
            if j['clip'] in (2,3,4) and 98<=k<=110:assert rec[5]
            elif j['clip'] not in (2,3,4):assert not rec[5]
            pic=path/(j['name']+'-%04d.png'%i)
            if Path(str(pic)+'.frame.json').exists():
                info,image=camera.decode(pic)
                assert info['frame']==k
                if ref:assert camera.compare(ref,info)['same_pixel_map']
                ref=info;count+=1
        assert ref is not None
        first+=len(j['frames'])
    assert len(rows)==first
    return jobs,count
class Encoder:
    def __init__(self,path,w,h):
        self.path=path
        self.p=subprocess.Popen(['ffmpeg','-hide_banner','-v','error','-n','-f','rawvideo','-s',f'{w}x{h}',
        '-pix_fmt','rgb24','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-an','-c:v','libx264',
        '-preset','fast','-crf','15','-threads','6','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
        self.thumbs=[]
    def add(self,p):
        self.thumbs.append(cv.resize(np.asarray(p),(480,270),interpolation=cv.INTER_AREA))
        self.p.stdin.write(p.tobytes())
    def close(self,cams):
        self.p.stdin.close();assert self.p.wait()==0
        cap=cv.VideoCapture(str(self.path));assert abs(cap.get(cv.CAP_PROP_FPS)-30)<.01
        err=[]
        for t in self.thumbs:
            ok,p=cap.read();assert ok
            dec=cv.resize(p,(480,270),interpolation=cv.INTER_AREA)[:,:,::-1]
            diff=cv.absdiff(t,dec)
            err.append([float(diff.mean()),float(diff[74:188,155:325].mean())])
        assert not cap.read()[0];cap.release()
        stats=dict(frames=len(err),fps=30,seconds=len(err)/30,mean=np.mean(err,axis=0).tolist(),
            worst=np.max(err,axis=0).tolist(),camera_checks=cams,sha256=hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.path.with_suffix('.json').write_text(json.dumps(stats,indent=2));print(stats)
        assert max(stats['worst'])<4.0
def native(footage,dest):
    jobs,cameras=verify(footage,'native')
    count=len(jobs[0]['frames'])
    w,h=1680,1080
    v=Encoder(dest/'Game.mp4',w,h)
    repeat=[]
    for z in range(count*2):
        i=z%count
        img=Image.new('RGB',(w,h),dark)
        lettering(img,32,41,'Плевун',40,ivory,'georgia')
        lettering(img,216,42,'Игровая камера   /   49°',24,grey)
        lettering(img,w//2,41,'Обычная скорость' if z<count else 'Вдвое медленнее',24,gold,'seguisb','mm')
        lettering(img,w-32,41,'Высота в покое   ·   Смотреть при 100 %',24,ivory,'segoeui','rm')
        for k,job in enumerate(jobs):
            frame=shot(footage,job,i)
            assert frame.size==(800,520)
            x=32+(k%2)*816;y=84+(k//2)*498
            img.paste(frame.crop((0,18,800,502)),(x,y))
            lettering(img,x+25,y+35,str([150,200,250,300][k])+' пикс.',26,ivory,shade=1)
        v.add(img)
        if z>=count:v.add(img)
        if z==52:img.save(dest/'Release.png')
        if i%24==0:print('scale frame',i,flush=True)
    v.close(cameras)
def story(footage,dest):
    jobs,cameras=verify(footage,'story')
    labels={'wait':'Дыхание','look':'Осмотр','throw':'Прямой выстрел','left':'Выстрел влево','right':'Выстрел вправо','abort':'Отмена выстрела','hit':'Ранение','wilt':'Увядание'}
    shots={j['name']:j for j in jobs}
    order=['throw','wait','look','left','right','abort','hit','wilt']
    v=Encoder(dest/'Spitter.mp4',1600,1000)
    for k,item in enumerate(order):
        job=shots[item];length=len(job['frames'])
        print('scene',item,flush=True)
        for i,tick in enumerate(job['frames']):
            img=shot(footage/item,job,i)
            assert img.size==(1600,1000)
            if item=='throw' and tick==102:img.save(dest/'Flight.png')
            if item=='wait' and tick==30:img.save(dest/'Rest.png')
            d=ImageDraw.Draw(img,'RGBA')
            d.rectangle((0,0,1599,76),fill=(12,23,23,218))
            lettering(img,44,37,'Плевун',36,ivory,'georgia')
            lettering(img,221,38,'Венечники   /   Старая жила',22,grey,'segoeui')
            lettering(img,1556,37,labels[item],26,ivory,'seguisb','rm')
            d.rectangle((0,994,1599,999),fill=(12,23,23,232))
            d.rectangle((0,994,round(1599*(i+1)/length),999),fill=gold)
            for x in range(1,8):
                r=693+28*x
                col=gold if x==k+1 else '#50625e'
                d.ellipse((r-5,33,r+5,43),fill=col)
            d.ellipse((912,33,922,43),fill=gold if k==7 else '#50625e')
            v.add(img)
    v.close(cameras)
if __name__=='__main__':
    root=Path(sys.argv[1])
    if sys.argv[2]=='native':native(root/'Stage02/Game',root/'Final')
    else:story(root/'Stage02/Sequence',root/'Final')
