"""Reproject a cleaned copy and compare with accepted silhouettes. Save evidence at source scale."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import sys
sys.path.insert(0,str(Path(__file__).parent))
from clay import GLB,render,load,save,SLOTS,supports
p=Path(sys.argv[1])
d=p.parent
original=d.parent
work=Path(sys.argv[2])
g=GLB(p);m=load(original/'mesh.json')
v=g.v/np.float32(m['scale'])+np.array(m['shift_gltf'],np.float32)
ims=[]
diffs=[]
report={}
for i,a in enumerate(m['views']):
    key=a['view']
    im,mask=render(v,g.n,g.f,a['azimuth'],a['elevation'],extent=a['span'])
    im.save(d/(key+'.png'))
    report[key]={'changed_pixels':int(np.sum((np.array(im)!=np.array(Image.open(original/(key+'.png')))).any(2)))}
    if i<4:
        target=np.asarray(Image.open(work/'alpha'/(key+'.png')))>=128
        report[key]['iou']=round(float(np.sum(target&mask)/np.sum(target|mask)),5)
        delta=np.array(im)
        delta[target&~mask]=[254,170,54]
        delta[mask&~target]=[71,192,226]
        diffs.append(Image.fromarray(delta))
    ims.append(im)
report['cut_m']={str(z):supports(g.v,g.f,z) for z in (.08,.09,.10,.11,.12)}
save(d/'projection.json',report)
print('at floor:',[(k,len(vv)) for k,vv in report['cut_m'].items()]);print([report[k] for k in SLOTS])
def sheet(series,path):
    widths=[1024]*len(series)
    labels=['Анфас','Нос влево','Сзади','Нос вправо','Сверху','Снизу','Справа сверху','Слева снизу']
    pairs=[]
    for i in range(0,len(series),2):
        boxes=[]
        for j in [i,i+1]:
            x,y,r,b=m['views'][j]['bbox']
            if j<4:y,b=332,692
            boxes.append([0,max(0,y-18),1024,min(1024,b+18)])
        h=max(b[3]-b[1] for b in boxes)
        pairs.append((i,boxes,h))
    out=Image.new('RGB',(2048,sum(h+60 for i,b,h in pairs)),(27,34,41))
    draw=ImageDraw.Draw(out)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',27)
    top=0
    for i,boxes,h in pairs:
        for j,b in enumerate(boxes):
            label=labels[i+j]
            if i<4:label+='    '+format(report[SLOTS[i+j]]['iou']*100,'.1f')+' %'
            draw.text((j*1024+53,top+8),label,font=font,fill=(229,213,181))
            out.paste(series[i+j].crop(b),(j*1024,top+54+(h-(b[3]-b[1]))//2))
        top+=h+60
    out.thumbnail((1400,2200),Image.Resampling.LANCZOS)
    out.save(path,quality=95,subsampling=0)
sheet(ims,d/'clay.jpg');sheet(diffs,d/'delta.jpg')
