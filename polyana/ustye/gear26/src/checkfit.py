"""Independent check on the frozen Blender files. Indices in actual Mesh order."""
import bpy, json, sys, itertools
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from pathlib import Path
out=Path(sys.argv[-1])
def verts(o):
    return [o.matrix_world@v.co for v in o.data.vertices]
def bvh(o):
    return BVHTree.FromPolygons(verts(o),[p.vertices[:] for p in o.data.polygons])
def self_hits(o):
    b=bvh(o);res=[]
    for i,j in b.overlap(b):
        if i>=j or set(o.data.polygons[i].vertices[:])&set(o.data.polygons[j].vertices[:]):continue
        res.append((i,j))
    return res
def summary(a):
    if not a:return None
    d=list(zip(*a))
    return [[round(min(r)*1000,1),round(max(r)*1000,1)] for r in d]
def pos(o,i):
    return o.matrix_world@o.data.polygons[i].center
def hits(o,p):
    x=bvh(o).overlap(bvh(p))
    return {'pairs':len(x),'extent_mm':summary([pos(o,i) for i,j in x])}
def inspect(name):
    o=bpy.data.objects[name]
    x=self_hits(o)
    which=sorted(set(itertools.chain(*x)))
    n=next(i for i,f in enumerate(o.data.polygons) if i and 0 in f.vertices[:])+1
    v=verts(o);centres=[sum(v[i:i+n],Vector())/n for i in range(0,len(v),n)]
    inverted=[f.index for f in o.data.polygons if f.normal.dot(f.center-centres[f.index//n].lerp(centres[f.index//n+1],.5))<0]
    return dict(pairs=len(x),faces=which,extent_mm=summary([pos(o,i) for i in which]),inverted=inverted)
report={}
for arm in ['ShieldSleeve','SwordSleeve']:
    for pref in ['E37.','Under.']:
        name=pref+arm
        report[name]=inspect(name)
    for sleeve,coat in [('E37.'+arm,'Under.'+arm),('E37.'+arm,'Undertunic'),('Under.'+arm,'E37.Shell')]:
        report[sleeve+'/'+coat]=hits(bpy.data.objects[sleeve],bpy.data.objects[coat])
    # At identical x and y the actual top is sampled from above.
    side=1 if arm=='ShieldSleeve' else -1
    objs=[bpy.data.objects[n] for n in ('E37.'+arm,'E37.Shell','E37.'+arm+'.hem','Under.'+arm,'Undertunic') if n in bpy.data.objects]
    trees=[bvh(o) for o in objs]
    shots=[]
    for x in range(125,261,2):
        hit=[t.ray_cast(Vector((side*x/1000,.013,1.8)),Vector((0,0,-1))) for t in trees]
        pts=[(round(v[0].z*1000,2),o.name) for v,o in zip(hit,objs) if v[0] is not None]
        if pts:shots.append([x,*max(pts)])
    report[arm+'-section']=shots
    print('SECTION',arm,[q[:2] for q in shots[::4]])
print('RESULT',[(k,v.get('pairs'),len(v.get('inverted',[])),v.get('extent_mm')) for k,v in report.items() if isinstance(v,dict)])
out.write_text(json.dumps(report,indent=2),encoding='utf-8')
