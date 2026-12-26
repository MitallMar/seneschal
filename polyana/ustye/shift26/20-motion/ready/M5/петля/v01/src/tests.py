import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from coil import *
c=Coil('M5')
from math import degrees
for t in [0,.62,1.20,1.35,1.5,1.67,1.82,2.1,2.28,2.4,2.69,3.2]:
    wide,k,nod,gape=state('Loop',t/3.2)
    pts,angles,frames=path(wide,k,nod)
    head=headframe(pts[-1],angles[-1],wide,k)
    target=head@V((0,0,.764))
    gap,p,q=min(((a-b).length-radius(i/N)-radius(j/N),i,j) for i,a in enumerate(pts) for j,b in enumerate(pts) if i-j>8)
    print(round(t,3),round(degrees(angles[-1]),1),tuple(round(x,3) for x in pts[-1]),tuple(round(x,3) for x in target),round(gap,3),p,q)
