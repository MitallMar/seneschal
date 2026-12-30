"""Independent measurements on the reopened file and exported MP4."""
import sys
import numpy as np
from pathlib import Path
import cv2 as cv
out=Path(sys.argv[-1])
p=np.load(out/'Readback.npz')
a,b=p['rig'],p['rat'];s=p['names'].tolist();r=p['limbs'].tolist()
assert len(a)==len(b)==330 and len(s)==136
for model in (a,b):
    lengths=np.linalg.norm(model[:,:,1]-model[:,:,0],axis=2)
    assert np.ptp(lengths,axis=0).max()<.0001
    assert np.max(np.linalg.norm(np.diff(model,axis=0),axis=-1))<1.1
assert np.ptp(a[:,s.index('Base')],axis=0).max()<1.e-5
chest=b[:,r.index('Thorax'),0]
print('Chest from/to in cm',chest[125].round(2),chest[237].round(2))
for n in ['A.R7.Edge','E.L7.Edge']:
    gap=np.linalg.norm(a[:,s.index(n),1]-chest,axis=1)-3.5
    print(n,'peak guide error in mm',np.abs(gap[125:238]).max()*10)
    assert np.abs(gap[125:238]).max()<.005
for n in ['ForeLPaw','ForeRPaw','HindLPaw','HindRPaw']:
    paw=b[:,r.index(n),1,:]
    point=(np.where(paw[90:,2]>.09)[0][0]+90)
    print(n,'release at',round(point/60,3))
    assert (125<=point<=131) if n.startswith('Fore') else (159<=point<=169)
    assert np.ptp(paw[90:126 if n.startswith('Fore') else 159,:],axis=0).max()<.0001
nose=b[:,r.index('Head'),1,:]
i=next(i for i in range(210,330) if nose[i,2]<a[i,s.index('A.Mouth'),1,2])
print('Nose at throat',i+1, nose[i].round(2))
assert np.linalg.norm(nose[i,:2])<2
v=cv.VideoCapture(str(out/'Clapper.mp4'))
assert (v.get(3),v.get(4),v.get(5),v.get(7))==(1920,1080,60,930)
print('1920 x 1080 / 60 / 930')
