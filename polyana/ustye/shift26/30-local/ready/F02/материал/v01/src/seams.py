"""Sample matching UV seam edges over the body at 7 interior points per edge."""
from pathlib import Path
import numpy as np
from PIL import Image
import sys
sys.path.insert(0,str(Path(__file__).parent))
from skin import *
from scipy.ndimage import map_coordinates
def check(d):
    img=np.array(Image.open(d/'BaseColor.png').convert('RGB')).astype('f4')
    g=glb(d/'F02.glb')
    s=surface(g)[0]
    uv,f=s['uv'],s['f']
    xx,ids=np.unique(s['v'],axis=0,return_inverse=True)
    ids=ids.ravel()
    pairs={}
    for tri in f:
        for i,j in zip(tri,np.roll(tri,1)):
            if ids[i]>ids[j]:i,j=j,i
            pairs.setdefault((ids[i],ids[j]),[]).append((i,j))
    chosen=[]
    for k,e in pairs.items():
        assert len(e)==2
        if not np.allclose(uv[list(e[0])],uv[list(e[1])],atol=1.e-6):chosen.append(e)
    t=np.linspace(.125,.875,7)
    seq=uv[np.asarray(chosen)]
    pts=seq[:,:,0,None,:]*(1-t[:,None])+seq[:,:,1,None,:]*t[:,None]
    coords=(pts[:,:,:,::-1]*2048-.5).transpose(3,0,1,2)
    sampled=np.stack([map_coordinates(img[:,:,k],coords,order=1,mode='nearest') for k in range(3)],axis=3)
    diff=np.abs(sampled[:,0]-sampled[:,1]).mean(axis=2)
    out=dict(edges=len(chosen),samples=diff.size,units='mean absolute sRGB channel difference 0..255',median=float(np.median(diff)),p95=float(np.percentile(diff,95)),maximum=float(diff.max()))
    save(d/'seam.json',out);print(out)
if __name__=='__main__':check(Path(sys.argv[1]))
