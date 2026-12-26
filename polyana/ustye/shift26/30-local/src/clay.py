"""CPU rasterizer and checks for static, single-primitive Pixal output. glTF Y-up, +Z nose."""
import os,sys,struct,json,time,math,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from numba import njit
sys.path.insert(0,str(Path('polyana/comfy/pixal_orc').resolve()))
import mesh_check
SLOTS=['01_front','02_nose_left','03_back','04_nose_right','05_top','06_below','07_high','08_low']
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,d):
    with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
class GLB:
    def __init__(self,p):
        with p.open('rb') as f:
            magic,rev,total,size,kind=struct.unpack('<4sIII4s',f.read(20))
            assert magic==b'glTF' and rev==2 and kind==b'JSON' and total==p.stat().st_size
            self.j=j=json.loads(f.read(size))
            ln,typ=struct.unpack('<I4s',f.read(8))
            self.buf=bytearray(f.read(ln))
            assert typ==b'BIN\0' and f.tell()==total
        assert j['nodes']==[{'mesh':0}] and len(j['meshes'])==1 and not j.get('skins') and not j.get('animations')
        self.p,=j['meshes'][0]['primitives']
        self.idx=self.p['attributes']['POSITION']
        self.v=self.read(self.idx,3)
        self.n=self.read(self.p['attributes']['NORMAL'],3)
        self.f=self.read(self.p['indices'],1).reshape(-1,3)
        assert np.isfinite(self.v).all() and np.isfinite(self.n).all() and self.f.max()<len(self.v)
    def read(self,idx,dim):
        a=self.j['accessors'][idx]
        b=self.j['bufferViews'][a['bufferView']]
        t={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        assert b.get('byteStride',dim*np.dtype(t).itemsize)==dim*np.dtype(t).itemsize
        return np.frombuffer(self.buf,dtype=t,count=a['count']*dim,offset=b.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,dim)
    def write(self,p):
        self.j['accessors'][self.idx].update(min=self.v.min(0).tolist(),max=self.v.max(0).tolist())
        raw=json.dumps(self.j,ensure_ascii=False,separators=(',',':')).encode('utf-8')
        raw+=b' '*(-len(raw)%4)
        with p.open('xb') as f:
            f.write(struct.pack('<4sIII4s',b'glTF',2,len(raw)+28+len(self.buf),len(raw),b'JSON'))
            f.write(raw);f.write(struct.pack('<I4s',len(self.buf),b'BIN\0'));f.write(self.buf)
def components(v,f):
    p,idx=np.unique(v,axis=0,return_inverse=True)
    t=idx.ravel()[f]
    edge=coo_matrix((np.ones(t.size,dtype=np.uint8),(t.ravel(),np.roll(t,1,1).ravel())),shape=(len(p),len(p)))
    n,l=connected_components(edge,directed=False)
    return int(n),np.sort(np.bincount(l))[::-1][:12].tolist()
def supports(v,f,z):
    pick=v[:,1]<z
    ids=f[pick[f].all(1)]
    if not len(ids):return []
    p,idx=np.unique(v[ids].reshape(-1,3),axis=0,return_inverse=True)
    t=idx.ravel().reshape(-1,3)
    edge=coo_matrix((np.ones(t.size,dtype=np.uint8),(t.ravel(),np.roll(t,1,1).ravel())),shape=(len(p),len(p)))
    n,l=connected_components(edge,directed=False)
    stats=[]
    for i in np.argsort(np.bincount(l))[::-1]:
        a=p[l==i]
        if len(a)<4:continue
        lo,hi=a.min(0),a.max(0)
        x,y,z0=(lo+hi)/2
        stats.append(dict(x=round(float(x),4),y=round(float(-z0),4),min_z=round(float(lo[1]),4),positions=len(a),extent=np.round((hi-lo)[[0,2,1]].astype(float),4).tolist()))
    return stats
@njit(cache=False)
def raster(pos,norm,faces,size):
    depth=np.full((size,size),-100.,np.float32)
    image=np.zeros((size,size),np.float32)
    for it in range(len(faces)):
        i,j,k=faces[it]
        x0,y0,z0=pos[i];x1,y1,z1=pos[j];x2,y2,z2=pos[k]
        det=(x1-x0)*(y2-y0)-(y1-y0)*(x2-x0)
        if abs(det)<1e-8:continue
        for y in range(max(0,math.ceil(min(y0,y1,y2))),min(size-1,math.floor(max(y0,y1,y2)))+1):
            for x in range(max(0,math.ceil(min(x0,x1,x2))),min(size-1,math.floor(max(x0,x1,x2)))+1):
                u=((x-x0)*(y2-y0)-(y-y0)*(x2-x0))/det
                w=((y-y0)*(x1-x0)-(x-x0)*(y1-y0))/det
                a=1-u-w
                if min(a,u,w)<-1e-5:continue
                z=a*z0+u*z1+w*z2
                if z<=depth[y,x]:continue
                depth[y,x]=z
                nx=a*norm[i,0]+u*norm[j,0]+w*norm[k,0]
                ny=a*norm[i,1]+u*norm[j,1]+w*norm[k,1]
                nz=a*norm[i,2]+u*norm[j,2]+w*norm[k,2]
                length=max(.0001,(nx*nx+ny*ny+nz*nz)**.5)
                nx/=length;ny/=length;nz/=length
                key=max(0.,-.48*nx+.61*ny+.63*nz)
                fill=max(0.,.78*nx-.23*ny+.39*nz)
                spec=max(0.,-.267*nx+.338*ny+.903*nz)**22
                image[y,x]=.18+.58*key+.27*fill+.08*spec+.09*max(0.,1-nz)**2
    return depth,image
def render(v,n,f,az,el,size=1024,extent=1.1):
    a,e=np.radians([az,el])
    eye=np.array([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)])
    right=np.array([np.cos(a),0,-np.sin(a)])
    basis=np.asarray([right,np.cross(eye,right),eye],dtype=np.float32).T
    pos=(v@basis)*np.array([size/extent,-size/extent,1],np.float32)+np.array([size*.5-.5,size*.5-.5,0],np.float32)
    depth,image=raster(pos,n@basis,f,size)
    # Screen-space cavity from the frontmost surface only. No baked texture is used.
    mask=depth>-90
    z=np.where(mask,depth,0)
    damp=np.zeros_like(depth)
    for r in (3,11,29):
        d=ndi.uniform_filter(z,size=r)/np.maximum(.01,ndi.uniform_filter(mask.astype('f4'),size=r))
        damp+=np.clip((d-z)*size/r,0,.7)*.23
    image*=1-damp
    rgb=np.where(mask[:,:,None],image[:,:,None]*np.array([237,226,207],np.float32),np.array([27,34,41],np.float32))
    return Image.fromarray(np.uint8(np.clip(rgb,0,255))),mask
def check(p,d,name,dim,axis,source=None):
    start=time.monotonic()
    g=GLB(p)
    raw=g.v.copy()
    d.mkdir(exist_ok=False,parents=True)
    output=d/(name+'_dense.glb')
    scale=dim/float(np.ptp(raw[:,axis]))
    shift=(raw.min(0)+raw.max(0))/2;shift[1]=raw[:,1].min()
    band=dim*(.015 if name=='F02' else .035)  # exclude the tail at +8.7 mm
    contact=raw[raw[:,1]<shift[1]+band/scale]
    if len(contact)>1:
        mid=(contact.min(0)+contact.max(0))/2
        shift[[0,2]]=mid[[0,2]]
    g.v[:]=(raw-shift)*scale
    g.write(output)
    test=GLB(output)
    assert np.array_equal(test.v,g.v) and np.array_equal(test.f,g.f) and np.array_equal(test.n,g.n)
    measured=mesh_check.check(output)
    measured.update(original_sha256=sha(p),processed_sha256=sha(output),dimensions_blender=np.ptp(g.v,axis=0)[[0,2,1]].tolist(),scale=scale,shift_gltf=shift.tolist(),components=components(g.v,g.f),near_floor={str(round(t,4)):supports(g.v,g.f,t) for t in (dim*.012,dim*.035,dim*.08)},iou={},views=[])
    angles=[(0,0),(90,0),(180,0),(270,0),(0,90),(0,-90),(-38,32),(36,-19)]
    previews=[]
    for i,(az,el) in enumerate(angles):
        extent=1.1 if i<6 else 1.4
        im,mask=render(raw,g.n,g.f,az,el,extent=extent)
        key=SLOTS[i]
        im.save(d/(key+'.png'))
        yy,xx=np.where(mask)
        measured['views'].append(dict(view=key,azimuth=az,elevation=el,span=extent,bbox=[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)]))
        if source and i<4:
            target=np.asarray(Image.open(source/'alpha'/(key+'.png')))>=128
            measured['iou'][key]=round(float(np.sum(target&mask)/np.sum(target|mask)),5)
            delta=np.array(im)
            delta[target&~mask]=[254,170,54]
            delta[mask&~target]=[71,192,226]
            Image.fromarray(delta).save(d/(key+'_delta.png'))
        previews.append(im)
    sheet=Image.new('RGB',(1536,2720),(19,25,31))
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
    dr=ImageDraw.Draw(sheet)
    for i,im in enumerate(previews):
        x=i%2*768;y=i//2*680
        labels=['Анфас','Нос влево','Сзади','Нос вправо','Сверху','Снизу','Сверху · у правой стороны','Снизу · у левой стороны']
        b=measured['views'][i]['bbox']
        crop=im.crop((0,0,1024,1024))
        crop.thumbnail((760,622),Image.Resampling.LANCZOS)
        sheet.paste(crop,(x+(768-crop.width)//2,y+40))
        dr.text((x+44,y+2),labels[i],font=font,fill=(227,213,187))
    sheet.save(d/'clay.jpg',quality=95,subsampling=0)
    measured['seconds']=round(time.monotonic()-start,3)
    save(d/'mesh.json',measured)
    print(json.dumps({k:v for k,v in measured.items() if k not in ('views','near_floor')},ensure_ascii=False))
    for k,v in measured['near_floor'].items():print('Components under',k,len(v))
if __name__=='__main__':check(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],float(sys.argv[4]),int(sys.argv[5]),Path(sys.argv[6]) if len(sys.argv)>6 else None)
