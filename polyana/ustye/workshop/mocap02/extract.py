"""Run in Blender on either lab copy. Nothing under a library path is written."""

import bpy
import hashlib
import json
import numpy as np
from pathlib import Path
import runpy
import sys
from mathutils import Matrix

path = Path(bpy.data.filepath)
base = path.parents[1]
ver = path.parent.name
expected = {
    "v10": "5f276dbfad4cfcc27c36607f52e2de79a8f4d9fe07155d5d988d57996795fdb1",
    "v11": "debeabbc0625b5b54e456d0c3ef33f89a746cd93792ea2ad5031a59276d49bea",
}
assert hashlib.sha256(path.read_bytes()).hexdigest() == expected[ver]
assert (base / (ver + ".json")).is_file() and (base / "vendor/video2rig").is_dir()
scene = bpy.context.scene
arm = bpy.data.objects["Skeleton"]
assert scene.render.fps / scene.render.fps_base == 60 and np.allclose(arm.matrix_world, np.eye(4))
assert not arm.animation_data.nla_tracks and not any(b.constraints for b in arm.pose.bones)
order = list(arm.data.bones.keys())
assert len(order) == 32 and order[:2] == ["Root", "Pelvis"]
alias = {n: (n[:-1] + "." + n[-1] if n.endswith(("L", "R")) else n) for n in order}
assert len(set(alias.values())) == 32
clips = json.loads((path.parent / "motion.json").read_text(encoding="utf-8"))["clips"]
assert set(bpy.data.actions.keys()) == set(clips) and len(clips) == 33
out = base / "vault" / ver
out.mkdir(exist_ok=True, parents=True)
mesh = [o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == arm]
print("MESH", [(o.name, len(o.data.vertices), [m.type for m in o.modifiers]) for o in mesh])
total = 0
for name, meta in clips.items():
    action = bpy.data.actions[name]
    arm.animation_data.action = action
    mats = []
    assert list(action.frame_range) == [0, len(meta["root"]) - 1]
    for i in range(len(meta["root"])):
        scene.frame_set(i)
        mats.append([np.array(arm.pose.bones[b].matrix) for b in order])
        if i == len(meta["root"]) // 2 and name in ("run", "leapLeft360", "strike"):
            verts = []
            for obj in mesh:
                ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
                verts.extend([tuple(ev.matrix_world @ v.co) for v in ev.data.vertices])
            np.save(out / (name + ".npy"), np.array(verts))
    m = np.stack(mats)
    assert np.isfinite(m).all()
    np.savez_compressed(out / (name + ".npz"), names=order, G=m[:, :, :3, :3], P=m[:, :, :3, 3])
    total += len(mats)
assert total == 1706
arm.animation_data_clear()
for act in list(bpy.data.actions):
    bpy.data.actions.remove(act)
assert not bpy.data.actions and not arm.animation_data
for b in arm.pose.bones:
    b.matrix_basis = Matrix.Identity(4)
for n, lab in alias.items():
    if lab != n:
        arm.data.bones[n].name = lab
bpy.context.view_layer.update()
for b in arm.pose.bones:
    assert np.allclose(b.matrix, b.bone.matrix_local, atol=2e-6)
fixture = base / ("fixture" if ver == "v10" else "vault/neutral11")
fixture.mkdir(exist_ok=True)
cfg = dict(
    name="Hound",
    facing="+Y",
    root_bone="Pelvis",
    floor=0,
    hinges={"Radius.L": "front", "Radius.R": "front", "Shin.L": "back", "Shin.R": "back"},
)
(fixture / "creature.json").write_text(json.dumps(cfg, indent=2))
(fixture / "aliases.json").write_text(json.dumps(alias, indent=2))
export = base / "vendor/video2rig/blender/export_rig.py"
sys.argv = [str(export), "--", "--out", str(fixture / "rig"), "--armature", "Skeleton"]
runpy.run_path(str(export), run_name="__main__")
r = fixture / "rig/rig.json"
d = json.loads(r.read_text())
assert len(d["bones"]) == 32 and all(np.allclose(m, np.eye(4), atol=1e-6) for m in d["start_pose"].values())
d["source"] = "neutral"
r.write_text(json.dumps(d, indent=1))
print("NEUTRAL OK", ver, total, len(bpy.data.actions))
