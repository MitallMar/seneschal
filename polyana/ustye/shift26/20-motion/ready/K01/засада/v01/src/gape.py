"""F01 wearing edge vs movable jaw. Find close angle at first tooth contact."""
from pathlib import Path
import bpy,sys,json
from mathutils import Matrix as M,Vector as V,Quaternion as Q
from mathutils.bvhtree import BVHTree as BVH
sys.path.insert(0,str(Path(__file__).parent))
from crab import *
animal=Crab('F01')
me=next(o.data for o in bpy.context.scene.objects if o.type=='MESH')
src=Path(bpy.data.filepath)
patches=json.loads((src.parent/'atlas.json').read_text())
pts=[v.co.copy() for v in me.vertices]
fs=[p.vertices[:] for p in me.polygons]
def tree(label,m):
    r=next(p for p in patches if p['label']==label)
    return BVH.FromPolygons([m@p for p in pts[r['point']:r['point_end']]],[[k-r['point'] for k in f] for f in fs[r['face']:r['face_end']]])
a,b,c,d,e,f=animal.arms['R']
axis=(f-e).cross(V((0,0,-1))).normalized()
teeth=[tree('tooth.'+str(i),M.Identity(4)) for i in range(6)]
print('axis',axis)
for i in range(0,27):
    m=around(e,Q(axis,i*.01))
    finger=tree('finger.R',m)
    dist=tuple(round((q.find_nearest(m@f)[3])*1000,2) for q in teeth)
    intersects=[index for index,q in enumerate(teeth) if q.overlap(finger)]
    print(i*.01,'tip',dist[-1],'hits',intersects,'height',(m@f).z)
