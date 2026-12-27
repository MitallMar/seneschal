"""Background Blender probe. Record reach before making the mesh."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion import *
import numpy as np
work=Path(sys.argv[-2])
key=sys.argv[-1]
r=animal(key,work)
print("SOURCE_MM",r.source_error)
for name,c in r.arms.items():
    print(name,np.round(np.array(c),3).tolist())
for label,n in r.clips.items():
    seq=[]
    flags=[]
    for j in range(n*4+1):
        try:
            poses,stance=r.pose(label,j/(n*4))
        except Exception:
            print("BAD",label,j/4)
            raise
        flags.append(len(stance))
        seq.append([np.array(poses[b]) for b in r.bones])
    m=np.array(seq)
    dt=m[1:,:,:3,:3]@m[:-1,:,:3,:3].transpose(0,1,3,2)
    ang=np.degrees(np.arccos(np.clip((np.trace(dt,axis1=-1,axis2=-2)-1)/2,-1,1)))
    i,k=np.unravel_index(ang.argmax(),ang.shape)
    print("MOTION",label,n,min(flags),"degrees/quarter",round(float(ang.max()),3),list(r.bones)[k],i/4)
