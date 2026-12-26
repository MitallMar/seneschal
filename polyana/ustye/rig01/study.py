"""Extract unposed Tripo03 P2 meshes from the common master. Blender metres -> mm."""
import sys,json,hashlib
from pathlib import Path
import bpy, bmesh, numpy as np
from mathutils import Matrix as M
ORDER='human_m human_f saive_m saive_f orc_m orc_f tull_m tull_f'.split()
ACTIVE=ORDER[:6]
DIGEST='1922f85db3abc33b4a79d944adcfcef99b4f21e5a3c7b721d7a5a97624541194'
def open_source(path):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=DIGEST:raise RuntimeError('P2 master mismatch')
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    assert not bpy.data.armatures and not bpy.data.shape_keys
    assert {o.name for o in bpy.context.scene.objects if o.type=='MESH'}==set(ORDER)
def centre(o):
    h=o['study_height_m']
    T=M.Translation(((3.5-ORDER.index(o.name))*1.48,0,0))@o.matrix_world
    o.data.transform(T)
    o.matrix_world=M.Identity(4)
    o.data.update()
    z=[v.co.z for v in o.data.vertices]
    assert abs(max(z)-min(z)-h)<1e-5,(o.name,min(z),max(z),h)
    return h*1000
def read(o):
    me=o.data;me.calc_loop_triangles()
    v=np.array([v.co[:] for v in me.vertices])*1000
    f=np.array([t.vertices[:] for t in me.loop_triangles])
    return v,f
if __name__=='__main__':
    w=Path(sys.argv[-1])
    open_source(w/'selected/base/Tripo03/Bodies_P2.blend')
    d=w/'study';d.mkdir(exist_ok=True)
    for name in ACTIVE:
        o=bpy.data.objects[name]
        h=centre(o)
        p,f=read(o)
        bm=bmesh.new();bm.from_mesh(o.data);bm.verts.index_update()
        bad=np.asarray([[a.index,b.index,len(e.link_faces)] for e in bm.edges if not e.is_manifold for a,b in [e.verts]])
        bm.free()
        np.savez(d/(name+'.npz'),p=p,f=f,bad=bad,height=h)
        print("BR_SNAPSHOT",name,h,len(p),len(f),len(bad))
