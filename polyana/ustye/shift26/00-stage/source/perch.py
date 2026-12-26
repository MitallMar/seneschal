"""Vertical intersections in Blender coordinates around the proposed perch."""
import sys,json,pathlib,bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
col=bpy.data.collections['G04']
trees={obj.name:BVHTree.FromPolygons([v.co.copy() for v in obj.data.vertices],[tuple(p.vertices) for p in obj.data.polygons]) for obj in col.objects}
def rays(x,y):
    pt=Vector((x,y,1.51))
    return {name:[round(p.z,5) if p else None for p in (tree.ray_cast(pt,Vector((0,0,i)),3.)[0] for i in [-1,1])] for name,tree in trees.items()}
out=[]
for d in [1.46,1.56,1.61,1.66,1.69,1.72,1.76,1.8,1.86]:
    row=[rays(x,-d) for x in [-.15,-.075,0.,.075,.15]]
    top=[max((i[0] for i in v.values() if i[0]),default=0.) for v in row]
    roof=[min((i[1] for i in v.values() if i[1]),default=9.) for v in row]
    print(d,top,min(roof))
    out.append(dict(depth=d,points=row))
pathlib.Path(sys.argv[-1]).write_text(json.dumps(out,indent=2))
