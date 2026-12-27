"""Dry run of a half-rig template. Needs only the input Blender file, not a posed copy."""

from pathlib import Path
import bpy, sys, json, numpy as np
from mathutils import Matrix

arm = bpy.data.objects["Skeleton"]
B = arm.data.bones
M = Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))
side = [b.name for b in B if b.name.endswith("L")]
mid = [b.name for b in B if not b.name.endswith(("L", "R"))]
assert len(side) == 10 and len(mid) == 12 and len(B) == 32
right = {k: k[:-1] + "R" for k in side}


def pair(n):
    return right.get(n, n)


def maximum(m):
    return float(np.abs(np.array(m)).max())


# Keep the midline, reconstruct the right local frames from left only.
rebuilt = {k: B[k].matrix_local.copy() for k in mid}
assert max(max(abs(B[k].head_local.x), abs(B[k].tail_local.x)) for k in mid) < 1e-6
report = {}
for k in side:
    original = B[k]
    partner = B[pair(k)]
    parent = pair(original.parent.name)
    assert parent == partner.parent.name and parent in rebuilt
    mirrored = M @ original.matrix_local @ M
    rebuilt[pair(k)] = mirrored
    error = maximum(mirrored - partner.matrix_local)
    tail = (M @ original.tail_local - partner.tail_local).length
    head = (M @ original.head_local - partner.head_local).length
    assert max(error, tail, head) < 1e-6 and abs(mirrored.to_3x3().determinant() - 1.0) < 1e-6
    report[k] = dict(
        parent=parent,
        right=partner.name,
        head_mm=head * 1000,
        tail_mm=tail * 1000,
        frame_error=error,
        length_mm=original.length * 1000,
    )
# Test isolated and combined rotations on all chains, including the parent's orientation.
peak = 0.0
control = 0.0
for axis in "XYZ*":
    pose = {k: B[k].matrix_local.copy() for k in mid}
    for name in side:
        a = B[name]
        b = B[pair(name)]
        q = Matrix.Identity(4)
        qr = Matrix.Identity(4)
        for label in "XYZ" if axis == "*" else axis:
            q = q @ Matrix.Rotation(0.15, 4, label)
            qr = qr @ Matrix.Rotation(0.15 if label == "X" else -0.15, 4, label)
        for bone, op in [(a, q), (b, qr)]:
            parent = bone.parent
            pose[bone.name] = pose[parent.name] @ parent.matrix_local.inverted() @ bone.matrix_local @ op
        diff = maximum(pose[b.name] - M @ pose[a.name] @ M)
        peak = max(peak, diff)
        if axis == "X":
            wrong = (
                pose[b.parent.name]
                @ b.parent.matrix_local.inverted()
                @ b.matrix_local
                @ Matrix.Rotation(-0.15, 4, "X")
            )
            control = max(control, maximum(wrong - M @ pose[a.name] @ M))
assert peak < 1e-5 and control > 0.1
out = Path(sys.argv[sys.argv.index("--") + 1])
out.write_text(
    json.dumps(dict(mid=mid, pairs=report, controls=40, peak=peak, wrong_sign=control), indent=2)
)
print("PASS MIRROR", len(rebuilt), len(report), peak, control)
