"""Assemble the offline bestiary from approved RGBA packs. No remote dependencies."""
from pathlib import Path
import csv, json, math, sys, struct, hashlib, re
from PIL import Image
src=Path(__file__).resolve().parent
r=src.parents[1]
def text(p):return p.read_text(encoding="utf-8-sig")
def rel(p):
    assert p.is_file() and p.stat().st_size>0,p
    return p.relative_to(r).as_posix()
def json_text(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
def verify(p):
    with Image.open(p) as im:
        assert im.size==(1536,1536) and im.mode=='RGBA',(p,im.mode,im.size)
        a=im.getchannel('A')
        bounds=a.point(lambda n:255 if n>=128 else 0).getbbox()
        assert min(bounds[0],bounds[1],1536-bounds[2],1536-bounds[3])>=1,p
        return list(bounds)
roles=['10-art','10-art','20-motion','10-art','30-local','30-local']
info=json.loads(text(src/'species.json'))
out=[]
filemarks=[]
def append(code,p,width,origin,scale_canvas=False):
    a=verify(p)
    span=(a[2]-a[0])*width/1536 if scale_canvas else width
    canvas=width if scale_canvas else 1536*width/(a[2]-a[0])
    h=hashlib.sha256(p.read_bytes()).hexdigest()
    pic=dict(src=rel(p),box=a,span=span,canvas=canvas,base=origin)
    filemarks.append([code,p.name,*a,round(span,3),round(canvas,3),*origin,h])
    return pic
for i,f in enumerate(info):
    ident=f['id']
    code='K00' if i==0 else ident
    base=r/roles[i]/'ready'/code/'семейство/v01'
    if not (base/'READY.md').is_file() or not (r/f'90-review/{code}/семейство-v01.md').is_file():
        if '--draft' in sys.argv:continue
        raise RuntimeError(f'Unaccepted artwork {code}')
    pics=[]
    if i in (0,1,3):
        data=list(csv.DictReader(text(base/'placement.csv').splitlines()))
        for record in data:
            p=base/record['file']
            dims=[float(record['anchor_x']),float(record['anchor_y'])]
            if p.name=='person.png':
                if i==0:figure=append('height',p,.68,dims)
            elif p.name.startswith(('K0','0')):pics.append(append(ident,p,float(record['span_m']),dims))
    elif i==2:
        for record in json.loads(text(base/'sizes.json')):
            pics.append(append(ident,base/record['file'],record['estimated_canvas_width_m'],record['estimated_ground_center_px'],True))
    else:
        measures=[(2.95,826,812),(2.75,803,1112),(3.38,752,825)] if i==4 else [(2.81,756,986),(2.15,762,1152),(4.03,758,1218)]
        for k,(w,x,y) in enumerate(measures):
            pics.append(append(ident,base/f'{k+1:02}.png',w,[x,y],True))
    assert len(pics)==len(f['kinds']),(ident,len(pics))
    f.update(pics=pics,readme=rel(base/'READY.md'))
    out.append(f)
assert len({row[-1] for row in filemarks})==len(filemarks)
with (r/'90-review/measurements.csv').open('w',encoding='utf-8-sig',newline='') as h:
    writer=csv.writer(h,delimiter=';')
    writer.writerow('Код Файл Лево Верх Право Низ Ширина_м Рамка_м ОпораX ОпораY SHA256'.split())
    writer.writerows(filemarks)
if __name__=='__main__':
    body=text(src/'book.html')
    data={'families':out,'human':figure}
    if (src.parent/'roles.json').is_file():data['roles']=json.loads(text(src.parent/'roles.json'))
    for tag,v in [('STYLE',text(src/'book.css')),('DATA',json_text(data)),('APP',text(src/'book.js'))]:
        body=body.replace('__'+tag+'__',v)
    target='preview.html' if '--draft' in sys.argv else 'index.html'
    (r/target).write_text(body,encoding='utf-8')
    print(target,len(out),len(filemarks)-1,len(body))
