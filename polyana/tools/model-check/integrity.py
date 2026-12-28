"""Read-only comparison of native Blender 5.2 rigged models with keyed actions."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np


class Unsupported(ValueError):
    """No conclusion can be drawn for this scene or plan."""


def need(test, reason):
    if not test:
        raise Unsupported(reason)


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def read_plan(plan, source_hash):
    need(
        type(plan) is dict and set(plan) == {"source_sha256", "rotations"},
        "plan fields",
    )
    need(plan["source_sha256"] == source_hash, "wrong source revision")
    changes = plan["rotations"]
    need(type(changes) is dict and changes, "empty plan")
    allowed = {}
    for action, bones in changes.items():
        need(type(bones) is dict and bones, "missing bone list")
        for bone, frames in bones.items():
            need(
                type(frames) is list
                and frames
                and all(type(i) is int for i in frames)
                and len(set(frames)) == len(frames),
                "invalid frame list",
            )
            allowed[action, bone] = tuple(sorted(frames))
    return allowed


def load(path):
    need(bpy.app.background and not bpy.app.autoexec_fail, "detached Blender required")
    need(path.is_file() and path.suffix.lower() == ".blend", "expected .blend")
    result = bpy.ops.wm.open_mainfile(
        filepath=str(path), load_ui=False, use_scripts=False
    )
    need("FINISHED" in result and Path(bpy.data.filepath).samefile(path), "open failed")


def name(item):
    return item.name if item else None


def matrix(value):
    return tuple(map(tuple, value))


def numbers(collection, field, n=1, dtype="f4"):
    array = np.empty(len(collection) * n, dtype=dtype)
    collection.foreach_get(field, array)
    if dtype == "f4":
        need(np.isfinite(array).all(), "non-finite " + field)
    return array.reshape(len(collection), n)


def snapshot(allowed):
    start = time.perf_counter()
    scene = bpy.context.scene
    rigs = [o for o in scene.objects if o.type == "ARMATURE"]
    meshes = [o for o in scene.objects if o.type == "MESH"]
    need(
        len(rigs) == 1
        and meshes
        and len(bpy.data.scenes) == 1
        and not bpy.data.libraries,
        "expected one local scene and rig",
    )
    rig = rigs[0]
    state = {}
    selections = {}
    count = 0

    def put(key, *items):
        need(key not in state, "ambiguous identity " + str(key))
        h = hashlib.sha256()
        for item in items:
            data = item if isinstance(item, bytes) else repr(item).encode("utf-8")
            h.update(len(data).to_bytes(8, "little"))
            h.update(data)
        state[key] = h.digest()

    put(
        ("timing",),
        scene.render.fps,
        scene.render.fps_base,
        scene.render.frame_map_old,
        scene.render.frame_map_new,
        scene.unit_settings.scale_length,
    )
    for obj in [rig, *meshes]:
        ad = obj.animation_data
        need(
            not obj.constraints and (not ad or (not ad.drivers and not ad.nla_tracks)),
            "constraints, drivers or NLA: " + obj.name,
        )
        need(not obj.data.animation_data, "animated geometry data")
        need(obj.parent is None or obj.parent == rig, "external parent " + obj.name)
        put(
            ("object", obj.name),
            obj.type,
            obj.data.name,
            name(obj.parent),
            obj.parent_type,
            obj.parent_bone,
            matrix(obj.matrix_basis),
            matrix(obj.matrix_parent_inverse),
            obj.hide_render,
        )
    put(("rig", rig.name), rig.data.pose_position)
    for bone in rig.data.bones:
        pose = rig.pose.bones[bone.name]
        need(not pose.constraints, "bone constraint " + bone.name)
        put(
            ("bone", bone.name),
            name(bone.parent),
            tuple(bone.head_local),
            tuple(bone.tail_local),
            matrix(bone.matrix_local),
            bone.use_deform,
            bone.use_connect,
            bone.inherit_scale,
            bone.use_inherit_rotation,
            bone.use_local_location,
            pose.rotation_mode,
        )

    for obj in meshes:
        mesh = obj.data
        need(
            mesh.shape_keys is None,
            "shape keys: " + obj.name,
        )
        put(
            ("normals", obj.name),
            mesh.has_custom_normals,
            numbers(mesh.corner_normals, "vector", 3).tobytes(),
            numbers(mesh.edges, "use_edge_sharp", 1, "?").tobytes(),
        )
        need(
            all(m.type == "ARMATURE" for m in obj.modifiers),
            "unsupported modifier " + obj.name,
        )
        put(
            ("skin", obj.name),
            [
                (
                    m.name,
                    name(m.object),
                    m.show_render,
                    m.show_viewport,
                    m.use_vertex_groups,
                    m.use_bone_envelopes,
                    m.use_deform_preserve_volume,
                    m.vertex_group,
                    m.invert_vertex_group,
                    m.use_multi_modifier,
                )
                for m in obj.modifiers
            ],
        )
        put(("geometry", obj.name), numbers(mesh.vertices, "co", 3).tobytes())
        put(
            ("topology", obj.name),
            numbers(mesh.edges, "vertices", 2, "i4").tobytes(),
            numbers(mesh.loops, "vertex_index", 1, "i4").tobytes(),
            numbers(mesh.polygons, "loop_total", 1, "i4").tobytes(),
        )
        put(
            ("weights", obj.name),
            [g.name for g in obj.vertex_groups],
            [[(g.group, g.weight) for g in v.groups] for v in mesh.vertices],
        )
        put(
            ("uv-layers", obj.name),
            [u.name for u in mesh.uv_layers],
            mesh.uv_layers.active_index,
        )
        for uv in mesh.uv_layers:
            put(
                ("uv", obj.name, uv.name),
                uv.active_render,
                numbers(uv.data, "uv", 2).tobytes(),
            )
        put(
            ("materials", obj.name),
            [(slot.link, name(slot.material)) for slot in obj.material_slots],
            numbers(mesh.polygons, "material_index", 1, "i4").tobytes(),
            numbers(mesh.polygons, "use_smooth", 1, "?").tobytes(),
        )
    for mat in bpy.data.materials:
        tree = mat.node_tree
        if tree:
            put(
                ("bindings", mat.name),
                sorted(
                    (n.name, n.type, n.mute, name(getattr(n, "image", None)))
                    for n in tree.nodes
                ),
                sorted(
                    (
                        edge.from_node.name,
                        edge.from_socket.identifier,
                        edge.to_node.name,
                        edge.to_socket.identifier,
                    )
                    for edge in tree.links
                ),
            )
    for image in bpy.data.images:
        if image.source in ("VIEWER", "GENERATED") and not image.packed_file:
            continue
        need(
            image.source == "FILE"
            and image.packed_file
            and len(image.packed_files) == 1,
            "unpacked image " + image.name,
        )
        put(
            ("image", image.name),
            image.colorspace_settings.name,
            image.alpha_mode,
            image.packed_file.data,
        )

    paths = {}
    for (action, bone), frames in allowed.items():
        need(
            bone in rig.pose.bones and action in bpy.data.actions,
            "unknown action or bone",
        )
        need(
            rig.pose.bones[bone].rotation_mode == "QUATERNION",
            "not a quaternion bone " + bone,
        )
        path = rig.pose.bones[bone].path_from_id() + ".rotation_quaternion"
        paths[action, path] = bone, frames
    selected = {}
    for action in bpy.data.actions:
        need(
            len(action.slots) == len(action.layers) == 1
            and len(action.layers[0].strips) == 1,
            "action layout " + action.name,
        )
        layer = action.layers[0]
        strip = layer.strips[0]
        need(
            len(strip.channelbags) == 1
            and strip.channelbags[0].slot_handle == action.slots[0].handle,
            "unexpected slot",
        )
        put(
            ("action", action.name),
            action.slots[0].identifier,
            layer.name,
            action.use_frame_range,
            action.frame_start,
            action.frame_end,
            action.use_cyclic,
        )
        for f in strip.channelbags[0].fcurves:
            k = (action.name, f.data_path)
            key = ("curve", *k, f.array_index)
            pts = f.keyframe_points
            need(
                len(pts) and not f.sampled_points and not f.modifiers,
                "unsupported curve " + str(key),
            )
            co = numbers(pts, "co", 2)
            count += len(pts)
            need(np.all(np.diff(co[:, 0]) > 0), "non-increasing times " + str(key))
            interpolation = numbers(pts, "interpolation", 1, "i4").tobytes()
            handle_types = [
                numbers(pts, s, 1, "i4").tobytes()
                for s in ("handle_left_type", "handle_right_type")
            ]
            if k in paths:
                bone, frames = paths[k]
                need(
                    all(
                        p.interpolation == "LINEAR"
                        and p.handle_left_type == p.handle_right_type == "AUTO_CLAMPED"
                        for p in pts
                    ),
                    "expected linear automatic keys " + str(key),
                )
                idx = np.searchsorted(co[:, 0], frames)
                need(
                    np.all(idx < len(pts)) and np.array_equal(co[idx, 0], frames),
                    "missing allowed key " + str(key),
                )
                selected.setdefault((action.name, bone), {})[f.array_index] = co[
                    idx, 1
                ].copy()
                co[idx, 1] = 0
                # Linear segments ignore tangent coordinates. Blender recomputes
                # automatic tangents even on neighbours of a changed key.
                handles = []
            else:
                handles = [
                    numbers(pts, s, 2).tobytes()
                    for s in ("handle_left", "handle_right")
                ]
            put(
                key,
                f.mute,
                bool(f.group and f.group.mute),
                f.extrapolation,
                co.tobytes(),
                interpolation,
                *handle_types,
                *handles,
            )
    for pair, frames in allowed.items():
        values = selected.get(pair, {})
        need(set(values) == {0, 1, 2, 3}, "incomplete rotation " + str(pair))
        quats = np.stack([values[i] for i in range(4)], axis=1)
        need(
            np.all(np.abs(np.linalg.norm(quats, axis=1) - 1) < 1e-4),
            "invalid rotation " + str(pair),
        )
        for frame, value in zip(frames, quats, strict=True):
            selections[(*pair, frame)] = value.tobytes()
    return (
        state,
        selections,
        {
            "rig": rig.name,
            "bones": len(rig.data.bones),
            "meshes": len(meshes),
            "actions": len(bpy.data.actions),
            "keys": count,
            "seconds": round(time.perf_counter() - start, 4),
        },
    )


def compare(before, after):
    a, x, info = before
    b, y, other = after
    need(x.keys() == y.keys(), "selection differs")
    changes = [key for key in sorted(a.keys() | b.keys()) if a.get(key) != b.get(key)]
    edits = [key for key in x if x[key] != y[key]]
    return {
        "status": "REVIEW" if changes else ("SCOPE_ONLY" if edits else "UNCHANGED"),
        "before": info,
        "after": other,
        "protected_changes": len(changes),
        "first_changes": changes[:16],
        "allowed": len(x),
        "edited": len(edits),
        "first_edits": edits[:6],
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("before", type=Path)
    cli.add_argument("after", type=Path)
    cli.add_argument("--plan", type=Path)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    paths = [args.before.resolve(strict=True), args.after.resolve(strict=True)]
    hashes = list(map(sha, paths))
    allowed = (
        read_plan(
            json.loads(
                args.plan.read_text(encoding="utf-8-sig"), object_pairs_hook=unique
            ),
            hashes[0],
        )
        if args.plan
        else {}
    )
    states = []
    for path in paths:
        load(path)
        states.append(snapshot(allowed))
    need(hashes == list(map(sha, paths)), "file changed during check")
    result = compare(*states)
    result.update(version=bpy.app.version_string, sha256=hashes)
    print("MODEL_CHECK", json.dumps(result, ensure_ascii=False), flush=True)
    return result


if __name__ == "__main__":
    try:
        import runpy

        _log = runpy.run_path(
            Path(__file__).resolve().parents[1] / "lab-stats/stats.py"
        )["start"]("model")
    except Exception:  # noqa: BLE001 - optional local observer

        def _log(*args):
            pass

        print("lab-stats: журнал недоступен", file=sys.stderr)
    try:
        _result = main()
    except (ValueError, TypeError, OSError, RuntimeError, KeyError) as err:
        _log(None)
        if not isinstance(err, RuntimeError):
            print(
                "MODEL_CHECK",
                json.dumps({"status": "UNVERIFIED", "reason": str(err)}),
                flush=True,
            )
        raise
    _log(_result)
    if _result["protected_changes"]:
        raise RuntimeError("protected data changed")
