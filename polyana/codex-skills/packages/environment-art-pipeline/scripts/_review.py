"""Common operations for an explicitly selected Blender scene or collection."""
import argparse
import json
from pathlib import Path
import sys
import bpy


def cli(description, meshes=True):
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--out", required=True, type=Path)
    if meshes:
        scope = p.add_mutually_exclusive_group(required=True)
        scope.add_argument("--collection")
        scope.add_argument("--scene", action="store_true")
    return p


def args(parser):
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def objects(options):
    scene = bpy.context.scene
    root = scene.collection
    if options.collection is not None:
        candidates = [c for c in [root, *root.children_recursive] if c.name == options.collection]
        if len(candidates) != 1:
            raise ValueError(f"Expected one collection in active scene: {options.collection}")
        root = candidates[0]
    objects = list(root.all_objects)
    meshes = [o for o in objects if o.type == "MESH"]
    if not meshes:
        raise ValueError("No direct mesh objects in scope")
    ignored = [o.name for o in objects if o.is_instancer or o.type not in
               {"MESH", "CAMERA", "LIGHT", "EMPTY", "ARMATURE"}]
    result = dict(scene=scene.name, collection=root.name, frame=scene.frame_current,
                  meshes=len(meshes), other_geometry_or_instancers=ignored)
    dg = bpy.context.evaluated_depsgraph_get()
    active = {o.original.as_pointer() for o in dg.objects}
    missing = [o.name for o in meshes if o.as_pointer() not in active]
    if missing:
        raise ValueError(f"Mesh absent from current dependency graph: {missing[:8]}")
    return result, [o.evaluated_get(dg) for o in meshes]


def save(target, report):
    target.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    with target.open("x", encoding="utf-8") as file:
        file.write(data + "\n")
    print("REVIEW_SAVED", target.name)
