"""Blender background, on a verified copy. No action values are used here."""
from pathlib import Path
import bpy
import sys
import json
import hashlib
import numpy as np

root = Path(sys.argv[-2])
key = sys.argv[-1]
src = root / "source" / key
file = Path(bpy.data.filepath)
meta = json.loads((src / "selection.json").read_text(encoding="utf-8"))
spec = next(r for r in meta["files"] if r["slot"] == "master")
assert file.samefile(src / spec["path"]) and hashlib.sha256(file.read_bytes()).hexdigest() == spec["sha256"]
scene = bpy.context.scene
arm, = [o for o in scene.objects if o.type == "ARMATURE"]
names = list(arm.data.bones.keys())
assert len(names) == 34 and np.allclose(arm.matrix_world, np.eye(4))
bones = [arm.data.bones[n] for n in names]
parents = [names.index(b.parent.name) if b.parent else -1 for b in bones]
rest = np.array([np.asarray(b.matrix_local) for b in bones])
ends = np.array([tuple(b.tail_local) for b in bones])
geo = [o for o in scene.objects if o.type == "MESH" and o.find_armature() == arm]
verts, tris, weights = [], [], []
for obj in geo:
    me = obj.data
    me.calc_loop_triangles()
    off = len(verts)
    tris.extend([tuple(i + off for i in t.vertices) for t in me.loop_triangles])
    for v in me.vertices:
        verts.append(tuple(obj.matrix_world @ v.co))
        w = np.zeros(len(names))
        for g in v.groups:
            n = obj.vertex_groups[g.group].name
            if n in names:
                w[names.index(n)] += g.weight
        assert abs(w.sum() - 1) < 1e-4
        weights.append(w / w.sum())
assert scene.render.fps / scene.render.fps_base == 30
folder = root / "neutral"
folder.mkdir(exist_ok=True)
np.savez_compressed(folder / (key + ".npz"), names=names, parent=parents, rest=rest, ends=ends,
                    v=verts, tri=tris, W=weights)
print("BIND", key, len(verts), len(tris), np.ptp(verts,axis=0), np.unique((np.array(weights)>0).sum(1)),
      [(a.name, list(a.frame_range)) for a in bpy.data.actions], len(arm.animation_data.nla_tracks))
