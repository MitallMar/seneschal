"""Match the 1024 Valve01 budget and compare with the 2048 bake at fixed screen sizes."""
import sys,json,shutil
from pathlib import Path
import cv2 as cv,numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from boards import *
from audit import check_asset,frame,camera
from skin import unit,sha
cv.setNumThreads(3)
def read(p):return cv.imdecode(np.fromfile(p,'u1'),cv.IMREAD_UNCHANGED)
def make(w):
    src=w/'Looks';dest=w/'Compact'
    dest.mkdir(exist_ok=False)
    for k in 'AB':
        (dest/k).mkdir()
        for name in ['Hide','ORM','Relief']:
            x=read(src/k/(name+'.png'))
            y=cv.resize(x.astype('f'),(1024,1024),interpolation=cv.INTER_AREA)
            if name=='Relief':y=127.5+127.5*unit(y-127.5)
            ok,b=cv.imencode('.png',np.rint(y).clip(0,255).astype('uint8'),[cv.IMWRITE_PNG_COMPRESSION,6])
            assert ok
            b.tofile(dest/k/(name+'.png'))
    # Same auxiliary channel at both resolutions, for the optional Godot-only layer.
    shutil.copyfile(src/'B/Wrinkle.png',dest/'B/Wrinkle.png')
    (dest/'O').mkdir()
    shutil.copyfile(src/'O/scene.json',dest/'O/scene.json')
    shutil.copytree(src/'O/studio',dest/'O/studio')
    print('COMPACT MAPS OK')
def compare(w):
    src=w/'Looks';dest=w/'Compact'
    data={k:check_asset(dest,k,1024) for k in 'AB'}
    observations=[]
    control_peak=0
    assert sha(src/'O/Spitter.glb')==sha(dest/'O/Spitter.glb')
    for p in (src/'Game').glob('*.png'):
        name=p.name
        a,b=frame.read(p),frame.read(dest/'Game'/name)
        assert a['conditions']==b['conditions'] and a['frame']==b['frame'] and camera.compare(a,b)['same_pixel_map']
        x=read(p).astype('f')
        y=read(dest/'Game'/name).astype('f')
        assert np.array_equal(x[:,:,3],y[:,:,3])
        mask=x[:,:,3]==255
        h,k,t=p.stem.split('-')
        ref=read(src/'Game'/(h+'-O-'+t+'.png')).astype('f')
        diff=lambda im:float(abs(im[mask,:3]-y[mask,:3]).mean())
        if k=='O':
            control_peak=max(control_peak,int(abs(x-y).max()))
            assert control_peak<=1 and diff(x)<.001
        observations.append([name,diff(x),diff(ref)])
    assert len(observations)==96
    data['control_peak']=control_peak
    (dest/'errors.json').write_text(json.dumps(observations,indent=2))
    for k in 'AB':
        rows=[r for r in observations if r[0].split('-')[1]==k]
        group=np.array([r[1:]for r in rows])
        assert (group[:,0]<group[:,1]).all()
        data[k].update(bytes=(dest/k/'Spitter.glb').stat().st_size,
            full_bytes=(src/k/'Spitter.glb').stat().st_size,mean=group.mean(axis=0).tolist(),
            worst=max(rows,key=lambda r:r[1]))
    page=Image.new('RGB',(1496,1132),BG)
    title(page,'Плевун    /    Разрешение карт','Godot 4.8     ·     49°     /     100 %')
    heads(page,[('0','Исходник 1К'),('А','Процедура 1К'),('Б','Klein 1К'),('Б','Klein 2К')])
    y=170
    for h,t,text in [('150','000','Покой'),('cold200','080','Перед выстрелом'),('300','110','После выброса')]:
        size=int(h.replace('cold',''))
        label(page,(43,y+18),str(size)+' пикселей   ·   '+text,19,DIM)
        for j,(k,d) in enumerate([('O',src),('A',dest),('B',dest),('B',src)]):
            p=d/'Game'/(h+'-'+k+'-'+t+'.png')
            tile=panel(346,size+47).copy()
            pic=Image.open(p)
            top=round(224+size*.144)-(size+47)//2
            x0,y0,x1,y1=pic.getbbox()
            assert x0>83 and x1<429 and y0>top and y1<top+size+47
            place(tile,pic.crop((83,top,429,top+size+47)),(173,(size+47)//2))
            page.paste(tile,(42+356*j,y+43))
        y+=size+100
    page.save(src/'Compact.png')
    print(data)
    (dest/'summary.json').write_text(json.dumps(data,indent=2))
if __name__=='__main__':
    (make if sys.argv[2]=='make' else compare)(Path(sys.argv[1]))