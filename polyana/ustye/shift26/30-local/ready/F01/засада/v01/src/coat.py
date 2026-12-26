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
def padded(output,tag,valid,indexes,data,filename):
    a=np.zeros(tag.shape+(3,),np.uint8)
    a[valid]=np.uint8(np.round(saturate(data)*255))
    a=a[tuple(indexes)]
    Image.fromarray(a).save(output/filename,compress_level=4)
