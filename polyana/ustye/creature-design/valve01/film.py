"""Blender and Godot split-screen. Show in-game pixels at their native sizes."""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'spitter01'))
from cut import *
from functools import lru_cache

def ground(w,h):
    y,x=np.ogrid[:h,:w]
    q=np.exp(-(((x/w-.50)*1.8)**2+((y/h-.5)*1.83)**2)*1.4)
    return Image.fromarray((np.array([17.,27.,28.])+q[...,None]*np.array([39,43,38])).astype('uint8'))
def base():
    page=Image.new('RGB',(1416,1024),dark)
    page.paste(ground(820,770),(34,117))
    page.paste(ground(512,345),(870,117))
    page.paste(ground(512,409),(870,478))
    lettering(page,43,56,'Плевун',44,ivory,'georgia')
    lettering(page,244,61,'Пять лопастей',27,grey,'segoeui')
    lettering(page,884,60,'Godot  ·  49°',27,grey)
    return page
def layer(page,w,f):
    big=Image.open(w/'head'/('%03d.png'%f))
    page.paste(big,(34,75),big)
    for h,y in ((200,282),(300,660)):
        im=Image.open(w/'camera'/('%d-%03d.png'%(h,f)))
        page.paste(im,(870,y-224),im)
        lettering(page,894,y-(134 if h==200 else 148),str(h)+' пикс.',22,grey)
    return page
def montage(folder):
    panel=Image.new('RGB',(1560,536),dark)
    for i,(f,name) in enumerate([(0,'Покой'),(80,'Перед выстрелом'),(104,'Сжатие')]):
        x=i*520
        im=Image.open(folder/'head'/('%03d.png'%f))
        spot=ground(512,424)
        spot.paste(im,(-124,-159),im)
        panel.paste(spot,(x+4,10))
        lettering(panel,x+260,480,name,31,ivory,'georgia','mm')
    panel.save(folder/'Three.png')
def run(w):
    count=0
    for target,prefix in [('head',''),('camera','200-'),('camera','300-')]:
        first=None
        for path in sorted((w/target).glob(prefix+'*.png.frame.json')):
            d,im=camera.decode(Path(str(path)[:-11]))
            if first:assert camera.compare(first,d)['same_pixel_map']
            first=d;count+=1
    assert count==35
    b=base()
    v=Encoder(w/'Valve.mp4',1416,1024)
    for repeat in [1,2]:
        for f in range(0,216,2):
            p=layer(b.copy(),w,f)
            lettering(p,1364,60,'Обычная скорость' if repeat==1 else 'Вдвое медленнее',24,gold,'seguisb','rm')
            d=ImageDraw.Draw(p)
            for x1,x2,txt in ((0,32,'Покой'),(32,74,'Раскрытие'),(74,90,'Готов'),(90,106,'Выброс'),(106,145,'Смыкание'),(145,216,'Возврат')):
                c=gold if x1<=f<x2 else grey
                l=38+x1*6.2;r=38+x2*6.2-6
                d.line((l,924,r,924),fill='#425452',width=4)
                if f>x1:d.line((l,924,min(38+f*6.2,r),924),fill=gold,width=4)
                lettering(p,(l+r)/2,966,txt,21,c,'seguisb','mm')
            x=38+f*6.2
            d.ellipse((x-7,917,x+7,931),fill=ivory)
            for j in range(repeat):v.add(p)
            if f==80 and repeat==1:p.save(w/'Ready.png')
    v.close(count)
    montage(w)
if __name__=='__main__':run(Path(sys.argv[1])/sys.argv[2])
