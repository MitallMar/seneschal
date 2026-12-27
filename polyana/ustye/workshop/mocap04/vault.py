"""Blender process, separate from learning. Hold all actions including intermediate poses."""
import bpy
import sys
import hashlib
import json
from pathlib import Path
import numpy as np

root=Path(sys.argv[-2])
key=sys.argv[-1]
source=root/"source"/key
meta=json.loads((source/"selection.json").read_text(encoding="utf-8"))
spec=next(r for r in meta["files"] if r["slot"]=="master")
f=Path(bpy.data.filepath)
assert f.samefile(source/spec["path"]) and hashlib.sha256(f.read_bytes()).hexdigest()==spec["sha256"]
scene=bpy.context.scene
arm,=[o for o in scene.objects if o.type=="ARMATURE"]
objects=[o for o in scene.objects if o.type=="MESH" and o.find_armature()==arm]
neutral=np.load(root/"neutral"/f"{key}.npz")
names=list(arm.data.bones.keys())
assert names==neutral["names"].tolist() and not arm.animation_data.nla_tracks
assert scene.render.fps/scene.render.fps_base==30
folder=root/"vault"/key
folder.mkdir(parents=True,exist_ok=True)
assert len(bpy.data.actions)==(4 if key=="K01" else 3)
for action in bpy.data.actions:
    arm.animation_data.action=action
    assert arm.animation_data.action_slot and action.frame_range[0]==1
    mats=[]
    geos=[]
    for i in range(round(4*(action.frame_range[1]-1))+1):
        scene.frame_set(1+i//4,subframe=(i%4)/4)
        deps=bpy.context.evaluated_depsgraph_get()
        skeleton=arm.evaluated_get(deps)
        assert np.allclose(skeleton.matrix_world,np.eye(4))
        mats.append([np.asarray(skeleton.pose.bones[n].matrix).copy() for n in names])
        if i%4==0:
            samples=[]
            for obj in objects:
                ev=obj.evaluated_get(deps)
                samples.extend([tuple(ev.matrix_world @ q.co) for q in ev.data.vertices])
            geos.append(samples)
    m=np.asarray(mats)
    assert m.shape[1:]==(34,4,4) and len(geos[0])==len(neutral["v"])
    np.savez_compressed(folder/(action.name+".npz"),G=m[:,:,:3,:3],P=m[:,:,:3,3],vertices=np.float32(geos))
    print("SEALED",key,action.name,len(mats))
