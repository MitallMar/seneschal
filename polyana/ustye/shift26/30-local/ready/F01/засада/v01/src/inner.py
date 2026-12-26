from pathlib import Path
import numpy as np,sys,json
from numba import njit
from scipy import ndimage as ndi
from PIL import Image
@njit
def raster(v,uv,size):
    depth=np.full((size,size),-100.,np.float32)
    ids=np.zeros((size,size),np.int32)
    for it in range(len(v)):
        x0,y0,z0=v[it,0];x1,y1,z1=v[it,1];x2,y2,z2=v[it,2]
        det=(x1-x0)*(y2-y0)-(y1-y0)*(x2-x0)
        if abs(det)<1e-8:continue
        for y in range(max(0,int(np.ceil(min(y0,y1,y2)))),min(size-1,int(np.floor(max(y0,y1,y2))))+1):
            for x in range(max(0,int(np.ceil(min(x0,x1,x2)))),min(size-1,int(np.floor(max(x0,x1,x2))))+1):
                u=((x-x0)*(y2-y0)-(y-y0)*(x2-x0))/det
                w=((y-y0)*(x1-x0)-(x-x0)*(y1-y0))/det
                a=1-u-w
                if min(a,u,w)<-1e-5:continue
                z=a*z0+u*z1+w*z2
                if z<=depth[y,x]:continue
                depth[y,x]=z
                tx=int((a*uv[it,0,0]+u*uv[it,1,0]+w*uv[it,2,0])*2048)
                ty=int((a*uv[it,0,1]+u*uv[it,1,1]+w*uv[it,2,1])*2048)
                ids[y,x]=ty*2048+tx
    hist=np.bincount(ids.ravel(),minlength=2048*2048).reshape((2048,2048));hist[0,0]=0
    return hist
def seen(d,frame,az,el):
    a,e=np.radians([az,el])
    eye=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)])
    right=np.array([np.cos(a),np.sin(a),0])
    basis=np.asarray([right,np.cross(eye,right),eye],dtype=np.float32).T
    data=np.load(d/f'f{frame}.npz')
    size=2064
    q=data['v']@basis
    q[:,:,:2]=q[:,:,:2]*size/2.1+size*.5
    return raster(q,data['uv'],size).astype('f4')
def check(d,p,prepare):
    colors=np.asarray(Image.open(p/'BaseColor.png')).astype('f4')
    yellow=(colors[:,:,0]>188)&(colors[:,:,0]-colors[:,:,2]>91)
    data={};all_angles=[(20,39),(38,49),(0,54),(-15,39),(36,22)]
    for a,e in all_angles:
        data[a,e]=[seen(d,t,a,e) for t in (0,19,32)]
        print(a,e,[(int(m[yellow].sum()),int(m.sum())) for m in data[a,e]])
    if prepare:
        # Keep a bright abrasion only on interior areas that are physically covered when the claw closes.
        base=sum((d[0] for d in list(data.values())[:3]))
        covered=ndi.gaussian_filter(np.minimum(1.,base),2.)
        lift=np.clip((.38-covered)*4.3,0.,1.)
        np.save(d/'inner.npy',lift)
if __name__=='__main__':check(Path(sys.argv[1]),Path(sys.argv[2]),'--prepare' in sys.argv)
