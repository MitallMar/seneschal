from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from vole import *
v=Vole('F02')
for k,leg in v.limbs.items():
    print(k,[tuple(round(x,4) for x in pt) for pt in leg[:4]])
    for clip in v.clips:
        ar=[v.pose(clip,i/96)[0]['upper.'+k]@leg[1] for i in range(97)]
        print(clip,'range',[tuple(round(q(x),4) for q in (min,max)) for x in zip(*ar)],'jump',round(max((x-y).length for x,y in zip(ar,ar[1:])),4))
