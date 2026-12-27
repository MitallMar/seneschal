"""Apply only the selected GLB rotations to a new native copy, then reopen and verify."""

from pathlib import Path
import bpy, sys, hashlib, struct, json
from mathutils import Quaternion
import numpy as np

donor, root = map(Path, sys.argv[sys.argv.index("--") + 1 :])
folder = root / "v01"
target = folder / "Hound.blend"
assert donor.is_file() and not target.exists()
proof = json.loads((folder / "keys.json").read_text())
raw = (folder / "Hound.glb").read_bytes()
assert (
    hashlib.sha256(donor.read_bytes()).hexdigest()
    == "5f276dbfad4cfcc27c36607f52e2de79a8f4d9fe07155d5d988d57996795fdb1"
)
size = struct.unpack_from("<I", raw, 12)[0]
glb = json.loads(raw[20 : 20 + size])
changes = proof
selected = {}
for act in glb["animations"]:
    k = act["name"]
    if k not in changes:
        continue
    for ch in act["channels"]:
        b = glb["nodes"][ch["target"]["node"]]["name"]
        if b not in changes[k] or ch["target"]["path"] != "rotation":
            continue
        idx = act["samplers"][ch["sampler"]]["output"]
        acc = glb["accessors"][idx]
        off = 28 + size + glb["bufferViews"][acc["bufferView"]]["byteOffset"]
        values = np.frombuffer(raw, "<f4", count=acc["count"] * 4, offset=off).reshape(-1, 4)
        selected[k, b] = [Quaternion((w, x, y, z)).normalized() for x, y, z, w in values]
assert len(selected) == 20


def open_file(file):
    bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=False, use_scripts=False)
    assert len(bpy.data.actions) == 33 and bpy.context.scene.render.fps == 60
    assert not bpy.data.libraries
    missing = [
        i.name
        for i in bpy.data.images
        if i.source == "FILE"
        and i.filepath
        and not i.packed_file
        and not Path(bpy.path.abspath(i.filepath)).is_file()
    ]
    assert not missing, missing
    (rig,) = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    assert len(rig.data.bones) == 32
    return rig


def curves(a):
    for layer in a.layers:
        for st in layer.strips:
            for bag in st.channelbags:
                yield from bag.fcurves


def signature(rig):
    (mesh,) = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    h = hashlib.sha256()

    def update(x):
        h.update(repr(x).encode())

    for b in rig.data.bones:
        update(
            (
                b.name,
                b.parent.name if b.parent else "",
                list(b.head_local),
                list(b.tail_local),
                list(map(list, b.matrix_local)),
            )
        )
    for g in mesh.vertex_groups:
        update(g.name)
    for v in mesh.data.vertices:
        update((list(v.co), [(g.group, g.weight) for g in v.groups]))
    for p in mesh.data.polygons:
        update((list(p.vertices), p.material_index))
    for uv in mesh.data.uv_layers:
        for x in uv.data:
            update(list(x.uv))
    for img in sorted(bpy.data.images, key=lambda x: x.name):
        if img.packed_file:
            h.update(img.packed_file.data)
    geom = h.hexdigest()
    count = 0
    for a in sorted(bpy.data.actions, key=lambda x: x.name):
        for f in curves(a):
            path = f.data_path
            if a.name in changes and any(
                path == 'pose.bones["' + n + '"].rotation_quaternion' for n in changes[a.name]
            ):
                continue
            update((a.name, path, f.array_index))
            for field, n in [("co", 2), ("handle_left", 2), ("handle_right", 2), ("interpolation", 1)]:
                arr = np.empty(len(f.keyframe_points) * n, "f4" if n == 2 else "i4")
                f.keyframe_points.foreach_get(field, arr)
                h.update(arr.tobytes())
            count += len(f.keyframe_points)
    return dict(geometry=geom, protected=h.hexdigest(), keys=count)


rig = open_file(donor)
initial = signature(rig)
changed_keys = 0
for (k, b), target_q in selected.items():
    joint = rig.data.bones[b]
    correction = (joint.matrix_local.inverted() @ joint.parent.matrix_local).to_quaternion()
    fs = sorted(
        [
            f
            for f in curves(bpy.data.actions[k])
            if f.data_path == rig.pose.bones[b].path_from_id() + ".rotation_quaternion"
        ],
        key=lambda f: f.array_index,
    )
    assert len(fs) == 4 and all(len(f.keyframe_points) == len(target_q) for f in fs)
    for j, q in enumerate(target_q):
        expected = (correction @ q).normalized()
        pts = [f.keyframe_points[j] for f in fs]
        assert all(abs(pt.co.x - j) < 1e-4 and pt.interpolation == "LINEAR" for pt in pts)
        old = Quaternion([pt.co.y for pt in pts])
        if old.dot(expected) < 0:
            expected.negate()
        if j in changes[k][b]:
            for i, pt in enumerate(pts):
                pt.co.y = expected[i]
            changed_keys += 1
        else:
            assert np.max(np.abs(np.array(old) - np.array(expected))) < 0.00002, (k, b, j, old, expected)
    for f in fs:
        f.update()
rig.animation_data.action = bpy.data.actions["run"]
rig.animation_data.action_slot = rig.animation_data.action.slots[0]
bpy.context.scene.frame_end = 34
bpy.context.scene.frame_set(3)
bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=True)
rig = open_file(target)
assert signature(rig) == initial
rig.animation_data.use_nla = False
peak = 0.0
samples = 0
for k in changes:
    action = bpy.data.actions[k]
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    for j in range(len(selected[k, "ArmR"])):
        bpy.context.scene.frame_set(j)
        for b in changes[k]:
            pb = rig.pose.bones[b]
            actual = (pb.parent.matrix.inverted() @ pb.matrix).to_3x3()
            peak = max(
                peak, float(np.max(np.abs(np.array(actual) - np.array(selected[k, b][j].to_matrix()))))
            )
            samples += 1
assert peak < 0.00002, peak
info = dict(
    kept=initial,
    changed=changed_keys,
    checked=samples,
    matrix_peak=peak,
    sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
)
(folder / "native.json").write_text(json.dumps(info, indent=2))
print("PASS native", info)
