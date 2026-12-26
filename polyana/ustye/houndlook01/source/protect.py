"""Confine GameAsset pigment to reliable observations. Keep both support maps byte-identical."""
import sys,json,shutil
import cv2 as cv,numpy as np
from pathlib import Path
cv.setNumThreads(2)
work=Path(sys.argv[1]);dest=Path(sys.argv[2])/'E'
root=Path(__file__).parent.parent
samples=root/'samples'
source=work/'original/30-surface/v05/maps/2k'
dest.mkdir(exist_ok=False,parents=True)
def load(p):return cv.imread(str(p))[:,:,::-1].astype('f')
raw=load(samples/'tex01_base_00001_.png')
mask=cv.imread(str(samples/'tex01_seen_00001_.png'),0)>127
ref=load(source/'albedo.png')
r=np.memmap(work/'atlas0.f32',dtype='float32',mode='r',shape=(2048,2048,15))
valid=r[:,:,13]>=0
alignment=float(np.sum(mask&valid)/np.sum(mask))
assert alignment>.99
x,y,z,nx,ny,nz,u,v,S,T,L,W,K,mat,part=r[valid].T
def ramp(a,b,t):
    t=np.clip((t-a)/(b-a),0,1)
    return t*t*(3-2*t)
a=ref[valid]
b=raw[valid]
weight=np.zeros(len(mat),'f')
skin=(mat==0)&(part!=7)
blade=np.isin(mat,[10,11,12])
score=cv.GaussianBlur(mask.astype('f'),(0,0),5.)[valid]
weight[skin]=.62*score[skin]
weight[blade]=.89*score[blade]
weight[mat==13]=.73*score[mat==13]
# An amber reflection on a skin island is an unwanted projection across the seam.
amber=ramp(1.43,2.1,b[:,0]/(b[:,2]+1))*ramp(96,148,b[:,0])
weight[skin]*=(1.-amber[skin])*(1.-ramp(.76,.97,y[skin]))
weight[blade]*=ramp(1.24,1.66,b[blade,0]/(b[blade,2]+1.))
under=ramp(.06,-.86,nz)*ramp(-.66,-.46,y)*ramp(.89,.64,y)
socks=ramp(.32,.08,z)
base=a.copy()
base[skin]=(a[skin]-np.array([105,68,71]))*.76+np.array([110,70,62])
base[skin]+=(under[skin]*32-socks[skin]*15)[:,None]
b[skin]*=[1.17,1.13,1.11]
b[skin]+=np.array([6,3,1])+(under[skin]*26-socks[skin]*11)[:,None]
out=base+(b-base)*weight[:,None]
out[mat==13]*=[.95,.94,.87]
_,labels=cv.distanceTransformWithLabels((~valid).astype('uint8'),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
c=np.uint8(np.clip(np.rint(out[labels-1]),0,255))
protected=np.isin(mat,[2,3,4,5,6,7,8,9,15,16,17,18,19])|(part==7)
assert np.array_equal(c[valid][protected],a[protected])
assert cv.imwrite(str(dest/'albedo.png'),c[:,:,::-1],[cv.IMWRITE_PNG_COMPRESSION,5])
for k in ['normal.png','orm.png']:shutil.copyfile(source/k,dest/k)
print('GameAsset tiles inside UV',round(alignment,6),'protected texels',int(protected.sum()))
