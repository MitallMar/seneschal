"""Read the actual F01 actions on an independent copy. No animation data is modified on disk."""
from pathlib import Path
import bpy,sys,json,hashlib
from mathutils import Vector

work=Path(sys.argv[-1])
folder=work/"source/F01"
sel=json.loads((folder/"selection.json").read_text(encoding="utf-8-sig"))
def verified(label):
    slot,=[r for r in sel["files"] if r["slot"]==label]
    f=folder/slot["path"]
    assert hashlib.sha256(f.read_bytes()).hexdigest()==slot["sha256"]
    return f

assert sel["ref"]=="DI-0028@F01_v02_ink" and verified("master").samefile(bpy.data.filepath)
verified("glb")
feet=json.loads(verified("feet").read_text(encoding="utf-8-sig"))
scene=bpy.context.scene
arm,=[ob for ob in scene.objects if ob.type=="ARMATURE"]
assert not arm.animation_data.nla_tracks and len(arm.data.bones)==34 and len(feet)==8
out={"ref":sel["ref"],"feet":feet,"actions":{},"hz":30}
assert scene.render.fps/scene.render.fps_base==30
for action,n in [("F01_Sidestep",30),("F01_Brake",12)]:
    arm.animation_data.action=bpy.data.actions[action]
    assert list(arm.animation_data.action.frame_range)==[1,n+1]
    result=[]
    for j in range(n+1):
        scene.frame_set(j+1)
        p=arm.pose.bones
        result.append({k:list(p[k].matrix@Vector(v["local"])-Vector(v["bind_blender"])) for k,v in feet.items()})
    out["actions"][action]=result
(work/"source/step.json").write_text(json.dumps(out,indent=2),encoding="utf-8")
print("DONOR_OK",sum(map(len,out["actions"].values()))*len(feet))
