"""Split isolated colliding texels at the folded UVs of pointed extremities."""
from numba import njit
import numpy as np
import cv2


@njit
def scan(uv,size):
    dst=np.full((size,size),-1,np.int32)
    bad=np.zeros(len(uv),np.bool_)
    for i in range(len(uv)):
        p=uv[i]*size-.5
        a=p[0]
        u=p[1]-a
        v=p[2]-a
        det=u[0]*v[1]-u[1]*v[0]
        for y in range(max(0,int(np.ceil(p[:,1].min()))),min(size,int(p[:,1].max())+1)):
            for x in range(max(0,int(np.ceil(p[:,0].min()))),min(size,int(p[:,0].max())+1)):
                b=((x-a[0])*v[1]-(y-a[1])*v[0])/det
                c=((y-a[1])*u[0]-(x-a[0])*u[1])/det
                if b>=0. and c>=0. and b+c<=1.:
                    if dst[y,x]>=0 and min(b,c,1-b-c)>.00001:
                        bad[i]=True
                    dst[y,x]=i
    return bad,dst


def fix(uv):
    uv=uv.astype(float)
    coarse,occupied=scan(uv,2048)
    fine,_=scan(uv,4096)
    picked=np.flatnonzero(coarse|fine)
    occupied=np.uint8(occupied>=0)
    if len(picked)>70:
        raise ValueError("unfold again")
    for idx in picked:
        raw=uv[idx]*2048
        dims=np.ceil(np.ptp(raw,axis=0)).astype(int)+2
        w,h=dims+14
        integral=cv2.integral(occupied)
        free=(integral[h:,w:]+integral[:-h,:-w]-integral[:-h,w:]-integral[h:,:-w])==0
        if not free.any():
            raise ValueError("no room for UV seam")
        y,x=np.unravel_index(np.argmax(free),free.shape)
        occupied[y:y+h,x:x+w]=1
        uv[idx]=(raw-raw.min(0)+[x+8,y+8])/2048.
    print("extra UV charts",len(picked))
    return uv.astype("f")
