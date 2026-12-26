import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from ram import *
creature=Ram('M3')
for k,(a,b,c,d,_,_,_) in creature.limbs.items():print(k,tuple(round(x,3) for x in b))
for clip,n in creature.clips.items():
    frames=[]
    for i in range(n*2+1):
        m,stance=creature.pose(clip,i/(n*2))
        points=[m['upper.'+k]@leg[1] for k,leg in creature.limbs.items()]
        frames.append((i/2,(m['wedge']@V((0,-1.82,.407))).z,
                min(v.z for v in points[:2]),min(v.z for v in points[2:]),min(abs(p.x) for p in (points[0],points[2])),
                len(stance),(m['jaw']@V((0,-1.51,.397))).z))
    print(clip,'mins',[round(min(z),5) for z in zip(*frames)],'max',[round(max(z),4) for z in zip(*frames)])
