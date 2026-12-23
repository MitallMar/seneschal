"""Direct3D-only comparison with identical cameras. Cross section from the GLB triangles."""
import sys,json,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'direct3d01'))
from measure import inspect,read,sha,np,Image
from publish import label,new,ink,gold,soft,tile
from PIL import ImageDraw
r=Path('outputs/pack01').resolve()
concept=r.parent/'pixal-ustye-01/input/Seneschal/Ustye01/pack/01_front.png'
phases=['base','refined']
def section(p):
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
    def cut(tr,plane,axis):
        u=tr[(tr[:,:,axis].min(axis=1)<plane)&(tr[:,:,axis].max(axis=1)>plane)]
        b=np.roll(u,1,axis=1)
        ind=(u[:,:,axis]<plane)!=(b[:,:,axis]<plane)
        u,b=u[ind],b[ind]
        return u+((plane-u[:,axis])/(b[:,axis]-u[:,axis]))[:,None]*(b-u)
    seg=cut(tr,1e-6,1).reshape(-1,2,3)
    hits={}
    for x in [-.205,.205]:
        # Only one direction along a segment is needed.
        u,v=seg.transpose(1,0,2)
        sel=(u[:,0]<x)!=(v[:,0]<x)
        u,v=u[sel],v[sel]
        z=u[:,2]+(x-u[:,0])/(v[:,0]-u[:,0])*(v[:,2]-u[:,2])
        hits[str(x)]=sorted((-z).round(5).tolist())
    return seg[:,:,[0,2]],hits

def publish():
    result={}
    page=new(2176,1640)
    label(page,40,52,'Устье    /    Ранец',42,ink,True)
    label(page,2135,54,'Геометрия   •   Один рисунок анфас   •   Direct3D-V3 1.1',27,soft,False,'rm')
    for j,title in enumerate(['Рисунок','Болванка Blender','После Direct3D']):
        x=40+j*704
        label(page,x,134,title,28,gold if j==2 else ink,True)
        if j==0:
            src=Image.open(concept).convert('RGB')
            page.paste(src.resize((688,688),Image.Resampling.LANCZOS),(x,177))
        else:
            tile(page,x,177,688,688,r/phases[j-1],'F')
    for i,phase in enumerate(phases):
        d=r/phase
        m=read(d/'mesh.json')
        rec=inspect(r/(phase+'.glb'),m)
        rec['sha256']=sha(r/(phase+'.glb'))
        result[phase]=rec
        seg,rec['section']=section(r/(phase+'.glb'))
        for k in m['axes']:
            box=Image.open(d/(k+'.png')).getbbox()
            assert box and min(box)>0 and max(box)<1440
        for j,k in enumerate(['Q','S']):
            x=40+528*(j*2+i)
            label(page,x,926,['До','После'][i]+['  ·  клапан','  ·  лямки'][j],25,gold if i else ink,True)
            tile(page,x,972,512,512,d,k)
        label(page,40+i*1056,1563,['Blender','Direct3D'][i]+'     /     '+f"{rec['triangles']:,}".replace(',',' ')+' треугольников',26,soft)
    for k in ['camera_center','ortho','axes','blender']:
        assert read(r/'base/mesh.json')[k]==read(r/'refined/mesh.json')[k]
    page.save(r/'comparison.jpg',quality=96,subsampling=0)
    page.thumbnail((1130,900),Image.Resampling.LANCZOS)
    page.save(r/'preview.jpg',quality=95)
    plate=new(2050,2130)
    label(plate,40,55,'Ранец    /    До и после',40,ink,True)
    for j,k in enumerate('FLBRQST'):
        for i,phase in enumerate(phases):
            x=40+(j%2)*996+i*492
            y=112+(j//2)*500
            label(plate,x,y+14,['Blender','Direct3D'][i],21,[ink,gold][i],True)
            tile(plate,x,y+43,480,441,r/phase,k,(0,0,1440,1440))
    label(plate,1036,1626,'Сечение по середине высоты',22,soft,True)
    for i,phase in enumerate(phases):
        page_draw=ImageDraw.Draw(plate)
        seg,_=section(r/(phase+'.glb'))
        for (x,z),(u,v) in seg:
            page_draw.line((1280+i*490+x*473,1880+z*473,1280+i*490+u*473,1880+v*473),fill=[ink,gold][i],width=3)
    plate.save(r/'views.png')
    (r/'metrics.json').write_text(json.dumps(result,indent=2))
    print(result)
if __name__=='__main__':publish()
