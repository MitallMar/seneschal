"""Read back the saved tailor forms, cross-check triangles against the cloak, check pin size."""
import bpy
from mathutils.bvhtree import BVHTree
from math import isfinite
objects=list(bpy.context.scene.objects)
assert len(objects)==11 and not bpy.data.libraries
dims=[]
for o in objects:
    m=o.data
    assert m.color_attributes.get('Pigment') and all(isfinite(x) for v in m.vertices for x in v.co)
    if o.name in ['Guard','Scout','Mage']: continue
    cape,brooch=[o.vertex_groups[n].index for n in ('Cape','Brooch')]
    ids=[next((g.group for g in v.groups),-1) for v in m.vertices]
    co=[v.co.copy() for v in m.vertices]
    m.calc_loop_triangles()
    faces={cape:[],brooch:[],-1:[]}
    for t in m.loop_triangles:
        tri=tuple(t.vertices)
        assert len({ids[i] for i in tri})==1
        faces[ids[tri[0]]].append(tri)
    assert all(faces.values())
    def bvh(group):
        return BVHTree.FromPolygons(co,faces[group],all_triangles=True)
    intersections=bvh(cape).overlap(bvh(-1))
    pin=[co[i] for i,g in enumerate(ids) if g==brooch]
    dims.append([round(max(v[j] for v in pin)-min(v[j] for v in pin),5) for j in range(3)])
    print(o.name,len(faces[cape]),len(intersections),dims[-1])
    assert not intersections
assert len(dims)==8 and all(v==dims[0] for v in dims)
print('READBACK_OK')
