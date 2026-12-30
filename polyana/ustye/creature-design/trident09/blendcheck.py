"""On the saved NLA scenes, independently compare the body, armature and untargeted keys."""
from pathlib import Path
import bpy
import sys,hashlib
import numpy as np

def inspect(file):
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    rig,=[ob for ob in s.objects if ob.type=='ARMATURE']
    assert len(rig.data.bones)==130 and s.render.fps==60
    assert not bpy.utils.blend_paths(absolute=True,packed=False)
    result={}
    result['joints']=[(b.name,b.parent.name if b.parent else '',tuple(b.head_local),tuple(b.tail_local),
         tuple(tuple(row) for row in b.matrix_local)) for b in rig.data.bones]
    result['tracks']=[(t.name,t.mute,[(v.action.name,v.frame_start,v.frame_end) for v in t.strips]) for t in rig.animation_data.nla_tracks]
    result['images']=sorted(hashlib.sha256(i.packed_file.data).hexdigest() for i in bpy.data.images if i.packed_file)
    assert len(result['images'])==4
    for o in s.objects:
        if o.type!='MESH':continue
        m=o.data
        x=np.empty(len(m.vertices)*3,np.float32)
        m.vertices.foreach_get('co',x)
        result['position '+o.name]=hashlib.sha256(x.tobytes()).hexdigest()
        idx=np.empty(len(m.loops),np.int32)
        m.loops.foreach_get('vertex_index',idx)
        result['topology '+o.name]=hashlib.sha256(idx.tobytes()).hexdigest()
        if m.uv_layers:
            xy=np.empty(len(m.loops)*2,np.float32)
            m.uv_layers.active.data.foreach_get('uv',xy)
            result['uv '+o.name]=hashlib.sha256(xy.tobytes()).hexdigest()
    for a in bpy.data.actions:
        for lay in a.layers:
            for strip in lay.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        t=np.empty(len(curve.keyframe_points)*2,np.float32)
                        curve.keyframe_points.foreach_get('co',t)
                        key=(a.name,curve.data_path,curve.array_index)
                        assert key not in result
                        result[key]=hashlib.sha256(t.tobytes()).hexdigest()
    return result

old,new,pose=map(Path,sys.argv[sys.argv.index('--')+1:])
a=inspect(old);b=inspect(new);hand=inspect(pose)
assert a.keys()==b.keys()==hand.keys()
changed={k for k in a if a[k]!=b[k]}
diff={k for k in changed if isinstance(k,str)}
assert diff=={'position Membrane.L','position Membrane.R'},diff
target={f'pose.bones["Pleat{ray}.0{index}.{side}"].rotation_quaternion' for ray in 'AB' for index in [4,5] for side in 'LR'}
curves=changed-diff
assert {k[1] for k in curves}==target
assert {k[0] for k in curves}=={'Guard','Unfurl','Left','Right'}
assert [k for k in b if b[k]!=hand[k]]==['tracks']
assert not b['tracks'][0][1] and hand['tracks'][0][1] and b['tracks'][0][2]==hand['tracks'][0][2]
print('SCENES_OK',sorted(diff),'curves',len(curves),'of',sum(isinstance(k,tuple) for k in a),'bones',len(b['joints']),'strips',len(b['tracks'][0][2]))
