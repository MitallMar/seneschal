"""Evaluate the delivered closed body in both directions. No rig or model changes."""
from pathlib import Path
import cv2
import igl
import json
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mesh import geometry,measure

dst,views,work=map(Path,sys.argv[1:])
src=dst/'Trident.glb'
p,t,attrs,inv,tf=geometry(src)
p=p.astype(float)
size=np.ptp(p,axis=0)
scale=550/size[2]
mirror=p*[-1.,1.,1.]
distance,_,nearest=igl.point_mesh_squared_distance(mirror,p,t)
delta=np.sqrt(distance)*scale
assert np.max(abs(np.linalg.norm(mirror-nearest,axis=1)*scale-delta))<1e-6
stats=measure(src)
stats['mm_per_unit']=scale
stats['symmetry']={}
for key,mask in {'all':np.ones(len(p),bool),'negativeX':p[:,0]<0,'positiveX':p[:,0]>0,
                 'upper':p[:,1]>.075,'lowerOuter':(p[:,1]<-.19)&(abs(p[:,0])>.1)}.items():
    values=delta[mask]
    i=np.where(mask)[0][values.argmax()]
    stats['symmetry'][key]=dict(count=len(values),mm=np.quantile(values,[.50,.95,.99,1.]).round(4).tolist(),
                                maxAt=p[i].round(5).tolist())
    print(key,stats['symmetry'][key]['mm'],p[i].round(3))
stats['viewIoU']=[]
art=[]
mesh=[]
def iou(a,b):return round(float((a&b).sum()/(a|b).sum()),5)
for i,f in enumerate(sorted((dst/'views').glob('*.png')),1):
    a=cv2.imread(str(f),cv2.IMREAD_COLOR).max(2)>30
    b=cv2.imread(str(views/(str(i)+'-color.png')),cv2.IMREAD_UNCHANGED)[:,:,3]>=128
    assert a.shape==b.shape==(1024,1024)
    art.append(a);mesh.append(b)
    stats['viewIoU'].append(iou(a,b))
for arr,tag in [(art,'art'),(mesh,'mesh')]:
    stats[tag+'Opposing']=[iou(arr[i],arr[i+2][:,::-1]) for i in [0,1]]
print(stats['viewIoU'],stats['meshOpposing'])
assert min(stats['meshOpposing'])>.996
assert all(s['feet']==6 for s in stats['sections'])
assert sorted(stats['components'])==[114977]
(work/'verified.json').write_text(json.dumps(stats,indent=2))
