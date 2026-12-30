"""Plot the measured bone projections alongside the real Cycles renders."""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cut import *
from PIL import ImageEnhance
blue='#8edecf'; coral='#f28a78'
def page_template():
    w=1728;h=1080
    p=Image.new('RGB',(w,h),dark)
    d=ImageDraw.Draw(p)
    for k in [0,1]:
        y,x=np.ogrid[:820,:820]
        f=np.exp(-(((x-410)/500)**2+((y-345)/450)**2)*1.5)
        ground=np.array([17,28,28])+f[...,None]*np.array([36,39,34])
        p.paste(Image.fromarray(ground.astype('uint8')),(32+844*k,98))
    lettering(p,48,48,'Плевун',45,ivory,'georgia')
    lettering(p,258,53,'Модель и риг',27,grey,'segoeui')
    lettering(p,896,48,'10 костей',26,ivory)
    for x,col,label in [(1120,gold,'Ствол и шея'),(1360,blue,'Мешки'),(1544,coral,'Пасть')]:
        d.ellipse((x-7,43,x+7,57),fill=col)
        lettering(p,x+19,50,label,23,ivory,'segoeui')
    for j,title in enumerate(['Набор давления','Перехват','Сжатие','Расправление']):
        lettering(p,890+j*207,958,title,20,grey)
    return p
def compose(template,src,info):
    p=template.copy()
    p.paste(src,(32,98),src)
    ghost=ImageEnhance.Color(src).enhance(.25)
    p.paste(ghost,(876,98),src.getchannel('A').point(lambda i:int(i*.40)))
    overlay=Image.new('RGBA',(1640,1640))
    pen=ImageDraw.Draw(overlay)
    def xy(point):return np.array(point)*2
    def bone(a,b,colour,sz=13):
        a,b=xy(a),xy(b)
        v=b-a
        u=np.array([-v[1],v[0]])/max(1,np.linalg.norm(v))
        mid=.74*a+.26*b
        pen.polygon([tuple(pt)for pt in [a,mid+u*sz,b,mid-u*sz]],fill=colour,outline=dark,width=2)
        for pp in [a,b]:
            x,y=pp
            pen.ellipse([x-9,y-9,x+9,y+9],fill=colour,outline=dark,width=3)
    bs=info['bones']
    for name in ['Root','Mantle','Flex','Bend','Arch','Crown']:
        bone(*bs[name],gold)
    for key in ['L','R']:
        a,b=bs['Socket.'+key]
        edge=info['sacs'][key]['edge']
        pen.line([tuple(xy(a)),tuple(xy(edge))],fill=blue,width=3)
        x,y=xy(edge)
        pen.ellipse((x-8,y-8,x+8,y+8),outline=blue,width=3)
        bone(a,b,blue)
    for name in ['Valve','Muzzle']:bone(*bs[name],coral,11)
    overlay=overlay.resize((820,820),Image.Resampling.LANCZOS)
    p.paste(overlay,(876,98),overlay)
    d=ImageDraw.Draw(p)
    lettering(p,50,960,'Обход модели' if info['name']=='Idle' else 'Прямой выстрел',31,gold)
    lettering(p,50,1017,'Дыхание' if info['name']=='Idle' else 'Работа мешков и отдача',25,ivory,'segoeui')
    lettering(p,692,958,'Веса форм',20,grey)
    for k,(side,title) in enumerate([('L','Левый мешок'),('R','Правый мешок')]):
        y=1000+k*38
        lettering(p,692,y,title,20,ivory,'segoeui')
        for j,value in enumerate(info['sacs'][side]['weights']):
            x=890+j*207
            d.rounded_rectangle((x,y-6,x+174,y+6),6,fill='#304846')
            if value>.001:d.rounded_rectangle((x,y-6,x+174*value,y+6),min(6,87*value),fill=blue)
    return p
def run(base,out):
    dest=base/'Bones'
    info=json.loads((dest/'projection.json').read_text())
    assert len(info)==378
    count=0
    first=None
    for p in sorted(dest.glob('*.png.frame.json')):
        meta,img=camera.decode(Path(str(p)[:-11]))
        if int(p.name[:4])>=270:
            if first:assert camera.compare(first,meta)['same_pixel_map']
            first=meta
        count+=1
    v=Encoder(out/'Rig.mp4',1728,1080)
    baseplate=page_template()
    for i,rec in enumerate(info):
        if i<270:assert rec['name']=='Idle'
        else:assert rec['name']=='Spit'
        im=Image.open(dest/('%04d.png'%i))
        plate=compose(baseplate,im,rec)
        if i==324:plate.save(out/'Rig.png')
        v.add(plate)
    v.close(count)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[1])/sys.argv[2])
