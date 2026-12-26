"""Visual fitting support. Contacts are not defects in themselves."""
import bpy,sys,itertools,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from collections import Counter
import numpy as np
obs={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
def v(o):return [o.matrix_world@x.co for x in o.data.vertices]
trees={k:BVHTree.FromPolygons(v(o),[p.vertices[:] for p in o.data.polygons]) for k,o in obs.items()}
def stats(a,b):
    s=trees[a];t=trees[b]
    h=s.overlap(t)
    gap=None
    if not h:
        gap=round(min(t.find_nearest(p)[-1] for p in v(obs[a]))*1000,3)
    groups=Counter()
    for i,j in h:
        def mat(key,face):
            o=obs[key];return o.data.materials[o.data.polygons[face].material_index].name
        groups[mat(a,i)+' : '+mat(b,j)]+=1
    print(a,b,len(h),"min",gap if not h else groups.most_common(5))
    return dict(pairs=len(h),nearest_mm=gap,materials=dict(groups))
result={'pairs':{},'models':{}}
for k,o in obs.items():
    geom=o.data;geom.calc_loop_triangles()
    vs=np.array(v(o))
    result['models'][k]={'triangles':len(geom.loop_triangles),'surfaces':len(geom.materials),'min':vs.min(0).tolist(),'max':vs.max(0).tolist(),'degenerate':sum(f.area<1e-12 for f in geom.polygons)}
for a,b in itertools.combinations(sorted(obs),2):
    if a=='Base':a,b=b,a
    result['pairs'][a+'/'+b]=stats(a,b)
Path(sys.argv[-1]).write_text(json.dumps(result,indent=2),encoding='utf-8')
