"""One atlas for two single-mesh shafts. Bake subtle tooling, patina and seam depth."""
from pathlib import Path
import cv2 as cv,numpy as np,sys
R=Path(sys.argv[1]);src=R/'Source'/'Quarry';out=R/'Study'
out.mkdir(exist_ok=True)
def get(k):
    return cv.resize(cv.imread(str(src/f'Block_{k}.jpg')),(1536,1536)).astype('f')[:,:,::-1]/255.
w=1536;h=1536
y,x=np.mgrid[0:h,0:w].astype('f')
z=1.72*(1-y/h)
edge=np.zeros_like(z)
seed=np.random.default_rng(216)
for i in range(1,5):
    zz=.344*i+.0021*np.sin(x*.021+i*4.3)+.0012*np.sin(x*.057+i*2.7)+.0008*np.cos(x*.113+i*.69)
    depth=.0078+.0023*np.cos(x*.014+i*1.1)
    edge+=np.exp(-abs(z-zz)/depth)
tone=np.array([.88,1.04,.91,1.08,.96],dtype='f')
idx=np.clip((z/.344).astype(int),0,4)
m=get('Color')
n=get('Normal')*2-1
for i in range(5):
    sl=idx==i
    m[sl]=np.roll(m,i*251,axis=1)[sl]
    n[sl]=np.roll(n,i*251,axis=1)[sl]
m*=np.clip((1.-edge*.91)*tone[idx],0,1.1)[:,:,None]
n[:,:,1]+=np.gradient(edge,axis=0)*9
n/=np.linalg.norm(n,axis=2,keepdims=True)
for k,b in [('Color',m),('Normal',.5+.5*n)]:
    cv.imwrite(str(out/(k+'.jpg')),np.clip(b[:,:,::-1]*255+.5,0,255).astype('uint8'),[cv.IMWRITE_JPEG_QUALITY,96])
