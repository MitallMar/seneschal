"""Reopen the public files in Blender, check all 28 fittings from raw triangles."""
import bpy,sys,hashlib,json
import numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector,Matrix
from collections import Counter
def world(o,t=None):
    if t is None:t=Matrix.Identity(4)
    m=o.data;m.calc_loop_triangles()
    tf=t@o.matrix_world
    xyz=np.array([(tf@v.co)[:] for v in m.vertices])
    faces=np.array([tri.vertices[:] for tri in m.loop_triangles])
    return xyz,faces
def load(file):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(file))
    bpy.context.view_layer.update()
    return [o for o in bpy.context.scene.objects if o.type=='MESH']
def body(root,far):
    objs=load(root/'figure'/('far.glb' if far else 'near.glb'))
    socket=bpy.data.objects['SOCKET'].matrix_world.copy()
    assert (socket.translation-Vector((-.368,-.306,1.072))).length<.000001
    assert {o.name for o in objs}=={'Base','E11','E21','EQ34','Harness','E37'}
    trees={}
    for o in objs:
        p,f=world(o)
        trees[o.name]=BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True)
    return socket,trees
def vertices(objects):
    return np.concatenate([p[f] for p,f in (world(o) for o in objects)])
def key(tris):
    # Compare unordered triangles by vertex positions, independent of order and UV seams.
    return Counter(tuple(sorted(tuple(x) for x in tri)) for tri in np.rint(tris*1e5).astype(int))
def check_model(raw,p,body_parts):
    socket,trees=body_parts
    obs=load(p)
    assert len(obs)==1
    o=obs[0];g=o.data
    assert len(g.materials)==1 and len(g.uv_layers)>0
    tri=vertices(obs)
    assert tri.shape==raw.shape
    x,f=world(o,socket)
    tree=BVHTree.FromPolygons(x.tolist(),f.tolist(),all_triangles=True)
    grip=[]
    for k,target in trees.items():
        pairs=tree.overlap(target)
        if k=='Base':
            grip=[i for i,j in pairs]
            assert grip,p
        elif pairs:raise ValueError((p,k,len(pairs)))
    # On a static hand the expected contact is with leather near the grip axis.
    inhand=tri[list(set(grip))]
    if abs(inhand[:,:,2]).max()>.115:raise ValueError(('hand extent',p))
    mismatch=sum((key(raw)-key(tri)).values())
    # Nearest surface distance for sub-micrometre discrepancies at rounding boundaries.
    b=BVHTree.FromPolygons(raw.reshape((-1,3)).tolist(),np.arange(raw.size//3).reshape((-1,3)).tolist(),all_triangles=True)
    d=max(b.find_nearest(t)[-1] for t in tri.reshape((-1,3)))
    assert d<.000002 and mismatch<len(raw)*.10,(p,mismatch,d)
    return dict(triangles=len(f),contact=len(grip),max_nearest_um=round(d*1e6,3),rounded_boundary_misses=mismatch),tri
def clear_window(form,tri):
    point=form['anchors_mm'].get('opening')
    if not point:return None
    t=BVHTree.FromPolygons(tri.reshape((-1,3)).tolist(),np.arange(tri.size//3).reshape((-1,3)).tolist(),all_triangles=True)
    cx,_,cz=[v/1000 for v in point];dx=.013 if form['shape']=='fork' else .023
    for x in [cx-dx,cx,cx+dx]:
        for z in [cz-.008,cz,cz+.008]:
            assert t.ray_cast((x,-.15,z),(0,1,0),.3)[0] is None
    # Positive control at head stock in the same orientation.
    assert t.ray_cast((0,-.15,form['reach']/1000),(0,1,0),.3)[0] is not None
    return 9
def run(root,output,keys):
    results={}
    refs=[body(root,False),body(root,True)]
    for k in keys:
        d=root/'items'/k;r=json.loads((d/'recipe.json').read_text(encoding='utf-8'))
        bpy.ops.wm.open_mainfile(filepath=str(d/'edit.blend'),load_ui=False,use_scripts=False)
        assert not [i for i in bpy.data.images if i.filepath and not i.packed_file]
        assert len([i for i in bpy.data.images if i.packed_file])==12
        for lod,suf in enumerate(['','_lod']):
            raw=vertices(load(d/('raw'+suf+'.glb')))
            saved=None
            for tone in ('steel','special'):
                name=tone+suf
                info,tri=check_model(raw,d/(name+'.glb'),refs[lod])
                info['opening']=clear_window(r,tri)
                if saved is not None:assert np.array_equal(tri,saved)
                saved=tri
                results[k+'/'+name]=info
        print('CHECKED',k,flush=True)
    print('ASSEMBLY_OK',len(results))
    output.write_text(json.dumps(results,indent=2),encoding='utf-8')
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    run(Path(args[0]),Path(args[1]),args[2:])
