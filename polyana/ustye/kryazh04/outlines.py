"""Check silhouettes of the rest mesh against the new construction drawings.
Normalize width and height independently. This tests outlines, not absolute scale.
"""
from pathlib import Path
import cv2
import numpy as np
import sys
from PIL import Image

def square(mask):
    y,x=np.where(mask)
    return cv2.resize(mask[y.min():1+y.max(),x.min():1+x.max()].astype('uint8'),(512,512),
                      interpolation=cv2.INTER_NEAREST)>0


def check(ref,p,f,axis):
    valid=(ref[:,:,0]<180)&(ref[:,:,1]<164)&(ref[:,:,2]<148)
    valid|=(ref[:,:,0].astype(float)-ref[:,:,2]>32)
    cnt=max(cv2.findContours(valid.astype("uint8"),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0],key=cv2.contourArea)
    goal=square(cv2.fillPoly(np.zeros(valid.shape,np.uint8),[cnt],1))
    v=p@np.array(axis).T
    v=np.int32(2.+(v-v.min(0))/np.ptp(v,axis=0)*1024.)
    mask=np.zeros((1030,1030),np.uint8)
    for tri in v[f]:
        cv2.fillConvexPoly(mask,tri,1)
    measured=square(mask)
    return round(float((measured&goal).sum()/(measured|goal).sum()),4)


def compare(drawings,data):
    r=np.asarray(Image.open(drawings/"views.png").convert("RGB"))
    side=np.asarray(Image.open(drawings/"profile.png").convert("RGB"))
    p=data["p"];f=data["f"]
    return dict(front=check(r[:445,820:],p,f,[[1,0,0],[0,0,-1]]),
                side=check(side,p,f,[[0,1,0],[0,0,-1]]),
                top=check(r[432:,:800],p,f,[[0,1,0],[1,0,0]]),
                back=check(r[443:,820:],p,f,[[-1,0,0],[0,0,-1]]))


if __name__=="__main__":
    print(compare(Path(sys.argv[1]),np.load(sys.argv[2])))
