import bpy,sys,math,hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

wd=Path.cwd()
base=wd/'base/Anna_F6_11_Fringe.blend'
sc=bpy.context.scene
hair=[o for o in sc.objects if o.type=='CURVES']
mesh=next(o for o in sc.objects if o.type=='MESH')
e=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
e.data.calc_loop_triangles()
V=np.array([e.matrix_world@v.co for v in e.data.vertices])*1000
T=np.array([i.vertices[:] for i in e.data.loop_triangles])
tree=BVHTree.FromPolygons(V.tolist(),T.tolist(),all_triangles=True)
def read(o):
    assert np.array_equal(np.array(o.matrix_world),np.eye(4)) and not o.modifiers
    a=np.empty((len(o.data.curves),38,3),'f')
    o.data.position_data.foreach_get('vector',a.ravel())
    r=np.empty(a.shape[:2],'f')
    o.data.attributes['radius'].data.foreach_get('value',r.ravel())
    return a,r

def scan():
    assert Path(bpy.data.filepath)==base
    print(sc.frame_current,sc.render.engine,sc.view_settings.view_transform,mesh.name,[(k.name,k.value) for k in mesh.data.shape_keys.key_blocks if k.value])
    print(V.min(0),V.max(0),len(V),len(T))
    data=dict(V=V,T=T)
    for o in hair:
        a,r=read(o)
        print(o.name,len(a),o.active_material.name,np.round(np.percentile(r[:,0]*2000,[0,50,100]),4),np.round(a.min((0,1))*1000),np.round(a.max((0,1))*1000))
        data[o.name]=a
        data[o.name+'_r']=r
    np.savez('check/ref.npz',**data)
    assert sum(len(read(o)[0]) for o in hair)==79132
    assert np.array_equal(np.concatenate([read(o)[0] for o in hair if o.name.endswith('Pearl')]),np.load('../11/new.npy'))
    print('11 verified')
if sys.argv[-1]=='scan':scan()
