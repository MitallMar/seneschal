"""Check the deliverable GLB in a fresh Blender, not in the original scenes."""

import bpy
import sys
import json
from pathlib import Path
import numpy as np
from hashlib import sha256

root = Path(sys.argv[-1])
path = root / "Capture/Hound/Hound.glb"
meta = json.loads((root / "Capture/takes.json").read_text())
assert sha256(path.read_bytes()).hexdigest() == meta["glb"]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 60
sc.render.fps_base = 1.0
bpy.ops.import_scene.gltf(filepath=str(path), import_pack_images=True)
(arm,) = [o for o in sc.objects if o.type == "ARMATURE"]
print(
    "MESHES",
    [(o.name, len(o.data.vertices), o.find_armature() is not None) for o in sc.objects if o.type == "MESH"],
)
(mesh,) = [o for o in sc.objects if o.type == "MESH" and o.find_armature() == arm]
print(
    "IMPORTED",
    arm.name,
    mesh.name,
    len(mesh.data.vertices),
    len(arm.data.bones),
    list(bpy.data.actions.keys()),
)
assert mesh.find_armature() == arm and len(arm.data.bones) == 32 and len(bpy.data.actions) == 6
assert all(im.packed_file for im in bpy.data.images if im.source == "FILE")
trials = {}
for a in bpy.data.actions:
    matches = [name for name in meta["takes"] if a.name.startswith(name)]
    assert len(matches) == 1
    key = matches[0]
    arm.animation_data.action = a
    for track in arm.animation_data.nla_tracks:
        track.mute = True
    count = meta["takes"][key]["keys"]
    assert np.allclose(a.frame_range, [0, count - 1], atol=0.0001)
    wrist = []
    for i in range(count):
        sc.frame_set(i)
        e, w, b = [arm.pose.bones[name].head.copy() for name in ("RadiusR", "CarpusR", "PawFR")]
        wrist.append(float(np.degrees((w - e).angle(b - w))))
    assert np.isfinite(wrist).all()
    trials[key] = wrist
assert set(trials) == set(meta["takes"])
(root / "trials/blender.json").write_text(json.dumps(trials))
print("BLENDER_TRANSFER_OK", sum(map(len, trials.values())))
