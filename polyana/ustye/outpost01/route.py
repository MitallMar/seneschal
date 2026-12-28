"""Shared approach cameras and measured walks in metres. Not game saves."""
import json,sys,math
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from look import *
R,W=map(Path,sys.argv[1:3])
dest=R/'Models';dest.mkdir(exist_ok=True)
paths=json.loads((W/'qa'/'paths.json').read_text())
nav=np.load(W/'qa'/'nav.npz')
planes=[]
for h,ok in [('upper','ok'),('lower','ok2'),('high','ok3')]:
    planes.append(np.where(nav[ok],np.round(nav[h]*1000),-32768).astype('<i2'))
grid=np.array(planes)
(dest/'support.bin').write_bytes(grid.tobytes())
def point(p):return [round(float(p[0]),4),round(float(p[2]),4),round(-float(p[1]),4)]
def route(keys):
    pts=[];dz=0
    for key in keys:
        for q in paths[key]:
            if pts and np.linalg.norm(np.array(q)-pts[-1])<.01:continue
            if pts:
                assert np.linalg.norm(np.array(q)-pts[-1])<.35
                dz=max(dz,abs(pts[-1][2]-q[2]))
            pts.append(q)
    if keys==['entry','court']:
        pts=[v for v in pts if v[1]<=27.7]
    p=np.asarray(pts)
    # Continuous eye interpolation softens the stair rise retaining the contact route.
    pos=gaussian_filter1d(p,1.34,axis=0,mode='nearest')
    pos[:,2]+=1.61
    distance=np.cumsum([0]+list(np.linalg.norm(np.diff(pos,axis=0),axis=1)))
    out=[]
    for i,here in enumerate(pos):
        a,b=max(0,i-5),min(len(pos)-1,i+12)
        d=pos[b]-pos[a];d[2]*=.74
        if np.linalg.norm(d)<.025:d=[0,1,0]
        aim=here+d/np.linalg.norm(d)*3.1
        aim[2]-=.26
        out.append([round(float(distance[i]),4),*point(here),*point(aim)])
    return out
stories={'gate':['entry','court'],'below':['entry','stairs','gallery'],'wall':['entry','foot','landing'],'keep':['entry','watch'],'guard':['entry','tower']}
for key,pts in paths.items():
    i=1 if key=='gallery' else 2 if key=='landing' else 0
    for x,y,z in pts:
        ix=round((x+15)*8);iy=round(y*8)
        assert abs(float(grid[i,iy,ix])*.001-z)<.001
out={'shots':{k:[point(loc),point(at),degrees(2*atan(18/f)),a] for k,(loc,at,f,a) in shots.items()},
     'roads':{k:route(legs) for k,legs in stories.items()},
     'pitch':[point(tip(*p)) for p in party]}
# At each stop look back into the landmark instead of at a nearby jamb.
targets={'gate':(1.02,5.75,-32.62),'below':(-3.77,-1.03,-22.04),'wall':(-4.83,2.77,-18.54),
         'keep':(-10.35,5.63,-23.86),'guard':(8.06,4.24,-25.13)}
for key,route0 in out['roads'].items():
    end=route0[-1][0]
    for entry in route0:
        t=max(0,1-(end-entry[0])/3.37)
        if t==0:continue
        pos=np.asarray(entry[1:4]);delta=targets[key]-pos
        dest3=pos+delta/np.linalg.norm(delta)*3.1
        entry[4:]=(np.asarray(entry[4:])*(1-t*t*(3-2*t))+dest3*t*t*(3-2*t)).round(4).tolist()
(dest/'site.json').write_text(json.dumps(out,separators=(',',':')),'utf8')
print([(k,p[-1][0]) for k,p in out['roads'].items()])
