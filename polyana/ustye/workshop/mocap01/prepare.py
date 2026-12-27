"""Blender background, DI-0001@v10. Extract truth separately, export a neutral technical rig."""

import bpy
import hashlib
import json
import numpy as np
from pathlib import Path
import runpy
import sys
from mathutils import Matrix

scene = bpy.context.scene
arm = bpy.data.objects["Skeleton"]
source = Path(bpy.data.filepath)
base = source.parents[1]
assert (
    hashlib.sha256(source.read_bytes()).hexdigest()
    == "5f276dbfad4cfcc27c36607f52e2de79a8f4d9fe07155d5d988d57996795fdb1"
)
assert source.parent.name == "original" and scene.render.fps / scene.render.fps_base == 60
assert not arm.animation_data.nla_tracks and not any(b.constraints for b in arm.pose.bones)
assert np.allclose(arm.matrix_world, np.eye(4))
order = list(arm.data.bones.keys())
assert len(order) == 32 and order[:2] == ["Root", "Pelvis"]
# The profile uses only .L and .R as side markers. The live skeleton is never renamed.
aliases = {n: (n[:-1] + "." + n[-1] if n.endswith(("L", "R")) else n) for n in order}
assert len(set(aliases.values())) == 32
truth = base / "truth"
truth.mkdir(exist_ok=True)
clips = json.loads((base / "original/motion.json").read_text(encoding="utf-8"))["clips"]
assert set(bpy.data.actions.keys()) == set(clips) and len(clips) == 33
total = 0
for clip, meta in clips.items():
    action = bpy.data.actions[clip]
    arm.animation_data.action = action
    mats = []
    assert list(action.frame_range) == [0, len(meta["root"]) - 1]
    for i in range(len(meta["root"])):
        scene.frame_set(i)
        mats.append([np.array(arm.pose.bones[b].matrix) for b in order])
    mats = np.asarray(mats)
    assert np.isfinite(mats).all()
    np.savez_compressed(truth / (clip + ".npz"), names=order, G=mats[:, :, :3, :3], P=mats[:, :, :3, 3])
    total += len(mats)
assert total == 1706
arm.animation_data_clear()
for bone in arm.pose.bones:
    bone.matrix_basis = Matrix.Identity(4)
for name, alias in aliases.items():
    if name != alias:
        arm.data.bones[name].name = alias
bpy.context.view_layer.update()
for bone in arm.pose.bones:
    assert np.allclose(bone.matrix, bone.bone.matrix_local, atol=2e-6)
fixture = base / "fixture"
fixture.mkdir(exist_ok=True)
cfg = dict(
    name="Hound10",
    facing="+Y",
    root_bone="Pelvis",
    floor=0,
    hinges={"Radius.L": "front", "Radius.R": "front", "Shin.L": "back", "Shin.R": "back"},
)
(fixture / "creature.json").write_text(json.dumps(cfg, indent=2))
(fixture / "aliases.json").write_text(json.dumps(aliases, indent=2))
export = base / "vendor/video2rig/blender/export_rig.py"
sys.argv = [str(export), "--", "--out", str(fixture / "rig"), "--armature", "Skeleton"]
runpy.run_path(str(export), run_name="__main__")
rig = json.loads((fixture / "rig/rig.json").read_text())
assert len(rig["bones"]) == 32 and set(aliases.values()) == {b["name"] for b in rig["bones"]}
assert all(np.allclose(m, np.eye(4), atol=1e-6) for m in rig["start_pose"].values())
print("MOCAP_PREPARED", total, len(rig["bones"]), len(clips))
