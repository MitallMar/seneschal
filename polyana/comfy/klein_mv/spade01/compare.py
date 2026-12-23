"""Static frames and true centre sections from the four exported meshes."""
from pathlib import Path
import sys,struct,json
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'direct3d01'))
from publish import new,label,tile,soft,gold,ink
from measure import inspect,read,sha,np,Image
from PIL import ImageDraw
r=Path('outputs/spade01').resolve()
pix=r.with_name('gear07pixal')/'case7'
prior=r.with_name('gear07d3')/'case7'
frames=[prior/'before',prior/'after',r/'base',r/'refined']
files=[pix/'model.glb',prior/'model.glb',r/'base.glb',r/'refined.glb']
names=['Pixal3D','Pixal3D → Direct3D','Blender','Blender → Direct3D']
def cut(p):
    with p.open('rb') as f:
        f.seek(12)
        n,t=struct.unpack('<I4s',f.read(8))
        j=json.loads(f.read(n))
        n,t=struct.unpack('<I4s',f.read(8))
        buf=f.read(n)
    a,=j['meshes'][0]['primitives']
    assert all(not set(o)&{'translation','rotation','scale','matrix'} for o in j['nodes'])
    def arr(k,d):
        b=j['accessors'][k]
        return np.frombuffer(buf,{5123:'<u2',5125:'<u4',5126:'<f4'}[b['componentType']],b['count']*d,
            j['bufferViews'][b['bufferView']].get('byteOffset',0)+b.get('byteOffset',0)).reshape(-1,d)
    vertices=arr(a['attributes']['POSITION'],3).astype(float)
    tr=vertices[arr(a['indices'],1).reshape(-1,3)]
    plane=(vertices[:,0].min()+vertices[:,0].max())*.5+1e-7
    u=tr[(tr[:,:,0].min(axis=1)<plane)&(tr[:,:,0].max(axis=1)>plane)]
    b=np.roll(u,1,axis=1)
    ind=(u[:,:,0]<plane)!=(b[:,:,0]<plane)
    u,b=u[ind],b[ind]
    cross=u+((plane-u[:,0])/(b[:,0]-u[:,0]))[:,None]*(b-u)
    return cross[:,[2,1]].reshape(-1,2,2)
def paint():
    result=[]
    plate=new(1680,1380)
    label(plate,40,52,'Берег    /    Четыре версии лопатки',39,ink,True)
    label(plate,40,108,'Один рисунок Klein   ·   Вид спереди, профиль и продольное сечение по центру',25,soft)
    detail=new(1680,1640)
    label(detail,40,50,'Берег    /    Полотно и втулка',38,ink,True)
    for i,(p,d,name) in enumerate(zip(files,frames,names)):
        m=read(d/'mesh.json')
        for k in ['axes','ortho','camera_center']:assert m[k]==read(frames[0]/'mesh.json')[k]
        for k in m['axes']:
            box=Image.open(d/(k+'.png')).getbbox()
            assert box and min(box)>0 and max(box)<1440
        record=inspect(p,m)
        record.update(model=sha(p),name=name)
        x=40+403*i
        for page,y in [(plate,166),(detail,116)]:label(page,x,y,name,26,gold if i%2 else ink,True)
        for k,offset,w in [('F',0,222),('L',225,168)]:
            # Leave enough horizontal room for the original split blade.
            tile(plate,x+offset,202,w,614,d,k,(720-(260 if k=='F' else 196),0,720+(260 if k=='F' else 196),1440))
        for j,k in enumerate('FQBL'):
            tile(detail,x,154+j*368,394,362,d,k,(390,775,1050,1435) if k!='Q' else (365,722,1075,1432))
        seg=cut(p)
        draw=ImageDraw.Draw(plate)
        draw.rectangle((x,849,x+392,1285),fill='#20292e')
        for (z,h),(z2,h2) in seg:
            if min(h,h2)>-.085: continue
            draw.line((x+196-z*970,862-(h+.085)*970,x+196-z2*970,862-(h2+.085)*970),fill=gold if i%2 else ink,width=3)
        label(plate,x,1324,f"{record['triangles']:,} треуг.".replace(',',' '),22,soft)
        result.append(record)
    plate.save(r/'comparison.png')
    detail.save(r/'details.jpg',quality=96,subsampling=0)
    plate.thumbnail((1100,950),Image.Resampling.LANCZOS)
    plate.save(r/'preview.jpg',quality=95)
    (r/'metrics.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(result))
if __name__=='__main__':paint()
