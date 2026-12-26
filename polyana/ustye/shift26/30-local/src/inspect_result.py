from pathlib import Path
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).parent))
from clay import GLB,supports,load
d=Path(sys.argv[1])
p=d/load(d/'result.json')['files']['372']['file']
g=GLB(p)
print('Dimension raw gltf',np.ptp(g.v,axis=0))
v=g.v-g.v.min(0)
v*=float(sys.argv[2])/np.ptp(g.v[:,int(sys.argv[3])])
print('Expected dimensions',np.ptp(v,axis=0))
for z in [0.01085,.023,.04,.055]:
    q=supports(v,g.f,z)
    print(z,len(q),[(x['x'],x['y'],x['min_z'],x['positions']) for x in q[:10]])
