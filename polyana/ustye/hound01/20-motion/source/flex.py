"""Flag elbow inversion and excessive compression in the sagittal plane."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from clips import *
import numpy as np
for clip,(n,fn,_,_) in library(True,False).items():
    poses=[fn(i) for i in range(n+1)]
    tables=[p.pose() for p in poses]
    def heights(s):
        for limb in [('Arm','Radius','Carpus'),('Thigh','Shin','Tarsus')]:
            key=limb[0]+s
            h=[]
            for i,t in enumerate(tables):
                a,b,c=(t[k+s][0] for k in limb)
                h.append((round((b.z-a.z)*1000),round(degrees((a-b).angle(c-b))),i))
            print(clip,key,'peak',max(h),'fold',min(h,key=lambda k:k[1]),'at',[k[2] for k in h if k[0]>-90 or k[1]<40])
    for s in 'LR':heights(s)
