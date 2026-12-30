"""Labeled comparison plates. Game crops preserve the exact source pixels."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import sys
BG='#111b1c';LIGHT='#f1e8d5';DIM='#a4bbba';ACC='#e7b574'
@lru_cache(None)
def font(size,f):return ImageFont.truetype(f+'.ttf',size)
def label(im,pos,text,size=22,colour=LIGHT,f='seguisb',anchor='lm'):
    ImageDraw.Draw(im).text(pos,text,fill=colour,font=font(size,f),anchor=anchor)
def line(im,a,b,c='#405051',w=1):ImageDraw.Draw(im).line((a,b),c,w)
@lru_cache(None)
def panel(w,h):
    y,x=np.ogrid[:h,:w]
    q=np.exp(-(((x/w-.50)*1.78)**2+((y/h-.45)*1.36)**2)*1.68)
    return Image.fromarray((np.array([21.,31.,32.])+q[...,None]*np.array([36,39,34])).astype('uint8'))
def place(page,img,center,size=None):
    if not isinstance(img,Image.Image):img=Image.open(img)
    im=img.convert('RGBA')
    if size:im.thumbnail(size,Image.Resampling.LANCZOS)
    page.paste(im,(center[0]-im.width//2,center[1]-im.height//2),im)
def area(page,x,y,w,h,src,zoom=False):
    tile=panel(w,h).copy()
    src=Path(src)
    if src.parent.name=='Game':
        crop=Image.open(src)
        cy=round(224+int(src.name.split('-')[0])*.144)
        bounds=(256-w//2,cy-h//2,256+w//2,cy+h//2)
        x0,y0,x1,y1=crop.getbbox()
        assert bounds[0]<x0 and bounds[1]<y0 and bounds[2]>x1 and bounds[3]>y1
        place(tile,crop.crop(bounds),(w//2,h//2))
    else:place(tile,src,(w//2,h//2),(w,h) if zoom else None)
    page.paste(tile,(x,y))
def title(page,t,detail):
    w=page.width
    label(page,(42,49),t,39,LIGHT,'georgia')
    label(page,(w-41,52),detail,21,DIM,'segoeui','rm')
    line(page,(42,93),(w-42,93))
def heads(page,names,y=133):
    w=(page.width-74)//len(names)
    for i,(tag,name) in enumerate(names):
        x=42+i*w
        label(page,(x+6,y),tag,25,ACC)
        label(page,(x+64,y),name,24)
NAMES=[('0','Исходник'),('А','Процедурный'),('Б','С фактурой Klein')]
def compare(b):
    page=Image.new('RGB',(1748,1110),BG)
    title(page,'Плевун    /    Перед выбросом','Венечники     ·     M6-2     /     Valve01')
    heads(page,NAMES)
    for i,k in enumerate('OAB'):
        x=42+i*558
        area(page,x,169,548,548,b/k/'studio/all.png',True)
        area(page,x,787,548,282,b/'Game'/('200-'+k+'-080.png'))
    label(page,(44,751),'Godot 4.8     /     Камера 49°     ·     Высота в покое 200 пикселей',21,DIM)
    label(page,(1704,751),'Масштаб 1∶1 при просмотре в 100 %',19,DIM,'segoeui','rm')
    page.save(b/'Compare.png')
    for col,name,views in [('Face','Пасть и воротник',['shut','mouth','sac']),('Body','Ствол и основание',['bud','neck','foot'])]:
        page=Image.new('RGB',(1928,2072),BG)
        title(page,'Плевун    /    '+name,'Blender 5.2.1     ·     Один свет и ракурс в каждом ряду')
        heads(page,NAMES)
        for i,k in enumerate('OAB'):
            for j,t in enumerate(views):area(page,42+i*618,170+j*621,608,608,b/k/('studio/'+t+'.png'),True)
        page.save(b/(col+'.png'))
    page=Image.new('RGB',(1594,1458),BG)
    title(page,'Плевун    /    Натяжение кожи','Godot 4.8     ·     Прямой выстрел')
    heads(page,[('Б','Постоянные карты'),('Б+','Складки по наполнению мешка')])
    for i,k in enumerate('BC'):
        for j,t in enumerate(['080','110']):
            area(page,42+i*760,210+j*636,750,575,b/'Close'/('saccool-'+k+'-'+t+'.png'))
    for i,s in enumerate(['Мешок наполнен','После выброса']):
        label(page,(48,183+i*636),s,21,DIM,'segoeui')
    page.save(b/'Tension.png')
    page=Image.new('RGB',(1546,1496),BG)
    title(page,'Плевун    /    Камера 49°','Godot 4.8     ·     Размеры в покое     /     100 %')
    heads(page,NAMES+[('Б+','Натяжение')])
    y=170
    for i,(h,t,desc) in enumerate([(150,'000','Покой'),(200,'080','Перед выстрелом'),(250,'110','После выброса'),(300,'080','Перед выстрелом')]):
        label(page,(45,y+19),str(h)+' пикселей   ·   '+desc,19,DIM)
        for j,k in enumerate('OABC'):
            area(page,42+j*368,y+45,358,h+48,b/'Game'/(str(h)+'-'+k+'-'+t+'.png'))
        y+=h+100
    page.save(b/'Game.png')
if __name__=='__main__':compare(Path(sys.argv[1]))