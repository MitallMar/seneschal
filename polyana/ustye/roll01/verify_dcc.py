"""Blender 5.2, factory startup, one independent GLB import, evaluated geometry."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
folder, kind, target, *clips = sys.argv[sys.argv.index("--") + 1 :]
folder = Path(folder)
report = Path(target)
book = json.loads((folder / "motion.json").read_text("utf8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 60
sc.render.fps_base = 1.0
assert bpy.ops.import_scene.gltf(filepath=str(folder / (kind + ".glb")), bone_heuristic="BLENDER") == {
    "FINISHED"
}
(arm,) = [o for o in sc.objects if o.type == "ARMATURE"]
(mesh,) = [o for o in sc.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
assert len(arm.pose.bones) == 32 and set(book["clips"]) == set(bpy.data.actions.keys())
maps = {
    n.image.name: n.image
    for m in mesh.data.materials
    for n in m.node_tree.nodes
    if n.type == "TEX_IMAGE" and n.image
}
assert len(maps) >= 3, list(maps)
for name, image in maps.items():
    assert min(image.size) > 0 and np.isfinite(image.pixels[0]) and image.has_data, name
arm.animation_data.use_nla = False
result = {"version": bpy.app.version_string, "actions": len(bpy.data.actions), "clips": {}}
N = len(mesh.data.vertices)
raw = np.empty(N * 3, dtype=np.float32)
for name in clips:
    meta = book["clips"][name]
    action = bpy.data.actions[name]
    arm.animation_data.action = action
    arm.animation_data.action_slot = action.slots[0]
    start, end = action.frame_range
    n = len(meta["root"]) - 1
    assert abs(end - start - n) < 0.002
    poses = []
    low = []
    for tick in range(n * 4 + 1):
        sc.frame_set(round(start) + tick // 4, subframe=(tick % 4) * 0.25)
        deps = bpy.context.evaluated_depsgraph_get()
        visible = mesh.evaluated_get(deps)
        visible.data.vertices.foreach_get("co", raw)
        low.append(float(raw[2::3].min()) * 1000)
        if tick % 4 == 0:
            pose = [np.array(p.matrix @ p.bone.matrix_local.inverted()) for p in arm.pose.bones]
            poses.append(pose)
    np.savez(
        report / (name + ".npz"), world=np.stack(poses), low=low, names=[p.name for p in arm.pose.bones]
    )
    result["clips"][name] = {"ticks": len(low), "vertices": N, "minimum": min(low), "maximum": max(low)}
(report / "reopen.json").write_text(json.dumps(result, indent=2), "utf8")
print("ROLL_BLENDER_OK")
