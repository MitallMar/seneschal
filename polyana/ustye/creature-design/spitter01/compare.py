"""Native-resolution geometry masks. No alignment, scaling or colour correction."""
import sys,json
from pathlib import Path
import cv2 as cv,numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'tools/capture01'))
import camera
def run(base,out):
    high=base/'Pack03'/'Native'
    low=base/'Lite02'/'Native'
    data={}
    for path in high.glob('*.png'):
        ref,a=camera.decode(path)
        doc,b=camera.decode(low/path.name)
        assert camera.compare(ref,doc)['same_pixel_map'],path.name
        m=a[:,:,3]>=128;n=b[:,:,3]>=128
        union=(m|n)
        d=cv.absdiff(a,b)[m&n,:3]
        data[path.stem]=dict(iou=(m&n).sum()/union.sum(),mae=d.mean(),
             p95=np.percentile(d,95),changed=int((m!=n).sum()))
    assert len(data)==32
    print('stills',len(data),'min IoU',min((v['iou'],k)for k,v in data.items()),
          'worst MAE',max((v['mae'],k)for k,v in data.items()))
    out.mkdir(exist_ok=True)
    (out/'native.json').write_text(json.dumps(data,indent=2))
    w,h=1600,992
    img=Image.new('RGB',(w,h),'#111b1b')
    d=ImageDraw.Draw(img)
    f=ImageFont.truetype('georgia.ttf',43)
    note=ImageFont.truetype('seguisb.ttf',24)
    small=ImageFont.truetype('segoeui.ttf',22)
    d.text((52,48),'Плевун  /  силуэт в Godot',font=f,fill='#f4e3cd',anchor='lm')
    d.text((w-48,53),'Камера 49°    ·    Покой и выстрел    ·    1:1',font=small,fill='#b5c8c0',anchor='rm')
    for j,title in enumerate(['Покой','Наполнение','Сжатие','Возврат']):
        d.text((302+j*352,123),title,font=note,fill='#d5bc8e',anchor='mm')
    for row,(name,loc,col) in enumerate([('31 300',high,'#f1bb72'),('18 106',low,'#9bcec1')]):
        y=335+row*373
        d.line((46,y-173,1554,y-173),fill='#43504c')
        d.text((82,y-18),name,font=note,fill=col,anchor='mm')
        d.text((82,y+14),'треуг.',font=small,fill='#b7bcb8',anchor='mm')
        for k,cmd in enumerate(['rest','phase-90','phase-105','phase-159']):
            im=Image.open(loc/('300-'+cmd+'.png'))
            img.paste(im,(302+k*352-im.width//2,y-im.height//2),im)
    d.text((w//2,h-34),'Высота Плевуна в покое 300 пикселей',font=small,anchor='mm',fill='#a6bab4')
    img.save(out/'Meshes.png')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[1])/sys.argv[2])
