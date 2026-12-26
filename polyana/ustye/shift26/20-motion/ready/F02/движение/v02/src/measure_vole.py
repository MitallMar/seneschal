from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from vole import *
v=Vole('F02')
for clip,n in v.clips.items():
    results=[]
    for j in range(2*n+1):
        p,stance=v.pose(clip,j/(2*n))
        results.append((j/2+1,(p['head']@V((0,-.309,.047))).z,
                        (p['head']@V((0,-.16,.291))).z,(p['hips']@V((0,.17,.052))).z,
                        min((p['tail'+str(i)]@v.tail[i+1]).z for i in range(len(v.tail)-1)),len(stance)))
    print(clip,'mins',[round(min(z),5) for z in zip(*results)])
    print('center',results[n])
    print('maxs',[round(max(z),5) for z in zip(*results)])
