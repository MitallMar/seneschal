"""Native rig check based on Borzye01. No saves in Blender."""
import bpy,numpy as np,sys,json,hashlib
from pathlib import Path
src,dest=map(Path,sys.argv[-2:])
def sha(b):return hashlib.sha256(b).hexdigest()
def attrs(seq,name,n,dtype='f'):
    a=np.empty(len(seq)*n,dtype=dtype)
    seq.foreach_get(name,a)
    return a.tobytes()
def fingerprint(names=None):
    mesh,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    rig,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    assert len(rig.data.bones)==32 and bpy.context.scene.render.fps==60
    m=mesh.data
    h=hashlib.sha256()
    for a in [attrs(m.vertices,'co',3),attrs(m.loops,'vertex_index',1,'i'),
              attrs(m.polygons,'loop_total',1,'i'),attrs(m.polygons,'material_index',1,'i'),
              *(attrs(uv.data,'uv',2) for uv in m.uv_layers)]:h.update(a)
    for v in m.vertices:h.update(repr((v.index,[(g.group,g.weight) for g in v.groups])).encode())
    for g in mesh.vertex_groups:h.update(g.name.encode())
    for b in rig.data.bones:
        h.update(repr((b.name,b.parent.name if b.parent else '',list(b.head_local),list(b.tail_local))).encode())
        h.update(np.asarray(b.matrix_local,dtype='f').tobytes())
    curves=hashlib.sha256();keys=0
    for act in sorted(bpy.data.actions,key=lambda a:a.name):
        if names is not None and act.name not in names:continue
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for f in bag.fcurves:
                        curves.update(repr((act.name,f.data_path,f.array_index)).encode())
                        pts=f.keyframe_points;keys+=len(pts)
                        for field in ('co','handle_left','handle_right'):curves.update(attrs(pts,field,2))
                        curves.update(attrs(pts,'interpolation',1,'i'))
    assert keys>100000
    return dict(mesh_rig=h.hexdigest(),actions=len(names) if names is not None else len(bpy.data.actions),key_count=keys,curves=curves.hexdigest(),
                extra={i.name:sha(i.packed_file.data) for i in bpy.data.images if i.packed_file and i.name=='FlankerTail'})

def examine(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder/'Hound.blend'),load_ui=False,use_scripts=False)
    actions=set(bpy.data.actions.keys())
    assert actions==set(json.loads((folder/'motion.json').read_text())['clips'])
    return actions
old=examine(src)
before=fingerprint()
fresh=examine(dest)
after=fingerprint(old)
assert before==after and len(old)==25 and fresh>old and len(fresh)==33
print('PASS native',before['actions'],'unchanged',before['key_count'],'scalar keys',fingerprint()['key_count'],'total')
(dest.parent/'review'/'native.json').write_text(json.dumps(dict(old=before,new=fingerprint()),indent=2))
