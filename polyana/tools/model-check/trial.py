"""Replay in a fresh Blender. Mutations are made in memory, without saving any model."""

import ast
import hashlib
import json
import struct
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import integrity as check
from prepare import ART, DIGESTS, FILES, PLANS, USTYE, read

LEGACY = {
    "jump": (
        "houndturn02/source/native.py",
        "18a97464a0ad5cc936e1ddbc72f2b8b03671785a86c4753f34ecd66144b72ecd",
        "6dcc79179fbeaf5274946945c52d651ec7782ead66cfe169b24f5e663748b1e2",
    ),
    "run": (
        "houndrun01/native.py",
        "2172fbc34cd03cb190d4ab734d1198d2f27051a812a238f8c93f1abed8b23dd3",
        "0cffcb3217aa45bac86d3187fbe9ecee967ac48c00e6090d4afb55ae3e30df94",
    ),
}
CASES = {
    "vertex": "geometry",
    "weight": "weights",
    "uv": "uv",
    "bone_rest": "bone",
    "other_clip": "curve",
    "deform": "bone",
    "binding": "skin",
    "muted": "curve",
    "texture": "bindings",
    "scale": "object",
}
EXTRA = {"near_key": "curve", "near_time": "curve"}


def baseline(key, changes):
    path, digest, _ = LEGACY[key]
    src = (USTYE / path).read_text(encoding="utf-8-sig")
    check.need(
        hashlib.sha256(src.encode()).hexdigest() == digest, "wrong historical script"
    )
    tree = ast.parse(src)
    tree.body = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in ("signature", "curves")
    ]
    check.need(len(tree.body) == 2, "legacy functions")
    env = {"np": np, "hashlib": hashlib, "bpy": bpy, "changes": changes}
    exec(compile(tree, path, "exec"), env)  # noqa: S102 - digest-pinned functions only
    return env["signature"]


def rig():
    return next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")


def reference(key, changes):
    # Independent target: all local rotation matrices on edited tracks, including
    # their protected intervals, at the original frame sample rate.
    path = (ART / FILES[key]).with_suffix(".glb")
    check.need(check.sha(path) == LEGACY[key][2], "wrong GLB")
    raw = path.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20 : 20 + size])
    plan = {}
    for anim in doc["animations"]:
        action = anim["name"]
        if action not in changes:
            continue
        tracks = {}
        for channel in anim["channels"]:
            target = channel["target"]
            bone = doc["nodes"][target["node"]]["name"]
            if target["path"] != "rotation" or bone not in changes[action]:
                continue
            acc = doc["accessors"][anim["samplers"][channel["sampler"]]["output"]]
            view = doc["bufferViews"][acc["bufferView"]]
            check.need(
                acc["componentType"] == 5126
                and acc["type"] == "VEC4"
                and view.get("byteStride", 16) == 16,
                "GLB format",
            )
            offset = 28 + size + view.get("byteOffset", 0) + acc.get("byteOffset", 0)
            samples = np.frombuffer(
                raw, "<f4", count=acc["count"] * 4, offset=offset
            ).reshape(-1, 4)
            tracks[bone] = [
                np.array(Quaternion((w, x, y, z)).normalized().to_matrix())
                for x, y, z, w in samples
            ]
        check.need(tracks.keys() == changes[action].keys(), "missing bones")
        plan[action] = tracks
    check.need(plan.keys() == changes.keys(), "missing actions")
    return plan


def matrices(plan):
    obj = rig()
    obj.animation_data.use_nla = False
    peak = 0
    count = 0
    for action, tracks in plan.items():
        a = bpy.data.actions[action]
        obj.animation_data.action = a
        obj.animation_data.action_slot = a.slots[0]
        for frame in range(len(next(iter(tracks.values())))):
            bpy.context.scene.frame_set(frame)
            for bone, values in tracks.items():
                p = obj.pose.bones[bone]
                m = np.array((p.parent.matrix.inverted() @ p.matrix).to_3x3())
                peak = max(peak, float(np.max(np.abs(m - values[frame]))))
                count += 1
    return {"samples": count, "peak": peak, "matches": peak < 0.00002}


def rotation(action, bone):
    path = rig().pose.bones[bone].path_from_id() + ".rotation_quaternion"
    curves = bpy.data.actions[action].layers[0].strips[0].channelbags[0].fcurves
    return sorted(
        (f for f in curves if f.data_path == path), key=lambda f: f.array_index
    )


def perturb(case, allowed):
    arm = rig()
    obj = next(
        o for o in bpy.context.scene.objects if o.type == "MESH" and o.parent == arm
    )
    mesh = obj.data
    other = next(a for a in bpy.data.actions if a.name not in {k[0] for k in allowed})
    f = other.layers[0].strips[0].channelbags[0].fcurves[0]
    if case == "vertex":
        mesh.vertices[7].co.x += 0.001
        mesh.update()
    elif case == "uv":
        mesh.uv_layers[0].data[8].uv.x += 0.001
    elif case == "weight":
        v = next(v for v in mesh.vertices if any(g.weight > 0.05 for g in v.groups))
        g = next(g for g in v.groups if g.weight > 0.05)
        obj.vertex_groups[g.group].add([v.index], g.weight - 0.01, "REPLACE")
    elif case == "bone_rest":
        bpy.context.view_layer.objects.active = arm
        arm.hide_set(False)
        bpy.ops.object.mode_set(mode="EDIT")
        arm.data.edit_bones[-1].tail.x += 0.001
        bpy.ops.object.mode_set(mode="OBJECT")
    elif case == "deform":
        b = arm.data.bones[-1]
        b.use_deform = not b.use_deform
    elif case == "other_clip":
        f.keyframe_points[2].co.y += 0.003
        f.update()
    elif case == "muted":
        f.mute = True
    elif case == "binding":
        obj.modifiers[0].show_render = False
    elif case == "texture":
        tex = next(
            n
            for n in obj.material_slots[0].material.node_tree.nodes
            if n.type == "TEX_IMAGE"
        )
        tex.image = next(
            img for img in bpy.data.images if img.packed_file and img != tex.image
        )
    elif case == "scale":
        obj.scale.x *= 1.001
    elif case in ("near_key", "near_time", "permitted_wrong"):
        action, bone = next(iter(allowed))
        curves = rotation(action, bone)
        j = allowed[action, bone][0]
        if case != "permitted_wrong":
            j -= 1
        check.need(j >= 0 and len(curves) == 4, "need protected neighbour")
        pts = [c.keyframe_points[j] for c in curves]
        if case == "near_time":
            for p in pts:
                p.co.x -= 0.1
        else:
            q = Quaternion([p.co.y for p in pts]) @ Quaternion((1, 0, 0), 0.02)
            for p, value in zip(pts, q, strict=True):
                p.co.y = value
        for c in curves:
            c.update()
    else:
        raise ValueError(case)


def exercise(src, out, key):
    path = src / (key + ".blend")
    row = {"cases": []}
    allowed = {}
    if key in PLANS:
        donor, _, digest = PLANS[key]
        plan = out / (key + "-plan.json")
        check.need(check.sha(plan) == digest, "plan changed")
        original = src / (donor + ".blend")
        allowed = check.read_plan(read(plan), check.sha(original))
        changes = read(plan)["rotations"]
        old = baseline(key, changes)
        expected = read((ART / FILES[key]).with_name("checks.json"))["native"]
        target = reference(key, changes)
        check.load(original)
        before = check.snapshot(allowed)
        start = time.perf_counter()
        old_base = old(rig())
        row["legacy_seconds"] = time.perf_counter() - start
        check.need(old_base == expected["kept"], "donor diverged")
        check.load(path)
        row["legacy_same"] = old(rig()) == old_base
        check.need(row["legacy_same"], "archive mismatch")
        row["reference"] = matrices(target)
        check.need(
            row["reference"]["samples"] == expected["checked"]
            and row["reference"]["matches"],
            "motion differs",
        )
    else:
        check.load(path)
        before = check.snapshot({})
    check.load(path)
    after = check.snapshot(allowed)
    row["real"] = check.compare(before, after)
    check.need(not row["real"]["protected_changes"], "false positive")
    if key in PLANS:
        check.need(
            row["real"]["edited"] == expected["changed"], "unexpected edit count"
        )
    bpy.context.scene.frame_set(9)
    row["scrub"] = check.compare(after, check.snapshot(allowed))["status"]
    check.need(row["scrub"] == "UNCHANGED", "timeline false positive")
    cases = CASES.copy()
    if key == "jump":
        cases.update(EXTRA)
    for case, domain in cases.items():
        check.load(path)
        perturb(case, allowed)
        legacy = old(rig()) != old_base if key in PLANS else None
        report = check.compare(before, check.snapshot(allowed))
        keys = report["first_changes"]
        signal = [case, legacy, report["status"], keys[:4]]
        check.need(
            report["status"] == "REVIEW" and any(k[0] == domain for k in keys),
            str(signal),
        )
        row["cases"].append(signal)
        print(key, case, legacy, keys[:1], flush=True)
    if key == "jump":
        check.load(path)
        perturb("permitted_wrong", allowed)
        row["wrong_allowed"] = {
            "old": old(rig()) != old_base,
            "status": check.compare(before, check.snapshot(allowed))["status"],
            "reference": matrices(target),
        }
        check.need(
            row["wrong_allowed"]["status"] == "SCOPE_ONLY"
            and not row["wrong_allowed"]["reference"]["matches"],
            "wrong target control",
        )
    check.load(path)
    check.need(
        check.compare(after, check.snapshot(allowed))["status"] == "UNCHANGED",
        "reset failed",
    )
    return row


if __name__ == "__main__":
    copies, output, label = map(str, sys.argv[sys.argv.index("--") + 1 :])
    copies, output = Path(copies), Path(output)
    check.need(
        label in ("jump", "run", "carrier")
        and not bpy.data.filepath
        and bpy.app.background,
        "isolated Blender only",
    )

    def verify():
        for key, digest in DIGESTS.items():
            copy = copies / (key + ".blend")
            check.need(
                not copy.samefile(ART / FILES[key])
                and check.sha(copy) == digest
                and check.sha(ART / FILES[key]) == digest,
                "wrong blend",
            )

    verify()
    result = exercise(copies, output, label)
    verify()
    result.update(
        engine=bpy.app.version_string, method=check.sha(HERE / "integrity.py")
    )
    with (output / (label + "-result.json")).open("x", encoding="utf-8") as fp:
        json.dump(result, fp, ensure_ascii=False, indent=2)
    print("TRIAL_OK", label, len(result["cases"]))
