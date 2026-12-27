"""Run read-only on a verified Blender copy. Use the evaluated deformed mesh."""

import bpy
import sys
import hashlib
import json
from pathlib import Path
import numpy as np

source = Path(bpy.data.filepath)
base = source.parent
prior = Path(sys.argv[-1])
allowed = {"Hound": ("DI-0001", "v11"), "Matron": ("DI-0002", "v09"), "Flanker": ("DI-0003", "v03")}
name = source.stem
assert base.name == name and base.parent.name == "family"
id, rev = allowed[name]
entry = Path(__file__).resolve().parents[2] / "library/catalog" / (id + ".json")
spec = next(v for v in json.loads(entry.read_text(encoding="utf-8"))["versions"] if v["rev"] == rev)
for slot, file in [("blend", source), ("motion", base / "motion.json")]:
    h = next(p["sha256"] for p in spec["files"] if p["slot"] == slot)
    assert h == hashlib.sha256(file.read_bytes()).hexdigest()
(arm,) = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
names = list(json.loads((prior / "fixture/aliases.json").read_text()))
assert set(arm.data.bones.keys()) == set(names)
objects = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.find_armature() == arm]
assert objects and np.allclose(arm.matrix_world, np.eye(4))
scene = bpy.context.scene
assert scene.render.fps / scene.render.fps_base == 60
mesh = []
tri = []
parts = []
weights = []
k = 0
for obj in objects:
    me = obj.data
    me.calc_loop_triangles()
    v = np.array([list(obj.matrix_world @ q.co) for q in me.vertices])
    W = np.zeros((len(v), 32))
    for j, q in enumerate(me.vertices):
        for weight in q.groups:
            label = obj.vertex_groups[weight.group].name
            if label in names:
                W[j, names.index(label)] += weight.weight
    assert np.min(W.sum(1)) > 0.99
    faces = np.array([list(t.vertices) for t in me.loop_triangles])
    tri.append(faces + k)
    mesh.append(v)
    parts.append(W[faces].sum(1).argmax(1))
    weights.append(W / W.sum(1, keepdims=True))
    k += len(v)
rest = np.vstack(mesh)
motion = json.loads((base / "motion.json").read_text(encoding="utf-8"))["clips"]["run"]
arm.animation_data.action = bpy.data.actions["run"]
assert not arm.animation_data.nla_tracks and list(arm.animation_data.action.frame_range) == [
    0,
    len(motion["root"]) - 1,
]
heads = []
posed = []
G = []
for i in range(len(motion["root"])):
    scene.frame_set(i)
    graph = bpy.context.evaluated_depsgraph_get()
    verts = []
    for obj in objects:
        ev = obj.evaluated_get(graph)
        verts.extend([tuple(ev.matrix_world @ q.co) for q in ev.data.vertices])
    assert len(verts) == k
    posed.append(verts)
    G.append([np.asarray(arm.pose.bones[n].matrix)[:3, :3] for n in names])
    heads.append([tuple(arm.pose.bones[n].head) for n in names])
parents = [names.index(arm.data.bones[n].parent.name) if arm.data.bones[n].parent else -1 for n in names]
np.savez_compressed(
    base / "run.npz",
    rest=rest,
    tri=np.vstack(tri).astype(np.int32),
    part=np.concatenate(parts).astype(np.uint8),
    names=names,
    heads=heads,
    posed=np.array(posed, np.float32),
    parent=parents,
)
rest_matrices = np.array([np.asarray(arm.data.bones[n].matrix_local) for n in names])
np.savez_compressed(
    base / "neutral.npz",
    G=rest_matrices[:, :3, :3],
    P=rest_matrices[:, :3, 3],
    length=[arm.data.bones[n].length for n in names],
    weights=np.vstack(weights),
    verts=rest,
    tri=np.vstack(tri).astype(np.int32),
    part=np.concatenate(parts).astype(np.uint8),
    parent=parents,
    names=names,
)
np.savez_compressed(base / "rotation.npz", G=G)
print("FAMILY_OK", name, k, len(heads), np.ptp(rest, axis=0))
