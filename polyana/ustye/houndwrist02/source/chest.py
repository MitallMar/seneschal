"""Compare actual pose triangles in Blender BVH. Boundaries are fixed in the rest mesh."""
from pathlib import Path
import sys,json
import numpy as np
from mathutils.bvhtree import BVHTree

home=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(sys.argv[sys.argv.index('--')+1]).resolve()))
from ground import read_skin
extra='--clear' in sys.argv
prefix='clear_' if extra else ''
folder='clear' if extra else 'pair'
name='Clear' if extra else 'Hound'
groups=json.loads((home/'review'/(prefix+'regions.json')).read_text())
def create(part,x):
    return BVHTree.FromPolygons(x,groups[part],all_triangles=True,epsilon=0.)
result={}
for tag in ['Original',name]:
    _,mat,_,_,weights=read_skin(home/'50-trials'/folder/tag)
    dst=result[tag]={part:[] for part in groups if part!='body'}
    for k in range(181):
        p=weights@mat[k]
        v=p.tolist()
        body=create('body',v)
        for part,rows in dst.items():
            shape=create(part,v)
            overlaps=body.overlap(shape)
            rows.append(len(overlaps))
for p in result['Original']:
    a,b=[np.array(result[key][p]) for key in result]
    print(p,'touch samples',np.sum(a>0),np.sum(b>0),'new',np.sum((b>0)&(a==0)),'peak frame',a.argmax()/4,b.argmax()/4,'max pairs',a.max(),b.max(),'sample',a[89],b[89])
(home/'review'/(prefix+'chest.json')).write_text(json.dumps(result))
print('PASS BVH',len(mat))
