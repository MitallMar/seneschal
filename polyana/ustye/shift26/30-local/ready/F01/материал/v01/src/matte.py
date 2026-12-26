"""F01 two-coat trial. UV raster in glTF V-down. Microrelief is sampled on the original mesh."""
import sys,time,math,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from skin import *
from scipy import ndimage as ndi
from numba import njit
N=2048
@njit(cache=False)
def fill(v,uv,c,f,kind,xyz,pig,tag,overlap):
    n=len(xyz)
    for i,tri in enumerate(f):
        p,q,r=tri
        x0,y0=uv[p];x1,y1=uv[q];x2,y2=uv[r]
        det=(x1-x0)*(y2-y0)-(y1-y0)*(x2-x0)
        if abs(det)<1.e-9:continue
        for y in range(max(0,math.ceil(min(y0,y1,y2))),min(n-1,math.floor(max(y0,y1,y2)))+1):
            for x in range(max(0,math.ceil(min(x0,x1,x2))),min(n-1,math.floor(max(x0,x1,x2)))+1):
                u=((x-x0)*(y2-y0)-(y-y0)*(x2-x0))/det
                w=((y-y0)*(x1-x0)-(x-x0)*(y1-y0))/det
                a=1-u-w
                if min(a,u,w)<-1e-6:continue
                if tag[y,x]>0 and min(a,u,w)>1e-5:
                    dx=0.
                    for k in range(3):dx+=abs(xyz[y,x,k]-(a*v[p,k]+u*v[q,k]+w*v[r,k]))
                    if dx>1e-4:overlap[y,x]=1
                tag[y,x]=kind[i]
                for k in range(3):
                    xyz[y,x,k]=a*v[p,k]+u*v[q,k]+w*v[r,k]
                    pig[y,x,k]=a*c[p,k]+u*c[q,k]+w*c[r,k]
def fields(g):
    xyz=np.zeros((N,N,3),'f4')
    pig=np.zeros_like(xyz)
    tag=np.zeros((N,N),'i2')
    overlap=np.zeros((N,N),'u1')
    islands=load(source/'atlas.json')
    for s in surface(g):
        f=s['f']
        uv=s['uv'].astype('f4')
        cent=uv[f].mean(axis=1);cent[:,1]=1-cent[:,1]
        kind=np.zeros(len(f),'i2')
        for i,entry in enumerate(islands):
            x,y,w,h=entry['box_uv']
            inside=(cent[:,0]>=x-1e-5)&(cent[:,0]<=x+w+1e-5)&(cent[:,1]>=y-1e-5)&(cent[:,1]<=y+h+1e-5)
            assert not (kind[inside]>0).any()
            kind[inside]=i+1
        assert np.all(kind>0),int((kind==0).sum())
        fill(s['v'],uv*N-.5,s['color'],f,kind,xyz,pig,tag,overlap)
    print('lit',np.count_nonzero(tag),'overlap',np.count_nonzero(overlap),flush=True)
    assert not overlap.any()
    return xyz,pig,tag,[None]+[e['label'] for e in islands]
def srgb(a):
    a=np.clip(a,0,1)
    return np.where(a<.0031308,12.92*a,1.055*np.maximum(a,0)**(1/2.4)-.055)
def noise(rng,x,y,z,rate):
    grid=rng.standard_normal((83,83,83),dtype=np.float32)
    return ndi.map_coordinates(grid,np.array([x*rate+31,y*rate+43,z*rate+22],dtype=np.float32),order=1,mode='grid-wrap')
def saturate(a):return np.clip(a,0.,1.)
def smooth(a):
    b=saturate(a)
    return b*b*(3-2*b)
def paint(xyz,pig,tag,names):
    valid=(tag>0)
    idx=tag[valid]
    v=xyz[valid]
    c=srgb(pig[valid])
    x,z,y=v.T;y=-y
    rng=np.random.default_rng(20261226)
    def group(*starts):return np.isin(idx,[i for i,s in enumerate(names) if s and s.startswith(starts)])
    shield=group('shield')
    eyes=group('eye.','iris.','pupil.','glint.')
    joint=group('ankle.','knee.','socket.','elbow.','wrist.')
    claw=group('palm.R','finger.R','tooth.')
    accent=group('inclusion','posterior')
    sx=x*.87-y*.33
    sy=x*.28+y*.98
    macro=noise(rng,sx,sy*1.65,z,9.)
    stria=noise(rng,sx,sy*3.1,z*1.4,29.)
    middle=noise(rng,sx,sy,z,53.)
    grain=noise(rng,x,y,z,196.)
    sand=noise(rng,x,y,z,439.)
    chips=smooth((grain+middle*.4+.26*stria-.85)*2.1)
    planes=noise(rng,sx,sy*1.5,z,16.)
    radial=np.sqrt((x/.435)**2+(y/.316)**2)
    course=radial+.027*stria+.05*macro
    ridge=np.exp(-((course-.87)/.022)**2)*smooth((middle+1.6)*.5)
    sharp=np.exp(-((course-.75)/.014)**2)*smooth((stria+.3)*.65)
    border=smooth((radial-.9)*12)*smooth((z-.245)*50)
    broad=smooth(2*(macro*.48+.26*stria+planes*.65))
    flake=smooth((middle*.62+grain*.25+sand*.23-.48)*3.3)
    s=np.where(shield,1.,.5).astype('f4')
    s[eyes]=0
    s[joint]=.23;s[claw]=.72;s[accent]=.37
    mottling=.075*macro+.064*planes+.065*stria+.061*middle+.050*grain+.044*sand
    mult=1+s*mottling
    col=c*mult[:,None]
    # Stone plates reveal cooler slate between buff planes. Worn edges use the same pigment as the claw.
    soot=shield*(1-.78*border)*smooth((z-.255)*15)*(.53+.33*broad)
    slate=np.array([.274,.263,.259],'f4')*mult[:,None]+.025*middle[:,None]
    col+=(slate-col)*soot[:,None]
    col+=(np.array([.735,.613,.459],'f4')-col)*(shield*border*(.49+.15*grain))[:,None]
    col+=(np.array([.78,.682,.539],'f4')-col)*(s*(.22*chips+.14*flake)+shield*ridge*.40)[:,None]
    col*=1-(shield*sharp*.23+s*.067*smooth((-.94-grain+.22*middle)*3))[:,None]
    col+=(np.array([.94,.76,.53],'f4')-col)*(claw*(.08+.20*chips+.11*smooth((-y-.6)*11)))[:,None]
    col[eyes]=c[eyes]
    col[joint]=col[joint]*.89
    rough=np.clip(.746+.055*stria+.037*sand-.058*flake-.14*claw-.113*shield*border+.08*joint,.39,.91)
    rough[eyes]=.28
    # Height in metres. The displaced surface is evaluated at texel centres and converted to tangent-space normals.
    h=s*(.00068*macro+.00039*planes+.00033*stria+.00026*middle+.000115*grain+.000065*sand+.00018*chips)
    h+=shield*(.00065*ridge-.0009*sharp)
    height=np.zeros(tag.shape,'f4')
    height[valid]=h
    normal=np.zeros_like(pig)
    for axis,sign in [(1,-1),(0,1)]:
        before=np.roll(xyz,1,axis)
        after=np.roll(xyz,-1,axis)
        same=(np.roll(tag,1,axis)==tag)&(np.roll(tag,-1,axis)==tag)
        distance=np.sqrt(np.sum((after-before)**2,axis=2))
        deriv=(np.roll(height,-1,axis)-np.roll(height,1,axis))/np.maximum(distance,1e-6)
        normal[:,:,1-axis]=np.where(same,sign*np.clip(deriv,-.48,.48),0.)
    normal[:,:,2]=1.
    nn=normal[valid]
    nn/=np.linalg.norm(nn,axis=1)[:,None]
    orm=np.ones((len(nn),3),'f4');orm[:,1]=rough;orm[:,2]=0
    return saturate(col),orm,nn*.5+.5
def padded(output,tag,valid,indexes,data,filename):
    a=np.zeros(tag.shape+(3,),np.uint8)
    a[valid]=np.uint8(np.round(saturate(data)*255))
    a=a[tuple(indexes)]
    Image.fromarray(a).save(output/filename,compress_level=4)
def build(d,ai=None):
    start=time.monotonic()
    assert not (root/'00-stage/STOP.md').exists()
    assert sha(model)==load(stage/'inputs.json')['animated']
    d.mkdir(exist_ok=False,parents=True)
    xyz,pig,tag,names=fields(glb(model))
    valid=tag>0
    col,orm,normal=paint(xyz,pig,tag,names)
    nearest=ndi.distance_transform_edt(~valid,return_distances=False,return_indices=True)
    if ai:
        src=np.asarray(Image.open(ai).convert('RGB'))
        assert src.shape==xyz.shape
        mask=np.isin(tag[valid],[1,2])
        col[mask]=src[valid][mask]/255
    for data,filename in [(col,'BaseColor.png'),(orm,'ORM.png'),(normal,'Normal.png')]:padded(d,tag,valid,nearest,data,filename)
    result=variant(d)
    result.update(seconds=round(time.monotonic()-start,2),painted_pixels=int(valid.sum()),islands=len(names)-1,shell_pixels=int(np.isin(tag,[1,2]).sum()),ai_input=sha(ai) if ai else None)
    print(result)
    save(d/'proof.json',result)
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None)
