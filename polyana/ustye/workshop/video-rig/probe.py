"""Read-only Blender 5.2 probe for Hound v10. Run as documented in README.md."""
from pathlib import Path
import hashlib
import json
import math
import re
import struct

import bpy
import numpy as np

scene = bpy.context.scene
arm = bpy.data.objects["Skeleton"]
bones = arm.pose.bones
src = Path(bpy.data.filepath)
motion = src.with_name("motion.json")
clips = json.loads(motion.read_text(encoding="utf-8"))["clips"]
assert set(clips) == set(bpy.data.actions.keys()) and len(clips) == 33
assert len(bones) == 32 and not arm.animation_data.nla_tracks
assert not any(b.constraints for b in bones)
assert scene.render.fps / scene.render.fps_base == 60
mesh = src.with_suffix(".glb")
for path in [src, motion, mesh]:
    print(path.name, hashlib.sha256(path.read_bytes()).hexdigest())

paws = ["FL", "FR", "HL", "HR"]
names = list(bones.keys())
pi = [names.index("Paw" + p) for p in paws]
# Video2Rig 2b94937. Test the naming convention before extracting a copy.
sided = [n for n in names if n.endswith(("L", "R"))]
alias = {n: n[:-1]+"."+n[-1] if n in sided else n for n in names}
markers = (".L", ".R", "_L", "_R", ".l", ".r", "_l", "_r", "Left", "Right", "left", "right")
assert not any(any(token in n for token in markers) for n in names)
assert len(set(alias.values())) == 32
assert all(alias[n][:-1] + ("L" if n.endswith("R") else "R") in alias.values() for n in sided)
assert not any(re.search("foot|toe|hoof", n, re.I) for n in names)
assert (arm.matrix_world @ bones["Head"].bone.head_local).y > (arm.matrix_world @ bones["Pelvis"].bone.head_local).y
print("paired names after alias", len(sided))

# Independent check of one changing inter-joint distance in the exported GLB.
with mesh.open("rb") as f:
    magic, version, _, size, tag = struct.unpack("<4sIII4s", f.read(20))
    assert magic == b"glTF" and version == 2 and tag == b"JSON"
    gltf = json.loads(f.read(size))
    size, tag = struct.unpack("<I4s", f.read(8))
    assert tag == b"BIN\0"
    binary = f.read(size)
assert {a["name"] for a in gltf["animations"]} == set(clips)
anim = next(a for a in gltf["animations"] if a["name"] == "trotRun")
idx = next(i for i, n in enumerate(gltf["nodes"]) if n.get("name") == "ArmL")
assert idx in next(n["children"] for n in gltf["nodes"] if n.get("name") == "ScapL")
chan = next(c for c in anim["channels"] if c["target"] == {"node": idx, "path": "translation"})
access = gltf["accessors"][anim["samplers"][chan["sampler"]]["output"]]
view = gltf["bufferViews"][access["bufferView"]]
assert access["type"] == "VEC3" and access["componentType"] == 5126 and "sparse" not in access
offset = view.get("byteOffset", 0) + access.get("byteOffset", 0)
series = [math.hypot(*struct.unpack_from("<fff", binary, offset+i*view.get("byteStride", 12)))
          for i in range(access["count"])]
print("GLB trotRun ScapL-ArmL (m)", min(series), max(series), np.argmin(series), np.argmax(series))
parents = np.array([names.index(b.parent.name) if b.parent else 0 for b in bones])
animated = set()
# Additional probes clamp the named bone groups to rest offsets.
groups = {"trunk": {"Lumbar", "Ribs", "Chest"},
          "shoulders": {"ArmL", "ArmR"}, "hips": {"ThighL", "ThighR"}}
groups["all"] = set().union(*groups.values())
errors = {mode: [] for mode in ["first", *groups]}
lengths = []
check = []
frame_count = 0


def mm(v):
    return round(float(v) * 1000, 3)


def p95(v):
    return mm(np.percentile(v, 95))


def world(h, root):
    """Blender -> game axes, then add the path stored separately in motion.json."""
    _, x, z, angle = root
    c, s = math.cos(angle), math.sin(angle)
    return h @ np.array([[c, 0, -s], [-s, 0, -c], [0, 1, 0]]) + [x, 0, z]


def pair_error(x, lag):
    """Orthographic front and side. x[frame, paw] is in game coordinates."""
    f, s = x[:len(x)-lag], x[lag:]
    # Cameras share the vertical axis. Each sees just one horizontal axis.
    estimate = np.stack((f[..., 0], (f[..., 1]+s[..., 1])/2, s[..., 2]), axis=-1)
    return np.linalg.norm(estimate-f, axis=-1), np.abs(f[..., 1]-s[..., 1])


for name in sorted(clips):
    action = bpy.data.actions[name]
    arm.animation_data.action = action
    clip = clips[name]
    count = len(clip["root"])
    frame_count += count
    assert tuple(action.frame_range) == (0, count - 1)
    assert len(action.layers) == 1 and len(action.layers[0].strips) == 1
    curves = action.layers[0].strips[0].channelbags[0].fcurves
    fixed = [fc for fc in curves if fc.data_path.endswith(".location")
             and fc.data_path != 'pose.bones["Pelvis"].location']
    assert all(not fc.mute for fc in fixed)
    scene.frame_set(0)
    initial = [b.location.copy() for b in bones]
    original, pts = [], []
    for i, root in enumerate(clip["root"]):
        scene.frame_set(i)
        h = np.array([tuple(b.head) for b in bones])
        original.append(h)
        for b, loc in zip(bones, initial):
            if (b.location-loc).length > .0001:
                animated.add(b.name)
        # Compare with the gameplay track at the documented paw reference point.
        xyz = []
        for j in pi:
            b = bones[j]
            v = b.bone.head_local.copy()
            v.z = 0
            xyz.append(tuple(b.matrix @ b.bone.matrix_local.inverted() @ v))
        actual = world(np.array(xyz), root)
        pts.append(actual)
        expected = np.array([clip["paws"][p][i][1:] for p in paws])
        check.append(np.linalg.norm(expected-actual, axis=1))
    original = np.array(original)
    distance = np.linalg.norm(original-original[:, parents], axis=2)
    if name == "trotRun":
        assert np.max(np.abs(distance[:, names.index("ArmL")] - series)) < .00001
    span = np.ptp(distance, axis=0)
    span[:2] = 0  # exclude Root, Pelvis
    lengths.append((float(span.max()), name, names[span.argmax()]))
    # Keep the original rotation tracks. Freeze only selected translations.
    for mode in errors:
        frozen = set(names) - {"Pelvis"} if mode == "first" else groups[mode]
        selected = [fc for fc in fixed if fc.data_path.split('"')[1] in frozen]
        fore = []
        try:
            scene.frame_set(0)
            for fc in selected:
                fc.mute = True
            if mode != "first":
                for bone in frozen:
                    bones[bone].location = (0, 0, 0)
            arm.update_tag()
            action.update_tag()
            for i in range(count):
                scene.frame_set(i)
                for j, b in enumerate(bones):
                    if b.name in frozen:
                        diff = b.location - initial[j] if mode == "first" else b.location
                        assert diff.length < .00001
                fore.append([tuple(bones[j].head) for j in pi])
        finally:
            for fc in selected:
                fc.mute = False
            action.update_tag()
        delta = np.linalg.norm(original[:, pi]-np.array(fore), axis=2)
        if mode == "first":
            assert delta[0].max() < .00001
        errors[mode].append(delta)
    delta = errors["first"][-1]
    sync, _ = pair_error(np.array(pts), 0)
    assert sync.max() < 1e-10
    lag, gap = pair_error(np.array(pts), 1)
    peak = np.unravel_index(lag.argmax(), lag.shape)
    if name in ("alert", "walk", "strike", "leapLeft90", "leapLeft180", "start", "trotRun", "run"):
        print(name, "maxima by mode", {k: mm(v[-1].max()) for k, v in errors.items()}, "frozen p95/max", p95(delta), mm(delta.max()),
              "span", names[span.argmax()], mm(span.max()),
              "lag p95/max", p95(lag), mm(lag.max()), "vertical gap at peak", mm(gap[peak]),
              "frame", int(peak[0]), paws[peak[1]])
print("local moves >0.1 mm", sorted(animated))
print("frames", frame_count, "max discrepancy vs motion.json mm", mm(np.max(check)))
for key, data in errors.items():
    print(key, "p95/max mm", p95(np.vstack(data)), mm(np.max(np.vstack(data))))
print("largest distance ranges (m)", sorted(lengths, reverse=True)[:5])
assert np.max(check) < .0001, "unexpected mismatch with game reference"
print("PASS")
