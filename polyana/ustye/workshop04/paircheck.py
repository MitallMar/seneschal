"""BVH pair checks for all connection interfaces offered by the browser."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from build import *
from mathutils.bvhtree import BVHTree
root=Path(sys.argv[-1])
cache={}
def surface(path):
    if path not in cache:
        ((slot,parts),)=reload(Glb(Path(path))).items()
        tri=np.concatenate([v[f] for v,n,f in parts.values()])
        cache[path]=(slot,BVHTree.FromPolygons(tri.reshape(-1,3).tolist(),
                     np.arange(len(tri)*3).reshape(-1,3).tolist(),all_triangles=True))
    return cache[path]
counts=[]
for a,b in read(root/'pairs.json'):
    x,t=surface(a);y,u=surface(b)
    hits=len(t.overlap(u))
    require(hits>0,f'gap {x} {y} {a} {b}')
    counts.append(hits)
# Negative control, completely separated from the first surface.
stray=BVHTree.FromPolygons([(5,5,5),(5,5,15),(15,5,5)],[(0,1,2)],all_triangles=True)
require(counts and all(not t.overlap(stray) for _,t in cache.values()),'false contact')
save(root/'proof.json',dict(pairs=len(counts),detached=len(cache),min_pairs=min(counts)))
print('PAIRS_OK')
