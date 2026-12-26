"""Blender 5.2 back end for the same section profiles as Hammer01. No Sculta calls."""
from math import radians
import bpy,bmesh
from mathutils import Matrix

class Part:
    def __init__(self,section):
        self.body=section
        self.matrix=Matrix.Identity(4)
        self.hole=None
    def __add__(self,step):
        if isinstance(step,Matrix):self.matrix=step@self.matrix
        elif isinstance(step,Part):self.hole=step
        elif step not in (')',' | flat()'):raise ValueError(step)
        return self
    def __radd__(self,s):
        assert s==' | cut('
        return self

def shift(x=0,y=0,z=0):return Matrix.Translation((x*.001,y*.001,z*.001))
def spin(x=0,y=0,z=0):
    return Matrix.Rotation(radians(z),4,'Z')@Matrix.Rotation(radians(y),4,'Y')@Matrix.Rotation(radians(x),4,'X')
def loft(rows):return Part(('rings',rows))
def box(d,p,b=0):return Part(('box',d,b))+shift(*p)
def make_geometry(name,part,collection):
    mesh=bpy.data.meshes.new(name)
    body=part.body
    if body[0]=='rings':
        sections=body[1]
        r=len(sections);n=len(sections[0][1])
        vs=[(x*.001,y*.001,z*.001) for z,row in sections for x,y in row]
        faces=[list(reversed(range(n))),list(range((r-1)*n,r*n))]
        for j in range(r-1):
            for i in range(n):
                a=j*n+i;b=j*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
        mesh.from_pydata(vs,[],faces)
    else:
        _,d,b=body
        bm=bmesh.new()
        bmesh.ops.create_cube(bm,size=1.,matrix=Matrix.Diagonal([x*.001 for x in d]+[1]))
        if b:bmesh.ops.bevel(bm,geom=bm.edges[:],offset=b*.001,segments=1,profile=.5,affect='EDGES')
        bm.to_mesh(mesh);bm.free()
    mesh.transform(part.matrix)
    ob=bpy.data.objects.new(name,mesh)
    collection.objects.link(ob)
    if part.hole:
        cutter=make_geometry('tool',part.hole,collection)
        md=ob.modifiers.new('eye','BOOLEAN')
        md.operation='DIFFERENCE';md.solver='EXACT';md.object=cutter
        deps=bpy.context.evaluated_depsgraph_get()
        result=bpy.data.meshes.new_from_object(ob.evaluated_get(deps),depsgraph=deps)
        ob.modifiers.clear()
        ob.data=result
        bpy.data.meshes.remove(mesh)
        cm=cutter.data
        bpy.data.objects.remove(cutter,do_unlink=True)
        bpy.data.meshes.remove(cm)
        result.name=name
    return ob

def mesh_finish(o):
    mesh=o.data
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bmesh.ops.triangulate(bm,faces=bm.faces[:],quad_method='FIXED',ngon_method='EAR_CLIP')
    if not all(e.is_manifold for e in bm.edges) or bm.calc_volume()<=0:
        raise ValueError('check manifold '+o.name)
    bm.to_mesh(mesh);bm.free();mesh.update()

def build(forge,r,low,group):
    impl=dict(shift=shift,spin=spin,loft=loft,box=box)
    saved={k:getattr(forge,k) for k in impl}
    try:
        for k,f in impl.items():setattr(forge,k,f)
        h=forge.Hammer(r,low);h.shaft();getattr(h,r['shape'])()
        items=[]
        for name,part in sorted(h.parts.items()):
            o=make_geometry(name,part,group);mesh_finish(o);items.append(o)
        bpy.context.view_layer.update()
        return items
    finally:
        for k,f in saved.items():setattr(forge,k,f)
