"""Background Blender entry point. Invoke via the workshop, never the active editor."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bpy

from equipment.common import SUFFIXES, read, require, save


def geometry(path, family):
    from equipment.audit import audit

    checks = {s or "detail": audit(path, s) for s in SUFFIXES}
    save(path / "geometry.json", checks)
    for k, item in checks.items():
        for flag in ("loose", "self_intersection", "degenerate", "aperture_block"):
            require(not item[flag], f"{k}: {flag} {item[flag]}")
    if family in ("fit02", "auto"):
        from equipment.links import contacts

        checks = {s or "detail": contacts(path, s) for s in SUFFIXES}
        save(path / "contacts.json", checks)
        for k, item in checks.items():
            for a, b, gap in item["missing"]:
                # In the E18 pilot a frame can clear leather if the axle still seats both.
                through_axle = (
                    a.startswith("Bronze_ring")
                    and b == "Wrap_belt" + a[-1]
                    and {a, b} <= set(item["graph"].get("Iron_axis" + a[-1], ()))
                )
                # Check the final gap after the possible second-belt retry.
                require(
                    through_axle and (family == "auto" or gap <= 0.1),
                    f"{k}: unsupported joint {a} -> {b}, {gap} mm",
                )
    if family == "kit":
        from equipment.audit import load

        for s in SUFFIXES:
            parts = load(path / ("raw" + s + ".glb"))
            for key, entry in read(path / "parts.json")["raw" + s].items():
                for support in entry["supports"]:
                    require(
                        parts[key][0].overlap(parts[support][0]),
                        f"intended contact missing: {key} -> {support}",
                    )


def reopen(path):
    master = path / "coat/edit.blend"
    bpy.ops.wm.open_mainfile(filepath=str(master), load_ui=False, use_scripts=False)
    images = [i for i in bpy.data.images if i.source == "FILE" and i.type == "IMAGE"]
    require(
        len(images) == 12 and all(i.packed_file and i.size[0] > 0 for i in images),
        "missing embedded image",
    )
    require(
        not bpy.data.libraries and not bpy.utils.blend_paths(absolute=True, packed=False),
        "external Blender dependencies",
    )
    report = {"packed": len(images), "external": [], "reimport": {}}
    for s in SUFFIXES:
        for finish in ("steel", "special"):
            name = finish + s + ".glb"
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.gltf(filepath=str(path / "coat" / name))
            meshes = [o.data for o in bpy.context.scene.objects if o.type == "MESH"]
            require(len(meshes) == 1 and len(meshes[0].uv_layers) == 1, name + " mesh/UV")
            mesh = meshes[0]
            mesh.calc_loop_triangles()
            expected = read(path / "recipe.json")["checks"]["raw" + s]["triangles"]
            require(len(mesh.loop_triangles) == expected, name + " triangle count changed")
            report["reimport"][name] = expected
    save(path / "reopen.json", report)


def run(job, path, family):
    require(bpy.app.version == (5, 2, 1), "Blender 5.2.1 required for frozen fixtures")
    require(__debug__, "run Blender without Python optimization")
    if job == "scan":
        from equipment.survey import survey

        survey(path / "base", path)
    elif job == "audit":
        geometry(path, family)
    elif job == "finish":
        from equipment.atlas import finish, profile

        finish(path, path / "coat", profile(family, path / "horn.npz"))
    elif job == "icons":
        if family in ("E31", "E05", "pilot01", "kit"):
            from equipment.icons import weapons

            weapons(path / "coat", 40 if family == "E05" else 38)
        else:
            from equipment.studio import icon

            icon(path / "coat")
    elif job == "reopen":
        reopen(path)
    elif job in ("raw_hits", "final_hits"):
        from equipment.screen import inspect

        inspect(path.parent / "base", [path], path / (job + ".json"), finished=job == "final_hits")
    else:
        raise ValueError(job)
    print("WORKSHOP_OK", job, flush=True)


if __name__ == "__main__":
    job, path, family = sys.argv[sys.argv.index("--") + 1 :]
    run(job, Path(path), family)
