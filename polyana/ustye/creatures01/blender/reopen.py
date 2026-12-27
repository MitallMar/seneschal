"""Fresh Blender reader. Compare the evaluated surface against the generated reference."""
from pathlib import Path
import bpy
import sys
import json
import numpy as np
from mathutils.kdtree import KDTree

src,blend,glb,out=map(Path,sys.argv[-4:])
plan=json.loads((src/"plan.json").read_text(encoding="utf-8"))
spec=plan["spec"]
mesh=dict(np.load(src/"mesh.npz"))
poses=dict(np.load(src/"poses.npz"))
rest=np.c_[mesh["vertices"],np.ones(len(mesh["vertices"]))]
w=mesh["weights"]


def evaluate(obj):
    obj=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    v=np.empty((len(obj.data.vertices),3),dtype=np.float32)
    obj.data.vertices.foreach_get("co",v.ravel())
    m=np.array(obj.matrix_world)
    return v@m[:3,:3].T+m[:3,3]


def diff(p,q):
    tree=KDTree(len(q))
    for j,x in enumerate(q):
        tree.insert(x,j)
    tree.balance()
    return max(tree.find(x)[2] for x in p)*1000


def check(file):
    native=file.suffix==".blend"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if native:
        bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    else:
        bpy.context.scene.render.fps=spec["rate"]["bake"]
        bpy.ops.import_scene.gltf(filepath=str(file),merge_vertices=True,bone_heuristic="BLENDER",guess_original_bind_pose=True)
    scene=bpy.context.scene
    rig,=[o for o in scene.objects if o.type=="ARMATURE"]
    obj,=[o for o in scene.objects if o.type=="MESH" and o.find_armature()==rig]
    assert set(rig.data.bones.keys())==set(plan["bones"])
    assert scene.render.fps/scene.render.fps_base==spec["rate"]["bake"]
    assert not bpy.data.libraries
    images=[i for i in bpy.data.images if i.type=="IMAGE" and i.source=="FILE"]
    assert len(images)==3 and all(i.packed_file and list(i.size)==[spec["look"]["side"]]*2 for i in images)
    assert len(bpy.data.actions)==len(plan["clips"])
    for track in rig.animation_data.nla_tracks:
        track.mute=True
    peaks={}
    for name,row in plan["clips"].items():
        action,=[c for c in bpy.data.actions if c.name==name or c.name.startswith((name+"_ ",name+"_",name+"."))]
        rig.animation_data.action=action
        lo,hi=action.frame_range
        assert abs(hi-lo-row["frames"])<.002,(name,lo,hi)
        samples={}
        for i in sorted({0,row["frames"]//2,row["frames"],*row["events"].values()}):
            scene.frame_set(round(lo)+i)
            shown=evaluate(obj)
            tr=poses[name][i,:,:3,:].reshape(len(w.T),12)
            ref=np.einsum("nij,nj->ni",(w@tr).reshape(-1,3,4),rest)
            delta=np.linalg.norm(shown-ref,axis=1).max()*1000 if native else max(diff(shown,ref),diff(ref,shown))
            assert delta<.08,(file.suffix,name,i,delta)
            samples[str(i)]=float(delta)
        peaks[name]=samples
    return {"packed":len(images),"tested":peaks,"max_mm":max(max(v.values()) for v in peaks.values())}


result={"blend":check(blend),"glb":check(glb)}
(out/"reopen.json").write_text(json.dumps(result,indent=2),encoding="utf8")
print("CREATURE_REOPEN_OK",*(r["max_mm"] for r in result.values()))
